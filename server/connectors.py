"""Provider adapters. Secrets are decrypted only in the server process."""
import base64
import json
import os
from pathlib import Path
from urllib.parse import urlparse
import requests
from cryptography.fernet import Fernet
from .store import DATA

KEY_FILE = DATA / 'secret.key'
try:
    fd = os.open(KEY_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    pass
else:
    with os.fdopen(fd, 'wb') as stream:
        stream.write(Fernet.generate_key())
CIPHER = Fernet(KEY_FILE.read_bytes())


def encrypt(value):
    return CIPHER.encrypt(value.encode()).decode() if value else ''


def public(connection):
    return {**{k: v for k, v in connection.items() if k != 'secret'}, 'has_key': bool(connection.get('secret'))}


class ProviderError(ValueError):
    pass


class OpenAICompatible:
    capabilities = ('text', 'image', 'speech')

    def __init__(self, connection):
        self.config = connection
        self.base = connection['base_url'].rstrip('/')
        if urlparse(self.base).scheme != 'https':
            raise ProviderError('Địa chỉ API phải dùng HTTPS.')
        self.headers = {'Authorization': 'Bearer ' + CIPHER.decrypt(connection['secret'].encode()).decode()}

    def request(self, method, path, **kwargs):
        try:
            response = requests.request(method, self.base + path, headers=self.headers, timeout=(15, 150), **kwargs)
        except requests.RequestException:
            raise ProviderError('Không kết nối được API. Kiểm tra địa chỉ, mạng và quyền truy cập.')
        if not response.ok:
            # Provider bodies can contain request echoes or credentials. Never forward them to logs/UI.
            raise ProviderError(f'API trả HTTP {response.status_code}. Kiểm tra model, khóa, quyền hoặc hạn mức.')
        return response

    def check(self):
        self.request('GET', '/models')
        return {'message': 'API models phản hồi thành công. Dùng chức năng tạo để thử model đã chọn.'}

    def text(self, payload):
        schema = ('Trả JSON {"caption": "...", "scenes": [{"text": "chữ trên màn hình", "narration": "lời đọc", "image_prompt": "mô tả ảnh", "duration": 4}]}. '
                  'Dùng tiếng Việt. Chỉ dùng dữ kiện sản phẩm đã cung cấp. Không tự bịa giá, ưu đãi hoặc tính năng.')
        response = self.request('POST', '/chat/completions', json={
            'model': self.config['model'], 'response_format': {'type': 'json_object'},
            'messages': [{'role': 'system', 'content': schema}, {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}]
        }).json()
        try:
            return json.loads(response['choices'][0]['message']['content'])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            raise ProviderError('API cần trả JSON kịch bản đúng cấu trúc đã khai báo.')

    def image(self, payload, reference=None):
        body = {'model': self.config['model'], 'prompt': payload['prompt'], 'size': '1024x1536', 'n': 1}
        if reference:
            with open(reference, 'rb') as stream:
                response = self.request('POST', '/images/edits', data=body, files={'image': ('reference.png', stream, 'image/png')}).json()
        else:
            response = self.request('POST', '/images/generations', json=body).json()
        try:
            entry = response['data'][0]
            if entry.get('b64_json'):
                return base64.b64decode(entry['b64_json'], validate=True)
        except (KeyError, IndexError, ValueError):
            raise ProviderError('API ảnh trả dữ liệu không hợp lệ.')
        raise ProviderError('Cổng ảnh này yêu cầu kết quả b64_json. Thêm cổng riêng nếu API chỉ trả URL hoặc tác vụ.')

    def speech(self, payload):
        body = {'model': self.config['model'], 'voice': payload['voice'], 'input': payload['text'], 'response_format': 'mp3'}
        if payload.get('prompt') and self.config.get('speech_instructions'):
            body['instructions'] = payload['prompt']
        return self.request('POST', '/audio/speech', json=body).content


class MuseGateway(OpenAICompatible):
    """Aff Studio gateway contract, documented in docs/CONNECTORS.md."""
    capabilities = ('publish',)

    def check(self):
        data = self.request('GET', '/capabilities').json()
        required = {'publish', 'schedule', 'status'}
        if not required.issubset(set(data.get('capabilities', []))):
            raise ProviderError('Cổng cần xác nhận publish, schedule và status.')
        return {'message': 'Đã xác nhận khả năng đăng, lên lịch và tra cứu.', 'capabilities': data['capabilities']}

    def publish(self, payload, video):
        with open(video, 'rb') as stream:
            return self.request('POST', '/publish', data={'payload': json.dumps(payload, ensure_ascii=False)},
                                files={'video': ('video.mp4', stream, 'video/mp4')}).json()

    def status(self, request_id):
        return self.request('GET', '/status', params={'request_id': request_id}).json()


REGISTRY = {'openai-compatible': OpenAICompatible, 'muse-gateway': MuseGateway}


def adapter(connection, capability):
    provider = REGISTRY.get(connection['provider'])
    if not provider or capability not in provider.capabilities:
        raise ProviderError('Kết nối chưa hỗ trợ chức năng này.')
    if not connection.get('secret'):
        raise ProviderError('Cần cấu hình API key trong Cài đặt.')
    return provider(connection)
