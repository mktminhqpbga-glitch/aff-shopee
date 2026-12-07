import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, jsonify, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException
from .store import DATA, MEDIA, all_records, get, init, now, put, transaction, uid
from .products import FIELDS, http_url, number, preview, read_csv
from .connectors import REGISTRY, adapter, encrypt, public
from . import media
from .workflow import approved_content, render_inputs

app = Flask(__name__, static_folder=None)
app.config['MAX_CONTENT_LENGTH'] = 45 * 1024 * 1024
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROMPTS = {
    'text': 'Tạo video giới thiệu sản phẩm bằng tiếng Việt, gồm 3 cảnh. Giọng tự nhiên, dễ hiểu. Chỉ dùng dữ kiện đã xác minh. Giá hoặc ưu đãi cần được người dùng duyệt.',
    'image': 'Ảnh dọc giới thiệu sản phẩm. Giữ đúng hình dáng, màu sắc và chi tiết của ảnh tham chiếu. Bố cục rõ, ánh sáng tự nhiên.',
    'speech': 'Giọng tiếng Việt tự nhiên, ngắt câu rõ, tốc độ vừa phải.',
}


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError('Cần gửi dữ liệu JSON.')
    return data


def check_version(item, data):
    if data.get('version') != item['version']:
        raise ValueError('Nội dung đã thay đổi. Tải lại trước khi lưu để giữ các thay đổi mới.')


def changed(con, item, media_changed=False, approval_changed=True):
    item['version'] += 1
    if approval_changed:
        item['approved_id'] = None
    item['updated'] = now()
    if media_changed:
        item['video'] = None
    put(con, 'item', item)


def readiness(item, live_product=None):
    issues = []
    if live_product and live_product.get('stock') == 'out':
        issues.append('Sản phẩm hiện đã được xác nhận hết hàng')
    if not item.get('video'):
        issues.append('Chưa có video của bản hiện tại')
    if not item.get('subid'):
        issues.append('Chưa lưu SubID đã dùng khi tạo link')
    if not item.get('affiliate_url') or not item.get('link_checked'):
        issues.append('Cần nhập và xác nhận đúng đích link affiliate')
    return issues


@app.before_request
def same_origin():
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        origin = request.headers.get('Origin')
        if origin and urlparse(origin).netloc != request.host:
            return jsonify(error='Yêu cầu khác nguồn bị từ chối.'), 403


@app.errorhandler(Exception)
def errors(error):
    if isinstance(error, HTTPException):
        return jsonify(error=error.description), error.code
    if isinstance(error, (ValueError, KeyError, TypeError)):
        return jsonify(error=str(error)), 400
    app.logger.error('Internal error type: %s', type(error).__name__)
    return jsonify(error='Không hoàn tất được thao tác. Dữ liệu đã lưu được giữ lại.'), 500


@app.get('/api/state')
def state():
    with transaction(write=False) as con:
        revision = con.execute("SELECT value FROM metadata WHERE key='revision'").fetchone()['value']
        etag = f'studio-{revision}'
        if request.if_none_match.contains_weak(etag):
            response = app.response_class(status=304)
            response.set_etag(etag)
            response.headers['Cache-Control'] = 'private, no-cache'
            return response
        products = all_records(con, 'product')
        for product in products:
            reasons = []
            score = 0
            if product.get('rating') is not None:
                score += product['rating'] * 6
                if product['rating'] >= 4.5:
                    reasons.append('Đánh giá cao')
            if product.get('sales') is not None:
                score += min(product['sales'] / 100, 30)
                if product['sales'] >= 500:
                    reasons.append('Nhiều lượt bán')
            if product.get('commission') is not None:
                score += min(product['commission'] * 2, 30)
                if product['commission'] >= 8:
                    reasons.append('Hoa hồng tốt')
            history = product.get('history', [])
            product['sales_delta'] = None
            if len(history) > 1 and history[-1].get('sales') is not None and history[-2].get('sales') is not None:
                product['sales_delta'] = history[-1]['sales'] - history[-2]['sales']
                product['delta_since'] = history[-2]['at']
                if product['sales_delta'] > 0:
                    reasons.append('Lượt bán tăng')
                    score += min(product['sales_delta'] / 10, 10)
            product['score'] = round(score)
            product['reasons'] = reasons or ['Chưa đủ dữ liệu xếp hạng']
        items = all_records(con, 'item')
        by_id = {product['id']: product for product in products}
        for item in items:
            item['issues'] = readiness(item, by_id.get(item['product']['id']))
        jobs = [dict(row) for row in con.execute('''
            SELECT id,item_id,kind,status,error,created,updated FROM jobs
            WHERE status IN ('queued','running') OR id IN (
                SELECT id FROM jobs WHERE status NOT IN ('queued','running') ORDER BY created DESC LIMIT 50
            ) ORDER BY created DESC
        ''')]
        settings = all_records(con, 'settings')
        response = jsonify(products=products, batches=all_records(con, 'batch'), items=items,
                       connections=[public(c) for c in all_records(con, 'connection')],
                       posts=all_records(con, 'post'), comments=all_records(con, 'comment'),
                       reports=all_records(con, 'report'), jobs=jobs,
                       prompts=settings[0]['prompts'] if settings else DEFAULT_PROMPTS)
        response.set_etag(etag)
        response.headers['Cache-Control'] = 'private, no-cache'
        return response


