# Aff Studio

Ứng dụng Shopee Affiliate dùng giao diện React và máy chủ Flask, SQLite. Luồng cơ bản gồm nhập sản phẩm, tạo lô, sửa prompt/kịch bản từng cảnh, tải ảnh và audio hoặc tạo qua API, dựng MP4 với FFmpeg, duyệt bản hiện tại, xuất bộ đăng tay, ghi nhận bài, soạn câu trả lời bình luận và đối chiếu báo cáo.

## Cài và chạy

Yêu cầu Python 3.12+, Node 22+, FFmpeg và FFprobe có bộ mã hóa libx264 và bộ lọc subtitles. Môi trường Cloud hiện có Python 3.12, Node 24 và FFmpeg 7.1.

```sh
./scripts/setup.sh
./scripts/start.sh
```

Máy chủ phục vụ giao diện build ở cổng 3000. Khi phát triển giao diện, chạy máy chủ rồi `npm run dev` ở terminal khác. Vite dùng cổng 5173, chuyển `/api` và `/media` về 3000. Mỗi task Cloud đã được cô lập, sử dụng checkout hiện có.

Dữ liệu SQLite, tư liệu, tệp video và khóa mã hóa lưu trong `.data/`, được bỏ qua bởi Git. Khi sao lưu bằng cách chép thư mục, dừng máy chủ rồi sao lưu toàn bộ thư mục này, gồm cả khóa mã hóa. Tiến trình nền khởi động lại cùng máy chủ, tác vụ đang chạy khi máy chủ dừng sẽ báo lỗi để người dùng chạy lại. Dùng một tiến trình máy chủ cho không gian cá nhân này. Chỉ cung cấp qua môi trường riêng hoặc proxy có xác thực, vì ứng dụng hiện dùng một không gian chung và chưa có đăng nhập nhiều người dùng.

## Thử luồng chính

1. Nhập `examples/products.csv`. Mẫu có một sản phẩm minh họa lặp và một dòng thiếu mã để kiểm tra xem trước, gộp trùng và lỗi.
2. Chọn sản phẩm, tạo lô TikTok hoặc Facebook với hai biến thể. Mỗi biến thể giữ bản dữ liệu sản phẩm lúc tạo lô.
3. Trong editor, thêm cảnh, lời đọc, ảnh và audio của mình. Hoặc cài API trong Cài đặt, sửa prompt rồi gọi AI. Với video chỉ hình và phụ đề, bật Dựng không lời đọc.
4. Tạo link qua công cụ Shopee Affiliate của tài khoản, dùng SubID riêng của biến thể, nhập về editor. Lưu rồi mở kiểm tra đích, xác nhận và lưu lại. Mã gợi ý cần được đối chiếu với giới hạn SubID của Shopee.
5. Dựng video, mở Duyệt & đăng để xem lại, duyệt, tải ZIP và đăng tay. Nhập URL bài để ghi nhận. Bản sửa caption cần duyệt lại và vẫn giữ video nếu tư liệu dựng chưa đổi.
6. Trong Bình luận, chọn bài, nhập bình luận xin link rồi sửa hoặc sao chép câu trả lời. Xác nhận đã gửi tay nếu muốn ghi trạng thái.
7. Nhập báo cáo CSV gồm `subid,clicks,orders,commission_vnd`, có thể thêm `record_id`. Cùng nguồn/kỳ/record_id hoặc SubID cập nhật dữ liệu đã có. Chọn kỳ rõ ràng để tránh cộng chồng các báo cáo bao phủ cùng dữ liệu.

## Làm việc với lô và bản nháp

Editor giữ bản nháp kịch bản, prompt, link và tư liệu trên cùng trình duyệt. Mở lại đúng video sau khi chuyển màn hình hoặc tải lại trang sẽ khôi phục phần chưa lưu. Nút Lưu chỉnh sửa gửi bản lên máy chủ. Nếu đang gõ thêm khi yêu cầu lưu chưa trả về, phần vừa gõ vẫn nằm trong bản nháp để lưu tiếp. Khi phiên bản máy chủ đã đổi, tool giữ bản nháp và cho tải JSON để đối chiếu hoặc bỏ nháp để nạp bản máy chủ. Bản nháp trên trình duyệt chỉ có ở thiết bị và trình duyệt đã dùng.

