"""Copy this template and implement it using the provider's official API docs.

Register the resulting class in server.connectors.REGISTRY, then expose its name
in the Settings provider select. No network calls occur merely by importing it.
"""
from server.connectors import OpenAICompatible, ProviderError


class ExampleTextConnector(OpenAICompatible):
    capabilities = ('text',)

    def check(self):
        # Use the provider's documented, read-only account/model endpoint.
        raise ProviderError('Điền endpoint kiểm tra theo tài liệu nhà cung cấp.')

    def text(self, payload):
        # payload contains prompt, product facts and channel.
        # self.request preserves TLS verification and masks response errors.
        # Map the provider's result to caption + scenes as described in the docs.
        raise ProviderError('Điền ánh xạ gửi và nhận từ API chính thức.')


class ExamplePublisher(OpenAICompatible):
    capabilities = ('publish',)

    def check(self):
        raise ProviderError('Xác minh quyền publish, schedule và status trước khi bật.')

    def publish(self, payload, video):
        # payload.request_id must be an idempotency key upstream.
        # video is a local Path to the approved MP4. Upload its bytes.
        raise ProviderError('Điền endpoint upload và đăng/lên lịch của Muse.')

    def status(self, request_id):
        # Query by original request_id even when the initial response was lost.
        raise ProviderError('Điền endpoint đối chiếu cùng request_id.')
