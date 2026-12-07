"""Run with .venv/bin/python tests/browser_workflow.py.

Requires Playwright and a Chromium executable. Uses its own temporary database,
starts/stops its own server and makes no provider API calls.
"""
import asyncio
import io
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from PIL import Image
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parent.parent


async def verify(base):
    async with async_playwright() as playwright:
        executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
        browser = await playwright.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
        context = await browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        async def api(path, data=None, method='POST'):
            response = await context.request.fetch(base + '/api' + path, method='GET' if data is None else method, data=data)
            assert response.ok, await response.text()
            return await response.json()
        await api('/products/import', {'csv': 'shop_id,product_id,name,stock\n1,2,Sản phẩm kiểm thử,còn hàng\n'})
        await api('/batches', {'product_ids': ['1_2'], 'variants': 2, 'channel': 'TikTok', 'request_id': 'browser-test-12345678'})
        state = await api('/state')
        item = state['items'][0]
        await page.goto(base + '/#batches')
        caption = page.get_by_label('Caption bài đăng', exact=True)
        await caption.fill('Bản nháp giữ khi chuyển màn hình')
        await page.get_by_role('navigation').get_by_role('button', name='Sản phẩm').click()
        await page.get_by_role('navigation').get_by_role('button', name='Lô sản xuất').click()
        await expect(caption).to_have_value('Bản nháp giữ khi chuyển màn hình')
        await page.reload()
        await expect(caption).to_have_value('Bản nháp giữ khi chuyển màn hình')

        # Type another edit after the server commits but before the UI gets its response.
        committed, release = asyncio.Event(), asyncio.Event()
        async def delay_save(route):
            response = await route.fetch()
            committed.set()
            await release.wait()
            await route.fulfill(response=response)
        await page.route('**/api/items/*', delay_save)
        await page.get_by_role('button', name='Lưu chỉnh sửa', exact=True).click()
        await asyncio.wait_for(committed.wait(), 5)
        await caption.fill('Chỉnh sửa gõ trong lúc đang lưu')
        release.set()
        await expect(page.get_by_role('button', name='Lưu chỉnh sửa', exact=True)).to_be_enabled()
        await expect(caption).to_have_value('Chỉnh sửa gõ trong lúc đang lưu')
        await page.unroute('**/api/items/*', delay_save)
        await page.get_by_role('button', name='Lưu chỉnh sửa', exact=True).click()
        await expect(page.get_by_role('button', name='Lưu chỉnh sửa', exact=True)).to_be_disabled()
        saved = next(i for i in (await api('/state'))['items'] if i['id'] == item['id'])
        assert saved['caption'] == 'Chỉnh sửa gõ trong lúc đang lưu'

        # Keep a stale local draft visible when another client saves a new version.
        await caption.fill('Bản nháp cần giữ khi xung đột')
        await api('/items/' + saved['id'], {**saved, 'caption': 'Bản mới từ máy chủ'}, 'PUT')
        await page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        await expect(page.get_by_text('Máy chủ có phiên bản mới.', exact=False)).to_be_visible()
        await page.get_by_role('button', name='Lưu chỉnh sửa', exact=True).click()
        await expect(page.get_by_role('status').filter(has_text='Nội dung đã thay đổi.')).to_be_visible()
        await expect(caption).to_have_value('Bản nháp cần giữ khi xung đột')
        await page.get_by_role('button', name='Bỏ nháp, nạp bản máy chủ', exact=True).click()
        await expect(caption).to_have_value('Bản mới từ máy chủ')

        stream = io.BytesIO()
        Image.new('RGB', (180, 320), '#91a17c').save(stream, 'PNG')
        response = await context.request.post(base + '/api/assets', multipart={'kind': 'image', 'file': {'name': 'fixture.png', 'mimeType': 'image/png', 'buffer': stream.getvalue()}})
        asset = (await response.json())['file']
        state = await api('/state')
        for n, entry in enumerate(state['items']):
            updated = await api('/items/' + entry['id'], {**entry, 'scenes': [{'text': 'Cảnh kiểm thử', 'image': asset, 'duration': 1}], 'silent': True, 'subid': 'browser' + str(n), 'affiliate_url': 'https://shopee.vn/product/1/2'}, 'PUT')
            await api('/items/' + entry['id'], {**updated, 'link_checked': True}, 'PUT')
        await page.reload()
        await page.get_by_role('button', name='Dựng mục đủ tư liệu', exact=True).click()
        await expect(page.get_by_text('2 mục đã vào hàng dựng', exact=False)).to_be_visible()
        for _ in range(60):
            state = await api('/state')
            if all(entry['video'] for entry in state['items']):
                break
            await asyncio.sleep(.5)
        assert all(entry['video'] for entry in state['items'])
        await page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        await page.get_by_role('navigation').get_by_role('button', name='Duyệt & đăng').click()
        await page.get_by_role('checkbox', name='Chọn bài đủ điều kiện duyệt', exact=True).check()
        # A changed item must not be approved using a newer version than the one selected.
        changed = state['items'][0]
        await api('/items/' + changed['id'], {**changed, 'caption': 'Nội dung thay đổi sau khi chọn duyệt'}, 'PUT')
        async with page.expect_response(lambda response: response.url.endswith('/api/state') and response.status == 200):
            await page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        await page.get_by_role('button', name='Duyệt các bài đã chọn', exact=True).click()
        await expect(page.get_by_text('1 mục đã duyệt · 1 mục bỏ qua', exact=False)).to_be_visible()
        await page.get_by_role('checkbox', name='Chọn bài đủ điều kiện duyệt', exact=True).check()
        await page.get_by_role('button', name='Duyệt các bài đã chọn', exact=True).click()
        await expect(page.get_by_text('1 mục đã duyệt · 0 mục bỏ qua', exact=False)).to_be_visible()
        assert all(entry['approved_id'] for entry in (await api('/state'))['items'])
        await page.screenshot(path='/tmp/aff-studio-v02-review.png', full_page=True)
        await page.set_viewport_size({'width': 390, 'height': 844})
        await page.get_by_role('navigation').get_by_role('button', name='Lô sản xuất').click()
        await expect(page.get_by_role('heading', name='Xưởng nội dung')).to_be_visible()
        assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        await browser.close()
        print('PASS browser: draft recovery, in-flight edits, conflicts, bulk render, bulk approval, mobile')


def main():
    with tempfile.TemporaryDirectory(prefix='aff-browser-') as directory:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        with open(Path(directory) / 'server.log', 'w') as log:
            process = subprocess.Popen([sys.executable, '-m', 'server.app'], cwd=ROOT,
                                       env={**os.environ, 'AFF_DATA_DIR': directory, 'PORT': str(port)}, stdout=log, stderr=log)
            try:
                for _ in range(50):
                    try:
                        with urllib.request.urlopen(base + '/api/health', timeout=1):
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError('Test server did not start')
                asyncio.run(verify(base))
            finally:
                process.terminate()
                try:
                    process.wait(5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == '__main__':
    main()