Sửa prompt hoặc mô tả tạo ảnh giữ video và bản duyệt hiện có. Sửa caption hoặc link cần duyệt lại bài. Sửa đầu vào dựng như ảnh, chữ phụ đề, thời lượng hoặc audio đang dùng sẽ yêu cầu dựng lại. Video đang dựng vẫn được áp dụng nếu người dùng chỉ sửa caption hoặc prompt trong lúc chờ, và giữ phần chỉnh sửa mới đó.

Dựng mục đủ tư liệu đưa lô vào hàng đợi bằng một yêu cầu. Kết quả nêu số mục đã vào hàng dựng và lý do từng mục bị bỏ qua, kể cả mục đã có video hoặc phiên bản đã thay đổi. Trong Duyệt & đăng, chọn từng bài hoặc tất cả bài đủ điều kiện rồi duyệt theo lô tối đa 200 bài mỗi lượt. Phiên bản đã chọn được giữ để bỏ qua bài thay đổi trước lúc gửi duyệt. Mục không đủ điều kiện vẫn có lý do riêng. Tác vụ lỗi hoặc đã dừng có nút Chạy lại với bản đã lưu, dùng dữ liệu mới nhất sau khi người dùng lưu chỉnh sửa.

Đồng bộ nền dùng ETag để bỏ qua tải lại dữ liệu khi phiên bản chưa đổi. Tab đang ẩn dừng gọi nền, tab có tác vụ đồng bộ nhanh hơn tab nhàn rỗi. SQLite dùng WAL và giao dịch đọc riêng để giao diện xem dữ liệu trong lúc máy chủ ghi kết quả.

## API và tích hợp

Cài tập trung kết nối viết, ảnh, giọng đọc hoặc đăng Muse. Khóa được mã hóa tại máy chủ và chỉ trả trạng thái đã cài cho frontend. Cổng OpenAI-compatible cần model hỗ trợ đúng schema và endpoint mô tả trong tài liệu. Các lần gọi có thể phát sinh phí từ nhà cung cấp. Chưa có khóa thật được cài hoặc API trả phí nào được gọi khi xây bản này.

Muse nhận MP4 kèm nền tảng TikTok/Facebook, tài khoản, caption, link, sản phẩm, SubID, lệnh bổ sung và lựa chọn đăng ngay/lên lịch có múi giờ. Hợp đồng gateway, mã khung và hướng dẫn để AI viết cổng riêng nằm trong [docs/CONNECTORS.md](docs/CONNECTORS.md). API Muse thực tế vẫn cần tài liệu và thông tin kết nối để viết adapter tương ứng và kiểm thử. Đã có luồng gửi/tra cứu theo request_id và chặn gửi lại khi chưa rõ kết quả.

Đọc sản phẩm tự động, tạo link qua API Shopee, tự đọc/gửi bình luận và thao tác gắn thẻ thực tế trên TikTok/Facebook cần quyền cùng cổng cụ thể. Bản hiện tại dùng nhập file, link do Shopee tạo, ghi nhận bài và sao chép phản hồi. Sản lượng và chi phí chỉ có thể xác nhận sau khi thử tư liệu, tài khoản và dịch vụ thực tế. Chi phí AI chưa được nhà cung cấp trả sẽ giữ là chưa biết.

## Kiểm tra

```sh
npm run build
.venv/bin/python -m unittest discover -s tests -v
```

Kiểm thử dùng dữ liệu riêng trong thư mục tạm, không sửa kho hiện tại. Bao gồm nhập/gộp CSV, phiên bản chống ghi đè, render MP4 thật, duyệt/xuất ZIP, lịch sử bản duyệt, bình luận trùng, báo cáo trùng, che khóa và quyền gửi khác nguồn.

Kiểm thử giao diện dùng Playwright và Chromium, chạy riêng như sau. Có thể đặt biến `CHROMIUM_PATH` nếu trình duyệt ở đường dẫn khác.

```sh
.venv/bin/python tests/browser_workflow.py
```

Bài kiểm tra tự khởi động máy chủ với dữ liệu tạm và dừng máy chủ đó khi xong. Nó kiểm tra khôi phục nháp, gõ thêm khi đang lưu, xung đột phiên bản, dựng/duyệt theo lô và giao diện hẹp.