@app.post('/api/products/preview')
def products_preview():
    data = body()
    return jsonify(preview(data.get('csv', ''), data.get('mapping')))


@app.post('/api/products/import')
def products_import():
    data = body()
    parsed = preview(data.get('csv', ''), data.get('mapping'))
    created = updated = 0
    with transaction() as con:
        for row in parsed['rows']:
            if 'error' in row:
                continue
            product = row['product']
            try:
                old = get(con, 'product', product['id'])
                updated += 1
            except ValueError:
                old = {'id': product['id'], 'history': [], 'notes': ''}
                created += 1
            product = {**old, **product, 'source': 'CSV', 'updated': now()}
            snapshot = {'at': now(), 'sales': product.get('sales'), 'price': product.get('price')}
            history = old.get('history', [])
            if not history or any(snapshot.get(k) != history[-1].get(k) for k in ('sales', 'price')):
                history = history + [snapshot]
            product['history'] = history[-100:]
            put(con, 'product', product)
    return jsonify(created=created, updated=updated, errors=[r for r in parsed['rows'] if 'error' in r])


@app.post('/api/batches')
def create_batch():
    data = body()
    ids = list(dict.fromkeys(data.get('product_ids', [])))
    count = int(data.get('variants', 1))
    if not ids or not 1 <= count <= 10 or len(ids) * count > 200:
        raise ValueError('Chọn sản phẩm, 1–10 biến thể và tối đa 200 video mỗi lô.')
    if data.get('channel') not in ('TikTok', 'Facebook'):
        raise ValueError('Chọn TikTok hoặc Facebook.')
    token = data.get('request_id')
    if not re.fullmatch(r'[a-zA-Z0-9-]{16,80}', token or ''):
        raise ValueError('Thiếu mã yêu cầu tạo lô.')
    with transaction() as con:
        existing = [b for b in all_records(con, 'batch') if b.get('request_id') == token]
        if existing:
            return jsonify(existing[0])
        products = [get(con, 'product', pid) for pid in ids]
        if any(p.get('stock') == 'out' for p in products):
            raise ValueError('Bỏ chọn sản phẩm đã xác nhận hết hàng.')
        batch = {'id': uid('lot'), 'name': data.get('name', '').strip() or 'Lô nội dung',
                 'created': now(), 'channel': data['channel'], 'request_id': token, 'template': 'Giới thiệu 3 cảnh'}
        settings = all_records(con, 'settings')
        prompts = settings[0]['prompts'] if settings else DEFAULT_PROMPTS
        for product in products:
            for variant in range(1, count + 1):
                item = {'id': uid('vid'), 'batch_id': batch['id'], 'product': product, 'channel': batch['channel'],
                        'variant': variant, 'created': now(), 'updated': now(), 'version': 1, 'scenes': [], 'caption': '',
                        'prompts': dict(prompts), 'voice': 'alloy', 'silent': False, 'subid': '', 'affiliate_url': '',
                        'link_checked': False, 'video': None, 'approved_id': None}
                put(con, 'item', item)
        put(con, 'batch', batch)
    return jsonify(batch), 201


