# Tạo cổng kết nối cho Aff Studio

Cổng chạy ở máy chủ Python. Giao diện chỉ gửi mã kết nối. Khóa API mã hóa nằm trong SQLite và khóa giải mã nằm tại `.data/secret.key`. Sao lưu cả thư mục `.data` khi chuyển máy. Mỗi máy phục vụ một người vận hành hoặc nhóm tin cậy, với truy cập qua môi trường riêng.

## Hợp đồng cổng AI

| Loại | Nhận | Trả |
| --- | --- | --- |
| text | `prompt`, `product` chứa tên, tính năng, ngành hàng, giá thực có, `channel` | Object `caption`, `scenes`. Mỗi cảnh có `text`, `narration`, `image_prompt`, `duration` từ 1 đến 120 giây. |
| image | `prompt` và đường dẫn ảnh tham chiếu tại máy chủ nếu người dùng đã chọn ảnh | Bytes ảnh PNG/JPEG/WebP. Hệ thống kiểm tra rồi lưu PNG. |
| speech | `text`, `voice`, `prompt` chỉ dẫn giọng | Bytes âm thanh đọc được bởi FFprobe, tối đa 120 giây mỗi cảnh. |

Cổng `openai-compatible` đang dùng `/chat/completions` với JSON object, `/images/generations` hoặc `/images/edits` và ảnh `b64_json`, `/audio/speech`. Model cần hỗ trợ đúng endpoint và tham số. Cổng ảnh dùng kích thước 1024×1536. Tạo cổng riêng cho dịch vụ dùng schema, kích thước, URL ảnh hoặc hàng đợi khác. Prompt giọng chỉ gửi trường `instructions` khi đã bật tùy chọn model hỗ trợ. Kiểm tra `/models` xác nhận kết nối, chức năng Tạo ở editor mới thực sự thử model.

## Hợp đồng cổng Muse để đăng và lên lịch

Đây là hợp đồng do Aff Studio định nghĩa cho lớp kết nối Muse. Cần đối chiếu tài liệu Muse thực tế rồi viết adapter nếu API của Muse khác. Có sẵn lớp `MuseGateway`, chưa xác minh với một dịch vụ Muse thực tế.

### Kiểm tra kết nối

`GET {base_url}/capabilities`, dùng header `Authorization` dạng Bearer. Trả JSON mẫu dưới đây. Trường capabilities xác nhận các thao tác của gateway.

```json
{"capabilities": ["publish", "schedule", "status"], "platforms": ["tiktok", "facebook"]}
```

### Gửi bài

`POST {base_url}/publish`, multipart gồm `video` là bytes MP4 và `payload` là chuỗi JSON.

```json
{
  "request_id": "post_0123456789abcdef",
  "platform": "tiktok",
  "account": "tai-khoan-tren-muse",
  "mode": "scheduled",
  "scheduled_at": "2026-12-20T19:30:00+07:00",
  "timezone": "Asia/Ho_Chi_Minh",
  "caption": "Caption đã duyệt",
  "affiliate_url": "https://example.com/link-da-tao",
  "subid": "ma-bien-the",
  "product": {"product_id": "123", "shop_id": "456", "url": "https://shopee.vn/product/456/123", "name": "Tên sản phẩm"},
  "instruction": "Lệnh bổ sung do người vận hành nhập"
}
```

`mode` nhận `now` hoặc `scheduled`. Với `now`, `scheduled_at` là null. Muse nhận lịch và chịu trách nhiệm kích hoạt đăng. Aff Studio giữ bản đã duyệt, request_id và kết quả từng lần đối chiếu. Nhận bài thành công và gắn sản phẩm thành công có trạng thái riêng vì quyền của từng kênh có thể khác nhau.

Phản hồi mẫu của gateway như sau.

```json
{
  "status": "scheduled",
  "job_id": "muse-job-123",
  "post_id": "",
  "url": "",
  "tag_status": "unknown"
}
```

`status` nhận `accepted`, `scheduled`, `published`, `failed` hoặc `verifying`. `tag_status` nhận `tagged`, `missing` hoặc `unknown`. Khi bài đã lên, cập nhật `post_id` và URL.

### Đối chiếu

`GET {base_url}/status?request_id=post_0123456789abcdef` trả cùng cấu trúc trên. Gateway cần lưu request_id trước khi gọi dịch vụ đăng và dùng cùng request_id để chống gửi trùng. Timeout hoặc phản hồi không hợp lệ đưa hồ sơ về **Cần xác minh**. Aff Studio tra theo request_id cũ và giữ hồ sơ đó, kể cả khi upstream chưa trả job_id.

Cổng hiện tại chặn gửi thêm cùng bản duyệt đến cùng tài khoản. Nếu gateway trả failed và cần gửi lại, đối chiếu và giải quyết tại gateway trước. Thao tác hủy hoặc đổi lịch cần bổ sung vào adapter theo tài liệu Muse.

## Dùng AI viết một cổng mới

1. Đưa cho AI tài liệu API chính thức, file này và `connectors/template.py`.
2. Yêu cầu AI viết một class cho loại cần tích hợp, chuyển đúng đầu vào và đầu ra đã nêu, giữ xác thực TLS và che lỗi có thể chứa khóa hoặc nội dung nhạy cảm.
3. Đăng ký class vào `REGISTRY` trong `server/connectors.py`. Bổ sung lựa chọn provider trong Cài đặt khi cần loại mới, giữ nguyên tên capability `text`, `image`, `speech` hoặc `publish`.
4. Thử payload hợp lệ, sai khóa, thiếu quyền, hạn mức và timeout. Đối với publish, thử mất phản hồi sau khi gateway đã nhận bài rồi gọi status để xác minh không tạo bài thứ hai.
5. Khởi động lại máy chủ, thêm kết nối trong Cài đặt, bấm Kiểm tra rồi chạy thử một nội dung do người vận hành chọn.

Cổng viết thêm cần đọc khóa bằng cơ chế có sẵn ở máy chủ. Giữ khóa ngoài prompt, frontend, log và file xuất. Dịch vụ trả tác vụ bất đồng bộ cần được adapter chờ/tra cứu có giới hạn rồi trả kết quả hoặc lỗi rõ ràng.
