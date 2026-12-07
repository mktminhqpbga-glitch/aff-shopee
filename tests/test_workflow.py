"""Regression coverage for durable state, render and uncertain publishing."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

TEST_DIR = tempfile.TemporaryDirectory(prefix='aff-test-')
os.environ['AFF_DATA_DIR'] = TEST_DIR.name
from server.app import app, run_job
from server.store import init, transaction, all_records

CSV = 'shop_id,product_id,name,price,sales,rating,commission,stock\n1,2,Đèn,129000,100,4.8,0,còn hàng\n1,2,Đèn mới,139000,120,4.8,0,còn hàng\n,,Thiếu mã,abc,,,,\n'


class Workflow(unittest.TestCase):
    def setUp(self):
        init()
        with transaction() as con:
            con.execute('DELETE FROM records')
            con.execute('DELETE FROM jobs')
        self.client = app.test_client()

    def send(self, path, data, method='post', status=200):
        response = getattr(self.client, method)('/api' + path, json=data)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        return response.get_json()

    def item(self):
        self.send('/products/import', {'csv': CSV})
        self.send('/batches', {'product_ids': ['1_2'], 'variants': 2, 'channel': 'TikTok', 'request_id': 'request-1234567890'}, status=201)
        return self.client.get('/api/state').get_json()['items'][0]

    def test_import_batch_and_repeat(self):
        result = self.send('/products/preview', {'csv': CSV})
        self.assertTrue(result['rows'][1]['duplicate'])
        self.assertIn('error', result['rows'][2])
        item = self.item()
        self.send('/products/import', {'csv': CSV})
        self.send('/batches', {'product_ids': ['1_2'], 'variants': 2, 'channel': 'TikTok', 'request_id': 'request-1234567890'})
        state = self.client.get('/api/state').get_json()
        self.assertEqual(len(state['products']), 1)
        self.assertEqual(state['products'][0]['commission'], 0)
        self.assertEqual(len(state['items']), 2)
        self.send('/items/' + item['id'], {**item, 'caption': 'Mới'}, 'put')
        self.send('/items/' + item['id'], item, 'put', 400)

    def test_render_review_export_and_history(self):
        item = self.item()
        stream = io.BytesIO()
        Image.new('RGB', (240, 320), '#879c71').save(stream, 'PNG')
        asset = self.client.post('/api/assets', data={'kind': 'image', 'file': (io.BytesIO(stream.getvalue()), 'image.png')}).get_json()['file']
        scene = {'text': 'Đèn ngủ cảm ứng', 'narration': '', 'duration': 1, 'image': asset}
        item = self.send('/items/' + item['id'], {**item, 'scenes': [scene], 'silent': True, 'caption': 'Giới thiệu đèn', 'subid': 'tt01', 'affiliate_url': 'https://shopee.vn/product/1/2'}, 'put')
        item = self.send('/items/' + item['id'], {**item, 'link_checked': True}, 'put')
        job_id = self.send('/items/' + item['id'] + '/jobs', {'kind': 'render', 'version': item['version']}, status=202)['id']
        self.send('/items/' + item['id'] + '/jobs', {'kind': 'render', 'version': item['version']}, status=400)
        with transaction() as con:
            job = dict(con.execute('SELECT * FROM jobs WHERE id=?', (job_id,)).fetchone())
        run_job(job)
        item = next(i for i in self.client.get('/api/state').get_json()['items'] if i['id'] == item['id'])
        self.assertTrue(item['video'])
        item = self.send('/items/' + item['id'] + '/approve', {'version': item['version']})
        video, approved_id = item['video'], item['approved_id']
        scenes = [{**scene, 'image_prompt': 'Chỉ đổi chỉ dẫn cho lần tạo ảnh sau'} for scene in item['scenes']]
        item = self.send('/items/' + item['id'], {**item, 'scenes': scenes, 'prompts': {**item['prompts'], 'text': 'Prompt mới'}}, 'put')
        self.assertEqual(item['video'], video)
        self.assertEqual(item['approved_id'], approved_id)
        # Legacy scenes gain IDs without invalidating their rendered output.
        self.assertTrue(item['scenes'][0]['id'])
        exported = self.client.get('/api/items/' + item['id'] + '/export')
        self.assertEqual(exported.status_code, 200)
        self.assertTrue(exported.data.startswith(b'PK'))
        post = self.send('/posts', {'item_id': item['id'], 'url': 'https://tiktok.com/@test/video/1', 'tag_status': 'tagged'}, status=201)
        again = self.send('/posts', {'item_id': item['id'], 'url': post['url']})
        self.assertEqual(post['id'], again['id'])
        comment = self.send('/comments', {'post_id': post['id'], 'text': 'xin link', 'external_id': 'c1'}, status=201)
        self.assertIn('https://shopee.vn/product/1/2', comment['reply'])
        self.send('/comments', {'post_id': post['id'], 'text': 'xin link', 'external_id': 'c1'})
        self.assertEqual(len(self.client.get('/api/state').get_json()['comments']), 1)
        report = {'source': 'Shopee', 'period': '2026-12', 'csv': 'subid,clicks,orders,commission_vnd\ntt01,12,1,5000\n,2,0,0\n'}
        self.send('/reports/import', report)
        self.send('/reports/import', report)
        self.assertEqual(len(self.client.get('/api/state').get_json()['reports']), 2)
        connection = self.send('/connections', {'kind': 'publish', 'provider': 'muse-gateway', 'name': 'Muse', 'base_url': 'https://gateway.example.com/v1', 'api_key': 'test-only'})
        with patch('server.connectors.MuseGateway.check', return_value={'message': 'ok', 'capabilities': ['publish', 'schedule', 'status']}):
            self.send('/connections/' + connection['id'] + '/check', {})
        payload = {'item_id': item['id'], 'connection_id': connection['id'], 'account': 'my-tiktok', 'mode': 'scheduled', 'scheduled_at': '2099-01-01T20:00:00+07:00', 'instruction': 'Đăng đúng lịch'}
        with patch('server.connectors.MuseGateway.publish', side_effect=TimeoutError) as sender:
            uncertain = self.send('/publish', payload)
            self.assertEqual(uncertain['status'], 'verifying')
            sent = sender.call_args.args[0]
            self.assertEqual(sent['platform'], 'tiktok')
            self.assertEqual(sent['scheduled_at'], payload['scheduled_at'])
            self.assertEqual(sent['caption'], item['caption'])
            self.assertEqual(sent['request_id'], uncertain['id'])
        self.send('/publish', payload, status=400)
        with patch('server.connectors.MuseGateway.status', return_value={'status': 'published', 'job_id': 'job1', 'url': 'https://tiktok.com/test', 'post_id': '1', 'tag_status': 'missing'}):
            confirmed = self.send('/posts/' + uncertain['id'] + '/check', {})
            self.assertEqual(confirmed['status'], 'published')
            self.assertEqual(confirmed['tag_status'], 'missing')
        modified = self.send('/items/' + item['id'], {**item, 'caption': 'Bản sửa'}, 'put')
        self.assertIsNone(modified['approved_id'])
        self.assertEqual(modified['video'], item['video'])
        self.assertEqual(self.client.get('/api/items/' + item['id'] + '/export').status_code, 400)
        state = self.client.get('/api/state').get_json()
        self.assertTrue(all(p['approval_id'] == post['approval_id'] for p in state['posts']))

    def test_audio_upload_and_batch_prompt_versions(self):
        import wave
        stream = io.BytesIO()
        with wave.open(stream, 'wb') as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)
            audio.writeframes(b'\x00\x00' * 16000)
        response = self.client.post('/api/assets', data={'kind': 'audio', 'file': (io.BytesIO(stream.getvalue()), 'voice.wav')})
        self.assertEqual(response.status_code, 201)
        from server import media
        self.assertEqual(media.probe(media.file_path(response.get_json()['file']))['streams'][0]['codec_name'], 'mp3')
        item = self.item()
        state = self.client.get('/api/state').get_json()
        payload = {'prompts': state['prompts'], 'versions': {i['id']: i['version'] for i in state['items']}}
        self.send('/batches/' + item['batch_id'] + '/prompts', payload)
        self.send('/batches/' + item['batch_id'] + '/prompts', payload, status=400)
        updated = self.client.get('/api/state').get_json()['items'][0]
        connection = self.send('/connections', {'kind': 'text', 'provider': 'openai-compatible', 'name': 'AI', 'model': 'test-model', 'base_url': 'https://example.com/v1', 'api_key': 'fake'})
        job = self.send('/items/' + updated['id'] + '/jobs', {'kind': 'text', 'version': updated['version'], 'connection_id': connection['id']}, status=202)
        self.send('/jobs/' + job['id'] + '/cancel', {})
        self.send('/jobs/' + job['id'] + '/cancel', {}, status=400)

    def test_etag_invalidates_on_records_and_jobs(self):
        response = self.client.get('/api/state')
        etag = response.headers['ETag']
        with patch('server.app.all_records', side_effect=AssertionError('Cached state should skip payload construction')):
            cached = self.client.get('/api/state', headers={'If-None-Match': etag})
        self.assertEqual(cached.status_code, 304)
        self.assertFalse(cached.data)
        item = self.item()
        response = self.client.get('/api/state', headers={'If-None-Match': etag})
        self.assertEqual(response.status_code, 200)
        etag = response.headers['ETag']
        connection = self.send('/connections', {'kind': 'text', 'provider': 'openai-compatible', 'name': 'AI', 'model': 'test', 'base_url': 'https://example.com/v1', 'api_key': 'fake'})
        job = self.send('/items/' + item['id'] + '/jobs', {'kind': 'text', 'connection_id': connection['id'], 'version': item['version']}, status=202)
        etag = self.client.get('/api/state').headers['ETag']
        self.send('/jobs/' + job['id'] + '/cancel', {})
        self.assertEqual(self.client.get('/api/state', headers={'If-None-Match': etag}).status_code, 200)

    def test_bulk_render_partial_results_retry_and_approval(self):
        item = self.item()
        stream = io.BytesIO()
        Image.new('RGB', (90, 160), '#758c61').save(stream, 'PNG')
        asset = self.client.post('/api/assets', data={'kind': 'image', 'file': (io.BytesIO(stream.getvalue()), 'test.png')}).get_json()['file']
        item = self.send('/items/' + item['id'], {**item, 'silent': True, 'scenes': [{'text': 'Cảnh thử', 'image': asset, 'duration': 1}], 'subid': 'bulk01', 'affiliate_url': 'https://shopee.vn/product/1/2'}, 'put')
        item = self.send('/items/' + item['id'], {**item, 'link_checked': True}, 'put')
        items = self.client.get('/api/state').get_json()['items']
        versions = {entry['id']: entry['version'] for entry in items}
        result = self.send('/batches/' + item['batch_id'] + '/render', {'versions': versions})
        self.assertEqual(len(result['queued']), 1)
        self.assertEqual(len(result['skipped']), 1)
        again = self.send('/batches/' + item['batch_id'] + '/render', {'versions': versions})
        self.assertEqual(len(again['queued']), 0)
        self.assertEqual(len(again['skipped']), 2)
        job_id = result['queued'][0]['job_id']
        self.send('/jobs/' + job_id + '/cancel', {})
        item = self.send('/items/' + item['id'], {**item, 'caption': 'Caption mới sau khi hủy'}, 'put')
        retried = self.send('/jobs/' + job_id + '/retry', {'version': item['version']}, status=202)
        with transaction() as con:
            job = dict(con.execute('SELECT * FROM jobs WHERE id=?', (retried['id'],)).fetchone())
        self.assertEqual(json.loads(job['input'])['item']['caption'], item['caption'])
        # A caption edit during rendering does not waste a video made from the same media.
        item = self.send('/items/' + item['id'], {**item, 'caption': 'Caption sửa trong lúc dựng'}, 'put')
        run_job(job)
        items = self.client.get('/api/state').get_json()['items']
        ready = next(entry for entry in items if entry['id'] == item['id'])
        self.assertTrue(ready['video'])
        self.assertEqual(ready['caption'], 'Caption sửa trong lúc dựng')
        result = self.send('/reviews/approve', {'items': [{'id': entry['id'], 'version': entry['version']} for entry in items]})
        self.assertEqual(result['approved'], [item['id']])
        self.assertEqual(len(result['skipped']), 1)
        self.send('/reviews/approve', {'items': [None]}, status=400)

    def test_wal_reader_and_legacy_schema_upgrade(self):
        import sqlite3
        import threading
        from server import store
        with tempfile.TemporaryDirectory(prefix='aff-legacy-') as directory:
            path = Path(directory)
            with sqlite3.connect(path / 'studio.sqlite') as con:
                con.executescript('CREATE TABLE records(kind TEXT,id TEXT,body TEXT,PRIMARY KEY(kind,id)); CREATE TABLE jobs(id TEXT PRIMARY KEY,item_id TEXT,kind TEXT,status TEXT,input TEXT,error TEXT,created TEXT,updated TEXT);')
                con.execute('INSERT INTO records VALUES(?,?,?)', ('product', 'old', '{"id":"old","name":"Dữ liệu cũ"}'))
            with patch.object(store, 'DATA', path):
                init()
                init()
                errors = []
                def update():
                    try:
                        with transaction() as writer:
                            store.put(writer, 'product', {'id': 'old', 'name': 'Đã cập nhật'})
                    except Exception as error:
                        errors.append(error)
                with transaction(write=False) as reader:
                    self.assertEqual(store.get(reader, 'product', 'old')['name'], 'Dữ liệu cũ')
                    thread = threading.Thread(target=update)
                    thread.start()
                    thread.join(2)
                    finished = not thread.is_alive()
                    self.assertEqual(store.get(reader, 'product', 'old')['name'], 'Dữ liệu cũ')
                thread.join(3)
                self.assertTrue(finished, 'Writer must complete while a WAL reader is open')
                self.assertFalse(errors)
                with transaction(write=False) as con:
                    self.assertEqual(store.get(con, 'product', 'old')['name'], 'Đã cập nhật')
                    self.assertGreater(con.execute("SELECT value FROM metadata WHERE key='revision'").fetchone()['value'], 0)

    def test_secret_redaction_and_publish_contract(self):
        result = self.send('/connections', {'kind': 'publish', 'provider': 'muse-gateway', 'name': 'Muse', 'base_url': 'https://gateway.example.com/v1', 'api_key': 'fake-test-key'})
        self.assertNotIn('secret', result)
        self.assertNotIn('fake-test-key', self.client.get('/api/state').get_data(as_text=True))
        with patch('server.connectors.MuseGateway.check', return_value={'message': 'ok', 'capabilities': ['publish', 'schedule', 'status']}):
            self.send('/connections/' + result['id'] + '/check', {})
        self.send('/publish', {'mode': 'scheduled', 'scheduled_at': '2000-01-01T00:00:00+07:00'}, status=400)
        self.assertEqual(self.client.post('/api/products/import', json={'csv': CSV}, headers={'Origin': 'https://evil.example'}).status_code, 403)


if __name__ == '__main__':
    unittest.main()