@app.put('/api/items/<id>')
def update_item(id):
    data = body()
    with transaction() as con:
        item = get(con, 'item', id)
        check_version(item, data)
        old_render = render_inputs(item)
        old_approval = approved_content(item)
        scenes = data.get('scenes', item['scenes'])
        if not isinstance(scenes, list) or len(scenes) > 12:
            raise ValueError('Mỗi video tối đa 12 cảnh.')
        cleaned = []
        for scene in scenes:
            duration = float(scene.get('duration', 4))
            if not 1 <= duration <= 120:
                raise ValueError('Mỗi cảnh dài 1–120 giây.')
            clean = {key: str(scene.get(key) or '')[:6000] for key in ('text', 'narration', 'image_prompt', 'image', 'audio', 'spoken_text')}
            if clean['audio'] and clean['spoken_text'] != clean['narration']:
                clean['audio'] = ''
            for key in ('image', 'audio'):
                if clean[key]:
                    media.file_path(clean[key])
            clean['id'] = str(scene.get('id') or uid('scene'))[:80]
            clean['duration'] = duration
            cleaned.append(clean)
        if len({scene['id'] for scene in cleaned}) != len(cleaned):
            raise ValueError('Mỗi cảnh cần mã riêng. Tạo lại bản sao cảnh để có mã mới.')
        item['scenes'] = cleaned
        item['caption'] = str(data.get('caption', item['caption']))[:10000]
        item['prompts'] = {k: str(data.get('prompts', item['prompts']).get(k, ''))[:12000] for k in DEFAULT_PROMPTS}
        item['voice'] = str(data.get('voice', item['voice']))[:100]
        item['silent'] = bool(data.get('silent', item['silent']))
        url = str(data.get('affiliate_url', item['affiliate_url'])).strip()
        if url and not http_url(url):
            raise ValueError('Link affiliate cần là URL HTTP(S) hợp lệ.')
        subid = str(data.get('subid', item['subid'])).strip()
        if subid and not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', subid):
            raise ValueError('SubID dùng 1–100 chữ, số, gạch ngang hoặc gạch dưới. Cần đối chiếu giới hạn Shopee của tài khoản.')
        url_changed = url != item['affiliate_url']
        item['affiliate_url'] = url
        tracked = all_records(con, 'item') + [a['snapshot'] for a in all_records(con, 'approval')]
        if subid and any(other['id'] != id and other.get('subid') == subid for other in tracked):
            raise ValueError('SubID đã dùng cho một biến thể khác. Chọn mã riêng để đối chiếu chính xác.')
        item['subid'] = subid
        item['link_checked'] = bool(data.get('link_checked', item['link_checked'])) and bool(url) and not url_changed
        # On first input, save the URL then confirm destination in a separate save.
        media_changed = old_render != render_inputs(item)
        approval_changed = media_changed or old_approval != approved_content(item)
        changed(con, item, media_changed, approval_changed)
    return jsonify(item)


@app.post('/api/assets')
def upload_asset():
    file = request.files.get('file')
    if not file:
        raise ValueError('Chọn tệp cần tải lên.')
    kind = request.form.get('kind')
    return jsonify(file=media.save_asset(file.read(), kind)), 201


@app.post('/api/settings')
def settings_save():
    data = body()
    prompts = data.get('prompts', {})
    if any(not isinstance(prompts.get(k), str) or len(prompts[k]) > 12000 for k in DEFAULT_PROMPTS):
        raise ValueError('Cần đủ ba mẫu prompt, mỗi mẫu tối đa 12.000 ký tự.')
    with transaction() as con:
        put(con, 'settings', {'id': 'default', 'prompts': prompts})
    return jsonify(ok=True)


@app.post('/api/connections')
def connection_save():
    data = body()
    if data.get('provider') not in REGISTRY or data.get('kind') not in ('text', 'image', 'speech', 'publish'):
        raise ValueError('Chọn loại kết nối và nhà cung cấp hợp lệ.')
    if data['kind'] not in REGISTRY[data['provider']].capabilities:
        raise ValueError('Loại cổng không hỗ trợ chức năng đã chọn.')
    url = str(data.get('base_url', '')).rstrip('/')
    if not http_url(url) or urlparse(url).scheme != 'https' or urlparse(url).query or urlparse(url).fragment:
        raise ValueError('API base URL cần là HTTPS, không chứa thông tin đăng nhập, query hoặc fragment.')
    with transaction() as con:
        old = get(con, 'connection', data['id']) if data.get('id') else {}
        secret = encrypt(data['api_key']) if data.get('api_key') else old.get('secret', '')
        connection = {'id': old.get('id', uid('con')), 'name': str(data.get('name', ''))[:100],
                      'provider': data['provider'], 'kind': data['kind'], 'base_url': url,
                      'model': str(data.get('model', ''))[:100], 'secret': secret, 'checked': False,
                      'speech_instructions': bool(data.get('speech_instructions', False))}
        if not connection['name'] or not secret:
            raise ValueError('Cần tên kết nối và API key.')
        put(con, 'connection', connection)
    return jsonify(public(connection))


@app.post('/api/connections/<id>/check')
def connection_check(id):
    with transaction() as con:
        connection = get(con, 'connection', id)
    result = adapter(connection, connection['kind']).check()
    with transaction() as con:
        current = get(con, 'connection', id)
        if current == connection:
            current['checked'] = True
            current['capabilities'] = result.get('capabilities', [])
            put(con, 'connection', current)
    return jsonify(result)


@app.post('/api/batches/<id>/prompts')
def batch_prompts(id):
    data = body()
    prompts = data.get('prompts', {})
    if any(not isinstance(prompts.get(k), str) or len(prompts[k]) > 12000 for k in DEFAULT_PROMPTS):
        raise ValueError('Cần đủ ba prompt, tối đa 12.000 ký tự mỗi mục.')
    with transaction() as con:
        get(con, 'batch', id)
        items = [item for item in all_records(con, 'item') if item['batch_id'] == id]
        for item in items:
            check_version(item, {'version': data.get('versions', {}).get(item['id'])})
        for item in items:
            item['prompts'] = dict(prompts)
            # Prompt configuration alone does not alter generated or approved content.
            item['version'] += 1
            put(con, 'item', item)
    return jsonify(updated=len(items))


def create_job(con, item, data):
    kind = data.get('kind')
    if kind not in ('text', 'image', 'speech', 'render'):
        raise ValueError('Loại tác vụ không hợp lệ.')
    check_version(item, data)
    if kind == 'render':
        if not item['scenes'] or any(not scene.get('image') or not scene.get('text', '').strip() for scene in item['scenes']):
            raise ValueError('Mỗi cảnh cần ảnh tải lên và chữ phụ đề trước khi dựng.')
        if not item['silent'] and any(not scene.get('audio') or scene.get('spoken_text') != scene.get('narration') for scene in item['scenes']):
            raise ValueError('Tạo hoặc tải audio đúng lời đọc cho từng cảnh, hoặc chọn dựng không lời đọc.')
    else:
        connection = get(con, 'connection', data.get('connection_id', ''))
        adapter(connection, kind)
        if kind in ('image', 'speech'):
            index = int(data.get('scene', -1))
            if not 0 <= index < len(item['scenes']):
                raise ValueError('Chọn một cảnh đang có trong video.')
            scene = item['scenes'][index]
            if kind == 'speech' and not scene.get('narration', '').strip():
                raise ValueError('Nhập lời đọc trước khi tạo giọng.')
    job = {'id': uid('job'), 'item_id': item['id'], 'kind': kind, 'status': 'queued',
           'input': json.dumps({'item': item, 'connection_id': data.get('connection_id'), 'scene': data.get('scene')}, ensure_ascii=False),
           'created': now()}
    try:
        con.execute('INSERT INTO jobs(id,item_id,kind,status,input,created,updated) VALUES(:id,:item_id,:kind,:status,:input,:created,:created)', job)
    except sqlite3.IntegrityError:
        raise ValueError('Tác vụ cùng loại đang chờ hoặc đang chạy cho video này.')
    return job['id']


@app.post('/api/items/<id>/jobs')
def enqueue(id):
    data = body()
    with transaction() as con:
        job_id = create_job(con, get(con, 'item', id), data)
    return jsonify(id=job_id), 202


@app.post('/api/batches/<id>/render')
def render_batch(id):
    data = body()
    queued, skipped = [], []
    versions = data.get('versions')
    if not isinstance(versions, dict):
        raise ValueError('Cần phiên bản đã xem của từng nội dung trong lô.')
    with transaction() as con:
        get(con, 'batch', id)
        items = [item for item in all_records(con, 'item') if item['batch_id'] == id]
        for item in items:
            try:
                check_version(item, {'version': versions.get(item['id'])})
                if item.get('video'):
                    raise ValueError('Đã có video của bản hiện tại.')
                job_id = create_job(con, item, {'kind': 'render', 'version': item['version']})
                queued.append({'item_id': item['id'], 'job_id': job_id})
            except ValueError as error:
                skipped.append({'item_id': item['id'], 'reason': str(error)})
    return jsonify(queued=queued, skipped=skipped)


@app.post('/api/jobs/<id>/retry')
def retry_job(id):
    data = body()
    with transaction() as con:
        job = con.execute('SELECT * FROM jobs WHERE id=?', (id,)).fetchone()
        if not job or job['status'] not in ('failed', 'cancelled'):
            raise ValueError('Chỉ chạy lại tác vụ lỗi hoặc đã dừng.')
        previous = json.loads(job['input'])
        item = get(con, 'item', job['item_id'])
        request_data = {'kind': job['kind'], 'version': data.get('version'), 'connection_id': previous.get('connection_id')}
        if job['kind'] in ('image', 'speech'):
            old_scene = previous['item']['scenes'][int(previous['scene'])]
            matches = [index for index, scene in enumerate(item['scenes']) if old_scene.get('id') and scene.get('id') == old_scene['id']]
            if len(matches) != 1:
                raise ValueError('Cảnh cũ đã thay đổi hoặc thiếu mã. Chọn cảnh trong editor để tạo lại.')
            request_data['scene'] = matches[0]
        job_id = create_job(con, item, request_data)
    return jsonify(id=job_id), 202


@app.post('/api/jobs/<id>/cancel')
def cancel_job(id):
    with transaction() as con:
        updated = con.execute("UPDATE jobs SET status='cancelled',updated=? WHERE id=? AND status='queued'", (now(), id)).rowcount
        if not updated:
            raise ValueError('Chỉ dừng được tác vụ còn chờ. Tác vụ đã chạy cần đợi kết quả.')
    return jsonify(ok=True)


def run_job(job):
    data = json.loads(job['input'])
    item = data['item']
    kind = job['kind']
    if kind == 'render':
        with tempfile.TemporaryDirectory(prefix='render_', dir=DATA) as work:
            result = media.render(item, Path(work))
    else:
        with transaction() as con:
            connection = get(con, 'connection', data['connection_id'])
        provider = adapter(connection, kind)
        if kind == 'text':
            # Send only factual product fields. No account secrets, links or tracking IDs.
            facts = {k: item['product'].get(k) for k in ('name', 'features', 'category', 'price')}
            result = provider.text({'prompt': item['prompts']['text'], 'product': facts, 'channel': item['channel']})
            if not isinstance(result.get('scenes'), list) or not 1 <= len(result['scenes']) <= 12:
                raise ValueError('AI cần trả 1–12 cảnh.')
            result = {'caption': str(result.get('caption', ''))[:10000], 'scenes': [
                {'id': uid('scene'), 'text': str(s.get('text', ''))[:1000], 'narration': str(s.get('narration', ''))[:6000],
                 'image_prompt': str(s.get('image_prompt', ''))[:6000], 'duration': max(1, min(120, float(s.get('duration', 4))))}
                for s in result['scenes']]}
        else:
            index = int(data['scene'])
            scene = item['scenes'][index]
            if kind == 'image':
                reference = media.file_path(scene['image']) if scene.get('image') else None
                result = media.save_asset(provider.image({'prompt': item['prompts']['image'] + '\n' + scene.get('image_prompt', '')}, reference), 'image')
            else:
                result = media.save_asset(provider.speech({'text': scene['narration'], 'voice': item['voice'], 'prompt': item['prompts']['speech']}), 'audio')
    with transaction() as con:
        current = get(con, 'item', item['id'])
        outdated = render_inputs(current) != render_inputs(item) if kind == 'render' else current['version'] != item['version']
        if outdated:
            raise ValueError('Đầu vào đã được sửa trong lúc xử lý. Kết quả cũ chưa áp dụng, hãy chạy lại trên bản mới.')
        current['last_run'] = {'model': connection['model'] if kind != 'render' else 'ffmpeg', 'kind': kind, 'connection_id': data.get('connection_id'), 'prompts': item['prompts'], 'at': now(), 'cost': None}
        if kind == 'text':
            current.update(result)
            changed(con, current, True)
        elif kind in ('image', 'speech'):
            scene = current['scenes'][int(data['scene'])]
            scene['image' if kind == 'image' else 'audio'] = result
            if kind == 'speech':
                scene['spoken_text'] = scene['narration']
            changed(con, current, True)
        else:
            current['video'] = result
            changed(con, current)


def worker():
    while True:
        job = None
        with transaction() as con:
            row = con.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if row:
                job = dict(row)
                con.execute("UPDATE jobs SET status='running',updated=? WHERE id=?", (now(), job['id']))
        if job:
            status, message = 'done', None
            try:
                run_job(job)
            except ValueError as error:
                status, message = 'failed', str(error)
            except Exception:
                status, message = 'failed', 'Dịch vụ hoặc bộ dựng gặp lỗi. Kiểm tra tư liệu, cấu hình API và thử lại.'
            with transaction() as con:
                con.execute('UPDATE jobs SET status=?,error=?,updated=? WHERE id=?', (status, message, now(), job['id']))
        else:
            time.sleep(0.75)


def approve_record(con, item, version):
    check_version(item, {'version': version})
    issues = readiness(item, get(con, 'product', item['product']['id']))
    if issues:
        raise ValueError('. '.join(issues))
    if not item['approved_id']:
        approval = {'id': uid('apr'), 'created': now(), 'snapshot': item}
        put(con, 'approval', approval)
        item['approved_id'] = approval['id']
        put(con, 'item', item)
    return item


@app.post('/api/items/<id>/approve')
def approve(id):
    data = body()
    with transaction() as con:
        item = approve_record(con, get(con, 'item', id), data.get('version'))
    return jsonify(item)


@app.post('/api/reviews/approve')
def approve_many():
    selections = body().get('items')
    if not isinstance(selections, list) or not 1 <= len(selections) <= 200:
        raise ValueError('Chọn từ 1 đến 200 nội dung để duyệt.')
    if any(not isinstance(selection, dict) or not isinstance(selection.get('id'), str) for selection in selections):
        raise ValueError('Mỗi mục duyệt cần mã nội dung và phiên bản đã xem.')
    if len({selection['id'] for selection in selections}) != len(selections):
        raise ValueError('Danh sách duyệt chứa mã nội dung trùng.')
    approved, skipped = [], []
    with transaction() as con:
        for selection in selections:
            try:
                item = get(con, 'item', selection.get('id'))
                approve_record(con, item, selection.get('version'))
                approved.append(item['id'])
            except ValueError as error:
                skipped.append({'item_id': selection.get('id'), 'reason': str(error)})
    return jsonify(approved=approved, skipped=skipped)


@app.get('/api/items/<id>/export')
def export_item(id):
    with transaction() as con:
        item = get(con, 'item', id)
        if not item['approved_id']:
            raise ValueError('Duyệt bản hiện tại trước khi xuất.')
        snapshot = get(con, 'approval', item['approved_id'])['snapshot']
        item['exported_at'] = now()
        put(con, 'item', item)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(media.file_path(snapshot['video']), 'video.mp4')
        if snapshot['scenes'][0].get('image'):
            archive.write(media.file_path(snapshot['scenes'][0]['image']), 'cover.png')
        archive.writestr('caption.txt', snapshot['caption'])
        archive.writestr('affiliate.txt', snapshot['affiliate_url'])
        archive.writestr('product.json', json.dumps({'content_id': id, 'subid': snapshot['subid'], 'product': snapshot['product'], 'channel': snapshot['channel']}, ensure_ascii=False, indent=2))
    stream.seek(0)
    return send_file(stream, as_attachment=True, download_name=id + '.zip')


@app.get('/api/links.csv')
def export_links():
    with transaction() as con:
        items = all_records(con, 'item')
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(['content_id', 'product_id', 'shop_id', 'name', 'channel', 'subid', 'affiliate_url', 'link_checked'])
    for item in items:
        if request.args.get('batch') and item['batch_id'] != request.args['batch']:
            continue
        writer.writerow([item['id'], item['product']['product_id'], item['product']['shop_id'], item['product']['name'], item['channel'], item['subid'], item['affiliate_url'], item['link_checked']])
    return app.response_class('\ufeff' + stream.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=affiliate-links.csv'})


@app.post('/api/posts')
def post_manual():
    data = body()
    url = data.get('url', '').strip()
    external_id = data.get('external_id', '').strip()
    if not (http_url(url) or external_id):
        raise ValueError('Nhập URL hoặc mã bài đã đăng.')
    with transaction() as con:
        item = get(con, 'item', data['item_id'])
        if not item['approved_id']:
            raise ValueError('Cần bản đã duyệt để ghi nhận bài.')
        for post in all_records(con, 'post'):
            if post['channel'] == item['channel'] and (url and post.get('url') == url or external_id and post.get('external_id') == external_id):
                if post['item_id'] != item['id']:
                    raise ValueError('Bài này đã gắn với một nội dung khác. Kiểm tra lại URL hoặc mã bài.')
                return jsonify(post)
        post = {'id': uid('post'), 'item_id': item['id'], 'approval_id': item['approved_id'], 'channel': item['channel'],
                'url': url, 'external_id': external_id, 'created': now(), 'status': 'published', 'tag_status': data.get('tag_status', 'unknown'),
                'product_id': item['product']['id'], 'method': 'manual'}
        put(con, 'post', post)
    return jsonify(post), 201


@app.post('/api/publish')
def publish():
    data = body()
    mode = data.get('mode', 'now')
    schedule = data.get('scheduled_at')
    if mode not in ('now', 'scheduled'):
        raise ValueError('Chọn đăng ngay hoặc lên lịch.')
    if mode == 'scheduled':
        try:
            date = datetime.fromisoformat(schedule)
            if date.tzinfo is None or date <= datetime.now(timezone.utc):
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError('Lịch đăng cần có múi giờ và nằm trong tương lai.')
    account = str(data.get('account', '')).strip()
    if not account:
        raise ValueError('Nhập tài khoản hoặc trang đích trên Muse.')
    with transaction() as con:
        item = get(con, 'item', data['item_id'])
        if not item['approved_id']:
            raise ValueError('Duyệt bản hiện tại trước khi đăng.')
        connection = get(con, 'connection', data['connection_id'])
        if not connection.get('checked'):
            raise ValueError('Kiểm tra kết nối Muse thành công trong Cài đặt trước khi gửi.')
        provider = adapter(connection, 'publish')
        existing = [p for p in all_records(con, 'post') if p['approval_id'] == item['approved_id'] and p.get('account') == account and p.get('method') == 'gateway']
        if existing:
            raise ValueError('Bản duyệt đã có yêu cầu cho tài khoản này. Kiểm tra trạng thái yêu cầu hiện có.')
        snapshot = get(con, 'approval', item['approved_id'])['snapshot']
        post = {'id': uid('post'), 'item_id': item['id'], 'approval_id': item['approved_id'], 'channel': item['channel'], 'account': account,
                'connection_id': connection['id'], 'product_id': item['product']['id'], 'created': now(), 'status': 'verifying',
                'mode': mode, 'scheduled_at': schedule, 'tag_status': 'unknown', 'method': 'gateway'}
        put(con, 'post', post)
    payload = {'request_id': post['id'], 'platform': item['channel'].lower(), 'account': account, 'mode': mode,
               'scheduled_at': schedule if mode == 'scheduled' else None, 'timezone': 'Asia/Ho_Chi_Minh',
               'caption': snapshot['caption'], 'affiliate_url': snapshot['affiliate_url'], 'subid': snapshot['subid'],
               'product': {k: snapshot['product'].get(k) for k in ('product_id', 'shop_id', 'url', 'name')},
               'instruction': str(data.get('instruction', ''))[:4000]}
    try:
        result = provider.publish(payload, media.file_path(snapshot['video']))
        apply_publish_result(post, result)
    except Exception:
        post['error'] = 'Chưa xác định kết quả gửi. Dùng Kiểm tra trạng thái theo mã yêu cầu trước khi gửi lại.'
    with transaction() as con:
        put(con, 'post', post)
    return jsonify(post)


def apply_publish_result(post, result):
    allowed = ('accepted', 'scheduled', 'published', 'failed', 'verifying')
    if result.get('status') not in allowed:
        raise ValueError('Cổng cần trả trạng thái hợp lệ.')
    post['status'] = result['status']
    post['gateway_id'] = str(result.get('job_id', ''))
    post['url'] = result.get('url', '')
    post['external_id'] = str(result.get('post_id', ''))
    post['tag_status'] = result.get('tag_status', 'unknown')
    post.pop('error', None)


@app.post('/api/posts/<id>/check')
def check_post(id):
    with transaction() as con:
        post = get(con, 'post', id)
        connection = get(con, 'connection', post['connection_id'])
    result = adapter(connection, 'publish').status(post['id'])
    apply_publish_result(post, result)
    with transaction() as con:
        put(con, 'post', post)
    return jsonify(post)


@app.post('/api/comments')
def comment_add():
    data = body()
    text = str(data.get('text', '')).strip()
    if not text:
        raise ValueError('Nhập nội dung bình luận.')
    with transaction() as con:
        post = get(con, 'post', data['post_id'])
        snapshot = get(con, 'approval', post['approval_id'])['snapshot']
        key = data.get('external_id') or hashlib.sha256(text.encode()).hexdigest()
        id = hashlib.sha256((post['id'] + ':' + key).encode()).hexdigest()[:32]
        try:
            return jsonify(get(con, 'comment', id))
        except ValueError:
            pass
        product = get(con, 'product', post['product_id'])
        direct = bool(re.search(r'link|mua ở đâu|mua o dau', text.lower())) and product.get('stock') != 'out' and snapshot['link_checked']
        reply = f"Bạn xem {product['name']} ở đây nhé: {snapshot['affiliate_url']}" if direct else ''
        comment = {'id': id, 'post_id': post['id'], 'text': text, 'reply': reply, 'status': 'draft',
                   'reason': '' if direct else 'Cần chọn hoặc xác minh sản phẩm trước khi trả lời.', 'created': now()}
        put(con, 'comment', comment)
    return jsonify(comment), 201


@app.put('/api/comments/<id>')
def comment_update(id):
    data = body()
    with transaction() as con:
        comment = get(con, 'comment', id)
        comment['reply'] = str(data.get('reply', comment['reply']))[:6000]
        if data.get('sent'):
            if not comment['reply'].strip():
                raise ValueError('Nhập câu trả lời trước khi xác nhận đã gửi.')
            comment['status'] = 'sent_manual'
        put(con, 'comment', comment)
    return jsonify(comment)


@app.post('/api/reports/import')
def reports_import():
    data = body()
    source = str(data.get('source', '')).strip()
    period = str(data.get('period', '')).strip()
    if not source or not period:
        raise ValueError('Nhập nguồn và kỳ báo cáo để tránh đếm trùng.')
    headers, rows = read_csv(data.get('csv', ''))
    if not {'subid', 'clicks', 'orders', 'commission_vnd'}.issubset(headers):
        raise ValueError('CSV cần subid, clicks, orders, commission_vnd. Có thể thêm record_id để cập nhật từng dòng.')
    parsed = []
    keys = set()
    for index, row in enumerate(rows, 2):
        key = row.get('record_id') or row['subid'] or 'unmatched'
        if key in keys:
            raise ValueError(f'Dòng {index} trùng khóa. Gộp theo SubID hoặc thêm record_id duy nhất cho mỗi dòng.')
        keys.add(key)
        values = {k: number(row[k], 'sales' if k != 'commission_vnd' else 'price') for k in ('clicks', 'orders', 'commission_vnd')}
        id = hashlib.sha256(f'{source}:{period}:{key}'.encode()).hexdigest()
        parsed.append({'id': id, 'source': source, 'period': period, 'subid': row['subid'].strip(), 'raw': row, **values})
    with transaction() as con:
        snapshots = all_records(con, 'item') + [a['snapshot'] for a in all_records(con, 'approval')]
        for record in parsed:
            matches = {i['id'] for i in snapshots if record['subid'] and i['subid'] == record['subid']}
            record['item_id'] = next(iter(matches)) if len(matches) == 1 else None
            record['reason'] = '' if len(matches) == 1 else 'Thiếu SubID hoặc chưa khớp duy nhất một nội dung.'
            put(con, 'report', record)
    return jsonify(imported=len(parsed))


@app.get('/media/<name>')
def media_file(name):
    return send_file(media.file_path(name), conditional=True)


@app.get('/api/health')
def health():
    return jsonify(ok=True, ffmpeg=bool(shutil.which('ffmpeg')))


@app.get('/')
@app.get('/<path:path>')
def frontend(path='index.html'):
    if path.startswith('api/'):
        return jsonify(error='Không có API này.'), 404
    if (ROOT / 'dist' / path).is_file():
        return send_from_directory(ROOT / 'dist', path)
    if not (ROOT / 'dist' / 'index.html').exists():
        return 'Chạy npm run build để tạo giao diện.', 503
    return send_from_directory(ROOT / 'dist', 'index.html')


def main():
    init()
    threading.Thread(target=worker, daemon=True).start()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 3000)), threaded=True)


if __name__ == '__main__':
    main()
