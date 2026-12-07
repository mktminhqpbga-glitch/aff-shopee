# Các đầu việc xây tool Shopee Affiliate

## Luồng hoạt động đã chốt

**Người vận hành bắt đầu ở màn hình Sản phẩm và kết thúc ở màn hình Báo cáo.** Mặc định mỗi video gắn với một sản phẩm, mỗi biến thể được làm cho một kênh và có một link affiliate theo dõi riêng. Người vận hành chọn sản phẩm, duyệt bài và đăng tay. Tool tự xử lý những bước đã được bật theo từng tích hợp.

| Bước | Người vận hành làm gì | Tool xử lý gì | Điều kiện để đi tiếp |
| --- | --- | --- | --- |
| 1. Nhập và chọn sản phẩm | Nhập CSV hoặc yêu cầu đồng bộ, lọc danh sách và chọn mặt hàng. | Xem trước dữ liệu nhập, gộp mục trùng, cập nhật giá và tồn kho nếu có, tính thứ hạng và hiển thị lý do. | Sản phẩm đã được định danh. Sản phẩm xác nhận hết hàng được giữ trong kho và loại khỏi danh sách sản xuất mới. |
| 2. Tạo lô nội dung | Chọn sản phẩm, kênh, mẫu và số biến thể cho từng sản phẩm. Xác nhận danh sách trước khi chạy. | Tạo một mã cho lô, một mã cho từng biến thể. Mỗi mục giữ bản dữ liệu sản phẩm dùng lúc tạo. Mục nào đã có trong lô được đánh dấu để người dùng quyết định có tạo thêm biến thể hay không. | Đã xác định được sản phẩm, kênh và mẫu của từng mục. |
| 3. Chuẩn bị link và tư liệu | Bổ sung link từ công cụ Shopee nếu tài khoản chưa hỗ trợ tạo qua tích hợp. Sửa dữ liệu hoặc thay ảnh ở mục báo lỗi. | Chạy hai việc song song. Một việc tạo hoặc tiếp nhận link có SubID. Việc còn lại tạo kịch bản, caption, phụ đề và ảnh. Mỗi việc có trạng thái và lỗi riêng. | Tư liệu đầy đủ là điều kiện để dựng. Link hợp lệ là điều kiện để duyệt bài. |
| 4. Dựng video | Xem tiến độ và xử lý mục lỗi nếu được yêu cầu. | Dựng từng video theo hàng đợi. Lưu đầu ra, loại lỗi, số lần thử và chi phí nếu có. Kiểm tra tệp mở được, định dạng phù hợp và có các thành phần mà mẫu yêu cầu. | Có video mở được và liên kết với đúng bản tư liệu. |
| 5. Duyệt bài | Xem video, ảnh bìa, caption, sản phẩm và link trên cùng màn hình. Duyệt, sửa hoặc yêu cầu làm lại. | Đưa bài đủ tư liệu, video và link vào hàng chờ duyệt. Báo giá hoặc ưu đãi cần kiểm tra. Khi duyệt, lưu chính xác phiên bản video, caption và link đã xem. | Bản mới nhất đã được duyệt. Nếu sửa thành phần đã duyệt, cần duyệt lại trước khi xuất hoặc gửi yêu cầu đăng mới. |
| 6. Đăng và ghi nhận bài | Mặc định tải bộ đăng tay, tự gắn sản phẩm trên kênh, rồi nhập URL hoặc mã bài. Có thể chọn tự đăng trên kênh đã xác minh quyền. | Xuất đúng phiên bản đã duyệt. Khi tự đăng, ghi mã tác vụ, mã bài và kết quả gắn sản phẩm. Lưu sản phẩm thực tế được gắn trên bài. | Có hồ sơ bài với kênh, URL hoặc mã bài và sản phẩm thực tế. Tải file chỉ ghi nhận đã xuất bộ. |
| 7. Xử lý bình luận | Xem hàng chờ, sửa hoặc sao chép câu trả lời. Có thể bật tự gửi riêng cho từng kênh hỗ trợ. | Tìm bình luận xin link dưới bài đã ghi nhận. Tra sản phẩm theo bài và chuẩn bị đúng link affiliate. Chuyển yêu cầu chưa rõ hoặc sản phẩm hết hàng sang duyệt. | Có đúng một sản phẩm khớp với câu hỏi và link dùng được thì mới đủ điều kiện tự gửi. |
| 8. Đối chiếu kết quả | Nhập báo cáo Shopee và số liệu kênh, xem các dòng chưa đối chiếu được. | Ghép kết quả theo SubID và mã bài khi có. Hiển thị lượt nhấp, đơn, hoa hồng và chi phí sản xuất ở mức dữ liệu nguồn cung cấp. | Số liệu đã ghép truy ngược được về nội dung. Dòng chưa ghép có lý do và vẫn tìm được trong báo cáo. |

### Màn hình và thao tác chính

| Màn hình | Người dùng cần thấy | Thao tác chính |
| --- | --- | --- |
| **Sản phẩm** | Nguồn, giá, tồn kho, hoa hồng, lý do xếp hạng và mục cần kiểm tra. | Nhập CSV, đồng bộ, lọc, chọn và tạo lô. |
| **Lô sản xuất** | Từng video và trạng thái link, tư liệu, render. Tổng số mục chờ, xong và lỗi. | Bổ sung link, sửa tư liệu, chạy lại riêng mục lỗi và xuất CSV link. |
| **Duyệt và đăng** | Bản xem trước, thông tin sản phẩm, link, phiên bản đã duyệt và kết quả đăng. | Sửa, duyệt, xuất bộ, ghi nhận bài đăng tay hoặc yêu cầu tự đăng. |
| **Bình luận** | Nội dung bình luận, bài nguồn, sản phẩm tìm được, câu trả lời và lý do chuyển duyệt. | Sửa, sao chép, xác nhận đã gửi thủ công hoặc duyệt gửi qua tích hợp. |
| **Báo cáo** | Theo dõi từ sản phẩm tới video và bài đăng, cùng số liệu ghép được và các dòng còn thiếu. | Nhập báo cáo, lọc theo kênh hoặc lô, tra SubID và mở bản ghi liên quan. |
| **Cài đặt** | Nguồn dữ liệu, mẫu nội dung, trình dựng, tài khoản kênh và từng quyền đã kiểm tra. | Chọn công cụ, kiểm tra kết nối và bật riêng từng chế độ tự động. |

### Quy tắc chuyển trạng thái và chạy lại

| Đối tượng | Trạng thái và quy tắc |
| --- | --- |
| **Link affiliate** | **Chờ tạo → Có link → Đã kiểm tra đích**. Mục lỗi hoặc đang chờ nhập tay hiện riêng. Kiểm tra đích xác nhận đúng sản phẩm. Khả năng ghi nhận SubID được kiểm tra bằng báo cáo Shopee và lưu riêng. |
| **Video** | **Chờ tư liệu → Chờ dựng → Đang dựng → Có video**. Mục lỗi lưu công đoạn bị lỗi, phiên bản đầu vào và lý do. Chạy lại giữ nguyên mã biến thể và đầu ra của các mục khác. Muốn thử nội dung khác để đo riêng thì tạo biến thể mới. |
| **Duyệt bài** | **Chờ đủ dữ liệu → Chờ duyệt → Đã duyệt**. Yêu cầu làm lại trả bài về đúng công đoạn. Bản đã duyệt được lưu riêng, kể cả khi bài đã đăng có một bản sửa đang chờ duyệt. |
| **Đăng bài** | Nhánh thủ công đi từ **Đã duyệt → Đã xuất → Đã ghi nhận bài**. Nhánh tự động đi từ **Đã duyệt → Chờ đăng → Đã gửi → Đã xác nhận đăng**. Bài đã xuất bản nhưng thiếu thẻ được đánh dấu **Cần gắn sản phẩm** trên hồ sơ bài hiện có. |
| **Phản hồi bình luận** | **Mới → Có đề xuất → Chờ duyệt hoặc chờ tự gửi → Đã ghi nhận phản hồi**. Mỗi bình luận gốc có một hồ sơ xử lý. Chế độ sao chép cần người dùng xác nhận đã gửi nếu muốn ghi nhận kết quả. |

- Khi tạo lô hoặc tiếp nhận dữ liệu lặp lại, tra mã nguồn hoặc bản ghi đã lưu trước khi tạo bản mới. Các mục khác nhau trong cùng lô vẫn có thể hoàn tất độc lập.
- Khi yêu cầu đăng hoặc trả lời đã gửi đi nhưng kết quả chưa rõ, chuyển sang **Cần xác minh**. Tra cứu theo mã tác vụ, bài hoặc bình luận. Nếu kênh thiếu chức năng tra cứu, người vận hành kiểm tra trên kênh và cập nhật kết quả trước khi được gửi lại.
- Khi một mục bị lỗi, màn hình hiển thị bước lỗi và thao tác phù hợp. Lỗi tạm thời cho phép thử lại, lỗi thiếu dữ liệu cần bổ sung đầu vào, lỗi thiếu quyền chuyển sang phương án thủ công.
- Người vận hành có thể dừng các tác vụ còn chờ. Với tác vụ đã gửi sang dịch vụ ngoài, kiểm tra kết quả hoặc khả năng hủy bên dịch vụ trước khi đổi trạng thái.

### Các bản ghi cần liên kết

| Bản ghi | Thông tin tối thiểu để nối luồng |
| --- | --- |
| Sản phẩm | Mã shop, mã sản phẩm, nguồn, dữ kiện sử dụng và bản cập nhật đã dùng để làm nội dung. |
| Lô và biến thể | Mã lô, mã biến thể, sản phẩm, kênh, mẫu và phiên bản tư liệu. Một lô chứa nhiều biến thể. |
| Link affiliate | Mã biến thể, kênh, SubID, URL affiliate, sản phẩm đích và kết quả kiểm tra. |
| Bản duyệt | Mã biến thể, phiên bản video, caption, ảnh bìa, link và trạng thái duyệt. |
| Bài đã đăng | Kênh, tài khoản, URL hoặc mã bài, bản duyệt dùng để đăng, sản phẩm thực tế và trạng thái gắn thẻ. |
| Bình luận và phản hồi | Mã bài, mã bình luận nếu kênh cung cấp, sản phẩm được xác định, link đã dùng, mã phản hồi và trạng thái gửi. |
| Báo cáo | Nguồn, kỳ dữ liệu, SubID hoặc mã bài nếu có, số liệu gốc và kết quả đối chiếu. |

### Chế độ mặc định và điều kiện bật tự động

- **Sản phẩm và link:** Nhập CSV và nhập link từ công cụ Shopee đủ để chạy luồng cơ bản. Chỉ bật đồng bộ hoặc tự tạo link khi quyền tài khoản, dữ liệu trả về và cách gửi SubID đã được kiểm tra.
- **Dựng video:** Người dùng chọn công cụ sau khi thử cùng một bộ tư liệu. Muse dùng khi đã xác định được công cụ, cách nhận đầu vào và khả năng chạy theo lô. Mẫu FFmpeg là phương án dựng thay thế cần thử với cùng định dạng đầu ra.
- **Đăng bài:** Đăng tay là mặc định. Tự đăng kèm sản phẩm chỉ bật cho kênh đã kiểm tra đủ quyền tạo bài và gắn thẻ. Ghi nhận hai kết quả riêng để xử lý được trường hợp tải video thành công nhưng gắn thẻ lỗi.
- **Bình luận:** Soạn câu trả lời để duyệt hoặc sao chép là mặc định. Tự gửi chỉ bật cho kênh hỗ trợ trả lời và cho phép chèn link, với công tắc tắt và giới hạn gửi. Bình luận mơ hồ giữ ở hàng chờ.

## Checklist triển khai theo từng việc nhỏ

Mỗi mã là một việc có thể kiểm tra riêng. Cột **Cần trước** chỉ các việc phải xong trước khi nối chức năng. Những việc dùng file mẫu có thể bắt đầu trong lúc xác minh tài khoản và công cụ dựng.

**Việc bắt đầu:** Làm S01–S06 để nhập được một file sản phẩm có dòng hợp lệ, dòng lỗi và dòng trùng. Sau đó làm S07–S09 để lọc sản phẩm và tạo lô. Hai nhánh làm link và làm tư liệu bắt đầu từ từng mục của lô.

### A. Nhập, lọc và tạo lô sản phẩm

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| S01 | Chốt cột CSV mẫu. Bắt buộc có tên và một cách định danh gồm cặp mã shop/mã sản phẩm hoặc URL sản phẩm. Giá, hoa hồng, lượt bán, đánh giá, ảnh và tồn kho là cột bổ sung. | — | Có mẫu chứa dòng hợp lệ, dòng thiếu định danh và dòng trùng. |
| S02 | Đọc CSV và cho ghép tên cột từ tệp với các trường của tool. | S01 | Mở được tệp UTF-8 có tiếng Việt. Bỏ qua được các cột ngoài mẫu một cách rõ ràng. |
| S03 | Kiểm tra từng dòng, chuẩn hóa kiểu số và xác định mã sản phẩm từ URL khi có thể. | S02 | Giá sai hoặc URL chưa xác định được hiển thị lỗi theo dòng. Giá trị trống được giữ là chưa biết. |
| S04 | Hiển thị bản xem trước, số dòng hợp lệ và danh sách lỗi trước khi nhập. | S03 | Người dùng xem được lỗi và chỉ xác nhận nhập các dòng hợp lệ. |
| S05 | Lưu và cập nhật sản phẩm theo cặp mã shop/mã sản phẩm. Giữ ghi chú và lựa chọn của người dùng. | S03 | Nhập lại cùng tệp không tăng số sản phẩm. Tệp có giá mới cập nhật đúng sản phẩm. |
| S06 | Nối màn hình nhập với kho sản phẩm. Hiển thị kết quả sau khi lưu và cho xuất danh sách dòng lỗi. | S04, S05 | Nhập một tệp lẫn dòng tốt và lỗi, sau đó mở lại thấy đúng các sản phẩm đã lưu. |
| S07 | Làm bộ lọc giá, ngành hàng, đánh giá, hoa hồng và tồn kho. Cho lọc riêng mục thiếu dữ liệu. | S06 | Bộ lọc phân biệt hoa hồng bằng 0 với trường chưa có dữ liệu. |
| S08 | Xếp hạng có lý do. Bổ sung mức tăng lượt bán khi kho có các lần cập nhật để so sánh. | S06 | Sản phẩm có lý do xếp hạng. Sản phẩm thiếu lịch sử hiển thị căn cứ hiện có. |
| S09 | Chọn sản phẩm, kênh, mẫu và số biến thể. Xem trước rồi tạo lô có mã cho từng mục. | S07, S08 | Hai biến thể của cùng một sản phẩm có hai mã. Có thể truy ngược về dữ liệu sản phẩm dùng khi tạo lô. |

### B. Link affiliate và SubID

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| L01 | Kiểm tra cách Shopee Affiliate nhận SubID, trả link và ghi SubID trong báo cáo trên tài khoản thực tế. | — | Có một mẫu link và kết quả kiểm tra quyền, định dạng SubID và trường báo cáo. |
| L02 | Lưu hồ sơ link cho từng biến thể và kênh. Cấp SubID theo định dạng đã xác minh. | S09, L01 | Hai biến thể có mã riêng. Mở lại cùng biến thể dùng đúng mã đã cấp. |
| L03 | Thêm màn hình nhập link đã tạo từ công cụ Shopee. Hỗ trợ gắn link theo mã biến thể hoặc SubID. | S09 | Một dòng có mã tham chiếu sai báo lỗi mà vẫn giữ các dòng đúng. |
| L04 | Kiểm tra đích của link và đánh dấu những link cần xác minh. Theo dõi độ khớp SubID trong báo cáo bằng trạng thái riêng. | L03 | Link trỏ nhầm sản phẩm được giữ ở trạng thái cần kiểm tra. |
| L05 | Xuất CSV theo lô với mã sản phẩm, biến thể, kênh, SubID, link và trạng thái. | L02, L04 | Xuất được danh sách có tiếng Việt và nhìn thấy mục còn thiếu link. |
| L06 | Tạo link qua tích hợp nếu tài khoản hỗ trợ. Lưu kết quả và xử lý mục lỗi riêng. | L01, L02, L04 | Tích hợp trả đúng link trên tài khoản thử. Yêu cầu lặp dùng lại hồ sơ đã có. |

### C. Kịch bản, ảnh và tư liệu

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| T01 | Định nghĩa một mẫu video gồm câu mở, thứ tự cảnh, lời thoại, phụ đề, caption và cảnh kết. | S09 | Có thể điền tay một mẫu hoàn chỉnh từ dữ liệu sản phẩm. |
| T02 | Tạo bản nháp chữ từ mẫu và thông tin sản phẩm. Đánh dấu giá, ưu đãi hoặc tính năng cần duyệt. | T01 | Sản phẩm thiếu giá tạo được bản nháp có cờ kiểm tra, không điền giá suy đoán. |
| T03 | Chọn ảnh nguồn được phép dùng và tạo ảnh bìa, ảnh từng cảnh. | T01 | Ảnh bìa và từng cảnh mở được, có tham chiếu nguồn và đúng sản phẩm. |
| T04 | Cho sửa chữ, đổi ảnh và tạo lại riêng từng phần. Lưu phiên bản tư liệu. | T02, T03 | Thay ảnh một cảnh giữ nguyên lời thoại và các cảnh khác. |
| T05 | Kiểm tra tư liệu đã đủ trước khi đưa sang dựng. Chỉ rõ cảnh hoặc tệp còn thiếu. | T04 | Bản đủ tư liệu gửi dựng được. Bản thiếu ảnh báo đúng cảnh cần bổ sung. |

### D. Dựng video và xử lý theo lô

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| V01 | Thử đúng công cụ Muse bằng một bộ tư liệu mẫu. Kiểm tra đầu vào, đầu ra, cách chạy theo lô, phí và giới hạn. Nếu cần, thử FFmpeg với cùng mẫu. | — | Có một MP4 thử và ghi rõ công cụ dùng được, giới hạn cùng chi phí đo được. |
| V02 | Nối bộ tư liệu của một biến thể với công cụ dựng đã chọn, gồm ảnh, giọng đọc và phụ đề. | T05, V01 | Tạo được một MP4 dọc đúng sản phẩm, mở được hình và tiếng. |
| V03 | Kiểm tra chất lượng kỹ thuật của đầu ra và lưu đường dẫn, phiên bản, cấu hình dựng. | V02 | Tệp hỏng bị báo lỗi. Tệp hợp lệ mở được từ đúng mục trong lô. |
| V04 | Tạo tác vụ riêng cho mỗi mục của lô. Hiển thị chờ, đang dựng, có video hoặc lỗi. Áp dụng giới hạn chạy song song. | V03 | Các mục có tiến độ độc lập và lô giữ kết quả của mục đã xong. |
| V05 | Phân loại lỗi, cho chạy lại riêng và giữ các đầu ra đã thành công. | V04 | Một mục lỗi được sửa và dựng lại mà không dựng lại hoặc nhân đôi các mục còn lại. |
| V06 | Lưu số lần thử, số video dùng được và chi phí nếu nhà cung cấp trả dữ liệu. | V05 | Xem được chi phí mỗi video được duyệt. Chi phí chưa biết có trạng thái riêng. |

### E. Duyệt, xuất và đăng tay

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| D01 | Làm màn hình xem MP4, ảnh bìa, caption, sản phẩm và link cạnh nhau. | V03, L04 | Một mục thiếu link vẫn xem được video và thấy lý do chưa thể duyệt. |
| D02 | Thêm thao tác duyệt, sửa hoặc yêu cầu làm lại từng mục. Cho duyệt theo lô đối với các mục hợp lệ. | D01 | Các mục đủ điều kiện được duyệt. Mục thiếu link hoặc video vẫn ở hàng chờ. |
| D03 | Lưu đúng phiên bản đã duyệt. Sửa nội dung tạo bản cần duyệt lại và giữ lịch sử bản cũ. | D02 | Đổi caption sau khi duyệt tạo bản mới. Bản bài đã đăng vẫn truy về đúng phiên bản cũ. |
| D04 | Xuất MP4, ảnh bìa, caption, link và thông tin gắn sản phẩm. Đặt tên bộ theo mã nội dung. | D03 | Tải hai lần cho cùng phiên bản trả đúng bộ. Tải file không đổi trạng thái sang đã đăng. |
| D05 | Ghi nhận bài đăng tay bằng kênh, URL hoặc mã bài và sản phẩm thực tế đã gắn. | D04 | Mở hồ sơ bài thấy đúng sản phẩm, bản duyệt và link. Nhập lại cùng bài không tạo hồ sơ trùng. |

### F. Tự đăng và gắn sản phẩm

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| P01 | Xác minh quyền tải video, xuất bản, gắn sản phẩm và kiểm tra trạng thái trên kênh đích. | — | Mỗi quyền có kết quả riêng. Kênh thiếu quyền phù hợp vẫn dùng được luồng đăng tay. |
| P02 | Tạo tác vụ tự đăng từ bài đã duyệt và chọn tài khoản đích. Tách kết quả xuất bản khỏi kết quả gắn sản phẩm. | D03, P01 | Bài thử có mã bài và trả về trạng thái gắn thẻ. |
| P03 | Thêm đối chiếu khi yêu cầu mất kết nối và xử lý bài đã đăng nhưng thiếu thẻ. | P02 | Khi kết quả chưa rõ, tác vụ chờ xác minh. Bài đã lên thiếu thẻ được xử lý trên chính bài đó. |
| P04 | Kiểm tra toàn nhánh tự đăng và công tắc bật theo kênh. | P03, D05 | Một bài thử gắn đúng sản phẩm khi kênh hỗ trợ. Khi tắt tự đăng, người dùng xuất và ghi nhận bài tay được. |

### G. Bình luận và link trả lời

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| B01 | Cho dán bình luận và chọn bài nguồn. Kiểm tra khả năng lấy bình luận tự động trên kênh. | D05 | Bình luận hiển thị dưới đúng bài ngay cả khi nhập tay. |
| B02 | Nhận diện câu hỏi xin link và tra sản phẩm trong hồ sơ bài. | B01 | Bài một sản phẩm trả đúng mặt hàng. Bài có nhiều món và câu hỏi mơ hồ chuyển sang duyệt. |
| B03 | Soạn câu trả lời có link. Cho sửa, sao chép và ghi nhận gửi tay. | B02, L04 | Bình luận có link đúng. Link chưa kiểm tra hoặc hàng hết được đưa vào hàng duyệt. |
| B04 | Kết nối đọc và gửi phản hồi khi có quyền. Thêm công tắc, giới hạn gửi và đối chiếu phản hồi khi kết quả chưa rõ. | B03, P01 | Nhận lại cùng mã bình luận không gửi lặp. Tắt công tắc giữ được luồng soạn tay. |

### H. Báo cáo, nghiệm thu và đồng bộ bổ sung

| Mã | Việc cần làm | Cần trước | Nghiệm thu |
| --- | --- | --- | --- |
| R01 | Xác định cột báo cáo Shopee và kênh. Nhập thử tệp báo cáo, lưu dữ liệu gốc và lỗi theo dòng. | — | Có dữ liệu nhập được và bảng giải thích khóa đối chiếu mà nguồn cung cấp. |
| R02 | Ghép số liệu theo SubID hoặc mã bài. Hiển thị riêng các dòng chưa khớp. | R01, L05, D05 | Mở một video thấy số liệu của nó khi báo cáo đủ khóa. Số tổng giữ ở đúng mức tổng. |
| R03 | Nhập lại và cập nhật báo cáo theo mã bản ghi hoặc kỳ báo cáo đã xác minh. | R02 | Nhập cùng file hai lần không đếm đôi. Bản cập nhật thay đúng số liệu. |
| R04 | Làm màn hình theo dõi lô, lỗi, kết quả và chi phí. Gắn nút mở lại đúng công đoạn. | V06, R03 | Từ mục lỗi mở được đúng tác vụ. Từ số liệu báo cáo truy lại được bài và biến thể tương ứng. |
| R05 | Chạy nghiệm thu luồng đăng tay với dữ liệu mẫu và một bài thực tế. | D05, B03, R03 | Có sản phẩm, link, video, bài đã ghi nhận, câu trả lời mẫu và kết quả đối chiếu. |
| R06 | Xác minh và nối nguồn sản phẩm tự động nếu tài khoản có quyền. Dùng lại quy tắc kiểm tra và chống trùng của luồng CSV. | S06 | Nhập CSV rồi đồng bộ cùng mặt hàng chỉ cập nhật một hồ sơ, có ghi rõ nguồn. |

### Điểm bàn giao theo thứ tự phụ thuộc

1. **Có kho sản phẩm và lô nội dung** khi hoàn thành S01–S09. Lấy một tệp có dòng lỗi và dòng trùng để kiểm chứng trước khi bắt đầu lô thật.
2. **Có bản để duyệt và bộ đăng tay** khi nối nhánh link L01–L05 với nhánh tư liệu T01–T05 và dựng V01–V06, qua D01–D04.
3. **Có luồng sử dụng hằng ngày** khi ghi nhận được bài bằng D05, soạn phản hồi bằng B01–B03 và đối chiếu báo cáo bằng R01–R05.
4. **Mở thêm tự động hóa theo quyền đã xác minh.** L06 cho tự tạo link, P01–P04 cho tự đăng, B04 cho tự gửi phản hồi và R06 cho tự lấy sản phẩm. Mỗi tích hợp có thể nghiệm thu độc lập với các tích hợp còn lại.

## 1. Kho sản phẩm và bộ tìm sản phẩm hot

- [ ] Xác minh nguồn dữ liệu Shopee mà tài khoản được phép sử dụng. Làm chức năng nhập CSV và kết nối tự lấy sản phẩm nếu nguồn hỗ trợ.
- [ ] Lưu mã sản phẩm, mã shop, URL, tên, ảnh, giá, lượt bán, đánh giá, hoa hồng và tình trạng hàng theo dữ liệu thực có. Gộp bản ghi trùng theo mã shop và mã sản phẩm.
- [ ] Làm bộ lọc theo ngách, giá, đánh giá và hoa hồng. Xếp hạng theo tiêu chí cấu hình được, dùng mức tăng lượt bán nếu có dữ liệu lịch sử. Hiển thị lý do xếp hạng và các trường còn thiếu.
- [ ] Cho phép chọn nhiều sản phẩm để đưa vào danh sách làm nội dung.

### Luồng thao tác

1. Người dùng chọn **Nhập sản phẩm** và đưa vào một tệp CSV. Màn hình xem trước cho ghép tên cột của tệp với các trường trong tool và chỉ rõ dòng nào cần sửa. Dòng hợp lệ được nhập, lỗi của các dòng còn lại được gom để sửa rồi nhập lại.
2. Tool ghép dữ liệu theo mã shop và mã sản phẩm. Khi nguồn có bản ghi mới, cập nhật các trường do nguồn cung cấp. Giữ nguyên ghi chú, nhãn và trạng thái chọn do người dùng đặt. Với những dòng chỉ có URL, thử xác định sản phẩm từ URL rồi đưa các dòng chưa định danh được vào danh sách cần kiểm tra.
3. Trên màn hình **Sản phẩm**, người dùng chọn ngách, khoảng giá, đánh giá tối thiểu, hoa hồng tối thiểu và tình trạng còn hàng. Mỗi kết quả hiển thị căn cứ xếp hạng, ví dụ “lượt bán tăng, đánh giá cao”. Khi thiếu lịch sử, hiển thị rõ rằng thứ hạng dựa trên dữ liệu hiện có. Hoa hồng chưa biết có trạng thái riêng, khác với giá trị 0.
4. Người dùng đánh dấu sản phẩm và chọn **Tạo nội dung**. Tool tạo danh sách sản xuất với mã tham chiếu tới đúng sản phẩm và phiên bản dữ liệu dùng làm nội dung.

**Đầu vào**

CSV hoặc dữ liệu trả về từ kết nối Shopee mà tài khoản có quyền dùng.

**Đầu ra và dữ liệu giữ lại**

Danh mục sản phẩm, nguồn và thời điểm cập nhật, lịch sử giá và lượt bán khi có, nguyên nhân xếp hạng, danh sách đã chọn và báo cáo lỗi nhập.

**Tình huống cần thử**

Tệp chứa một sản phẩm lặp lại, một dòng lỗi và một sản phẩm chưa biết hoa hồng. Các dòng hợp lệ vẫn được nhập, mục trùng chỉ xuất hiện một lần và giá trị chưa biết hiển thị riêng.

**Hoàn thành khi** nhập lại cùng danh sách không tạo sản phẩm trùng và người dùng lọc, xếp hạng, chọn được sản phẩm.

## 2. Tạo link affiliate, gắn SubID và xuất file

- [ ] Xác minh cách tài khoản Shopee Affiliate tạo link, chấp nhận SubID và xuất báo cáo. Kết nối phương thức được hỗ trợ. Thêm chỗ nhập link tạo từ công cụ Shopee khi cần.
- [ ] Đặt quy ước tạo SubID theo mã nội dung, biến thể và kênh trong giới hạn của Shopee. Dùng lại link đã lưu khi chạy lại cùng yêu cầu.
- [ ] Lưu mã sản phẩm, mã nội dung, kênh, SubID và link. Xuất CSV UTF-8 cho các mục đã chọn.

### Luồng thao tác

1. Người dùng chọn sản phẩm, kênh và nội dung sẽ dùng link. Tool chuẩn bị một SubID theo quy ước đã xác minh với Shopee. Hai biến thể cần đo riêng có mã riêng.
2. Nếu tài khoản hỗ trợ tạo link qua tích hợp, tool gửi URL sản phẩm và thông tin theo dõi qua phương thức đó. Nếu dùng công cụ tạo link của Shopee, màn hình cung cấp danh sách URL và SubID cần tạo, sau đó cho nhập lại link đã tạo.
3. Màn hình **Link affiliate** hiển thị mục nào đã tạo, mục nào thiếu link và mục nào cần kiểm tra. Kiểm tra link mẫu mở đúng sản phẩm. Ghi nhận riêng việc SubID có xuất hiện trong báo cáo thực tế hay không, vì mở đúng trang chỉ xác nhận được đích đến.
4. Người dùng tải CSV gồm mã shop, mã sản phẩm, tên sản phẩm, mã nội dung, biến thể, kênh, SubID, URL gốc, link affiliate và trạng thái. Hàng thiếu link được đánh dấu rõ.

**Đầu vào**

Sản phẩm đã chọn, nội dung hoặc biến thể, kênh và phương thức tạo link của tài khoản Shopee Affiliate.

**Đầu ra và dữ liệu giữ lại**

Bảng ánh xạ sản phẩm–nội dung–kênh–SubID, link trả về, trạng thái kiểm tra và lỗi của từng mục.

**Tình huống cần thử**

Tạo link cho hai biến thể của cùng sản phẩm, sau đó gửi lại yêu cầu của một biến thể. Hai biến thể đo riêng có hai SubID, lần gửi lại dùng bản ghi đã có.

**Hoàn thành khi** link mẫu mở đúng sản phẩm, CSV tra được link của từng nội dung và SubID đối chiếu được ở mức chi tiết báo cáo Shopee cung cấp.

## 3. Tạo kịch bản, caption và ảnh

- [ ] Xây mẫu nội dung gồm câu mở đầu, các cảnh, lời thoại, phụ đề, caption và lời kêu gọi hành động.
- [ ] Tạo ảnh bìa và ảnh minh họa từ tư liệu được phép dùng. Kiểm tra ảnh thể hiện đúng sản phẩm và kịch bản bám theo dữ liệu sản phẩm.
- [ ] Lưu từng bộ tư liệu theo mã nội dung. Cho phép sửa hoặc tạo lại riêng phần chữ và phần ảnh.

### Luồng thao tác

1. Người dùng chọn sản phẩm, mẫu nội dung, giọng văn và kiểu video. Tool lấy các dữ kiện đã lưu của sản phẩm để đưa vào nội dung.
2. Tạo bản nháp gồm câu mở đầu, thứ tự cảnh, lời đọc từng cảnh, chữ trên màn hình, caption và lời kêu gọi hành động. Trường sản phẩm chưa có căn cứ được đánh dấu để bổ sung. Giá và ưu đãi cần duyệt lại trước khi dùng trong bài.
3. Tạo ảnh bìa và ảnh minh họa từ tư liệu được phép dùng. Với ảnh minh họa sản phẩm, người duyệt kiểm tra màu sắc, kiểu dáng và chi tiết khớp mặt hàng thực tế.
4. Màn hình **Nội dung** cho sửa từng cảnh, thay ảnh và tạo lại từng phần. Mỗi bản lưu liên kết với phiên bản tư liệu nguồn và sản phẩm tương ứng.

**Đầu vào**

Hồ sơ sản phẩm, ảnh nguồn được phép sử dụng, mẫu nội dung, giọng văn và yêu cầu định dạng của kênh.

**Đầu ra và dữ liệu giữ lại**

Bộ tư liệu theo mã nội dung gồm kịch bản từng cảnh, lời đọc, nội dung phụ đề, caption, ảnh bìa và ảnh từng cảnh.

**Tình huống cần thử**

Tạo nội dung cho sản phẩm thiếu giá hoặc thông số. Bản nháp gắn cờ chỗ thiếu. Thay ảnh một cảnh giữ được lời thoại và những cảnh còn lại.

**Hoàn thành khi** một sản phẩm đã chọn tạo được bộ tư liệu có thể chỉnh sửa và đủ để chuyển sang dựng video.

## 4. Dựng video bằng Muse và xử lý theo lô

- [ ] Xác định công cụ Muse cụ thể, đầu vào, đầu ra, khả năng chạy theo lô và cách tính phí. Tích hợp nếu Muse hỗ trợ tự động hóa phù hợp. Dùng mẫu dựng FFmpeg nếu cần một phương án dựng theo lô khác.
- [ ] Ghép cảnh, ảnh, giọng đọc và phụ đề. Xuất MP4 dọc và lưu video theo mã nội dung.
- [ ] Xây hàng đợi render với trạng thái, giới hạn số tác vụ đồng thời, thông báo lỗi và nút chạy lại từng mục. Giữ kết quả đã thành công khi một phần của lô bị lỗi.
- [ ] Ghi số video đạt chuẩn, số lượt chạy lại và chi phí tạo ảnh, giọng đọc, render, lưu trữ theo lô để tính chi phí mỗi video dùng được.

### Luồng thao tác

1. Xác nhận chính xác Muse là công cụ nào. Thử với một video mẫu để kiểm tra cách đưa ảnh, giọng và phụ đề vào, cách lấy tệp đầu ra, giới hạn xử lý đồng thời và phí thực tế. Trường hợp Muse thiếu cách chạy theo lô phù hợp, kiểm tra mẫu dựng FFmpeg bằng cùng bộ tư liệu.
2. Người dùng chọn các bản nháp đủ tư liệu và gửi vào **Hàng đợi dựng**. Tool lập tác vụ riêng cho từng video và lưu phiên bản kịch bản, ảnh, giọng đọc, phụ đề và cấu hình dựng đã chọn.
3. Mỗi tác vụ chuyển qua các trạng thái **Chờ dựng → Đang dựng → Có video** hoặc **Lỗi**. Lỗi tạm thời có thể thử lại trong giới hạn cấu hình. Thiếu ảnh hoặc tệp đầu vào sai được đưa về cho người dùng sửa. Chạy lại một mục giữ nguyên kết quả của những mục đã xong.
4. Kiểm tra đầu ra mở được, có tỷ lệ dọc phù hợp kênh, có âm thanh nếu mẫu yêu cầu và có phụ đề đúng thứ tự cảnh. Ghi chi phí theo dịch vụ, lượt dựng lại và số video được duyệt để tính chi phí mỗi video dùng được.

**Đầu vào**

Bộ tư liệu theo mã nội dung, mẫu dựng, giọng đọc và định dạng đầu ra.

**Đầu ra và dữ liệu giữ lại**

Tệp MP4, ảnh bìa kèm theo, phiên bản đầu vào, trạng thái, thông tin lỗi, số lần thử và chi phí từng tác vụ khi đo được.

**Tình huống cần thử**

Một lô có một mục thiếu ảnh và các mục còn lại hợp lệ. Các video hợp lệ vẫn hoàn tất. Bổ sung ảnh rồi dựng lại mục lỗi tạo một kết quả dùng được cho mục đó.

**Hoàn thành khi** chạy được một lô nhiều video, từng video truy được về sản phẩm, phụ đề và âm thanh xem được, mục lỗi có thể chạy lại riêng mà không tạo đầu ra trùng.

## 5. Duyệt nội dung và xuất bộ đăng tay

- [ ] Làm màn hình xem sản phẩm, ảnh bìa, video, caption và link trong cùng một mục.
- [ ] Thêm thao tác sửa, duyệt, yêu cầu làm lại và duyệt theo lô. Quản lý trạng thái từ nháp đến đã đăng.
- [ ] Xuất video, ảnh bìa, caption, link và thông tin sản phẩm cần gắn. Cho phép người dùng lưu URL hoặc mã bài sau khi đăng tay.

### Luồng thao tác

1. Màn hình **Duyệt bài** đặt video, ảnh bìa, caption, mặt hàng và link affiliate cạnh nhau. Người duyệt kiểm tra âm thanh, phụ đề, đúng sản phẩm, giá hoặc ưu đãi được nêu và link mở đúng đích.
2. Người duyệt chọn **Duyệt**, **Chỉnh sửa** hoặc **Yêu cầu làm lại**. Duyệt theo lô áp dụng cho các mục đã chọn và đủ điều kiện. Thay video, caption hoặc sản phẩm sau khi duyệt sẽ đưa bản mới trở lại hàng chờ duyệt.
3. Với bài đã duyệt, **Xuất để đăng tay** chuẩn bị MP4, ảnh bìa, caption có thể sao chép, link và thông tin mặt hàng cần gắn. Mỗi bộ mang mã nội dung để phân biệt khi xuất theo lô.
4. Sau khi đăng tay, người dùng nhập kênh, URL hoặc mã bài và sản phẩm thực tế đã gắn. Tool lưu bản nội dung đã dùng để đối chiếu bình luận và báo cáo.

**Đầu vào**

Video đã dựng, bộ tư liệu và link affiliate của đúng sản phẩm.

**Đầu ra và dữ liệu giữ lại**

Phiên bản đã duyệt, ghi chú yêu cầu sửa, bộ đăng tay và hồ sơ bài đã đăng.

**Tình huống cần thử**

Sửa caption của bài đã duyệt khiến bản mới cần duyệt lại. Lưu URL sau khi đăng giúp tra lại đúng phiên bản nội dung và sản phẩm đã gắn.

**Hoàn thành khi** người vận hành lấy được một bộ nội dung đã duyệt để đăng tay và lưu bài đã đăng về đúng sản phẩm.

## 6. Tự đăng bài và gắn sản phẩm

- [ ] Kiểm tra quyền đăng bài và quyền gắn thẻ sản phẩm riêng trên kênh đích. Kết nối kênh qua phương thức được hỗ trợ.
- [ ] Đưa bài đã duyệt vào hàng đợi đăng khi người dùng chọn tự đăng. Gửi video, caption và mã sản phẩm, rồi lưu mã bài từ kênh.
- [ ] Kiểm tra trạng thái bài trước khi chạy lại để tránh đăng trùng. Báo rõ lỗi thiếu quyền hoặc lỗi gắn thẻ. Cho phép xuất bộ đăng tay khi tích hợp thiếu quyền.

### Luồng thao tác

1. Màn hình **Kết nối kênh** hiển thị riêng khả năng tải video, xuất bản, gắn thẻ sản phẩm, đọc trạng thái bài và trả lời bình luận. Quyền cần được xác minh trên tài khoản và kênh thực tế.
2. Người dùng chọn **Tự đăng** cho bài đã duyệt, kiểm tra tài khoản đích và mã sản phẩm cần gắn rồi xác nhận gửi. Mỗi bài trên một kênh có một tác vụ đăng riêng.
3. Tool lưu mã tác vụ hoặc mã bài mà nền tảng trả về và xác minh kết quả. Với bài đã lên nhưng thiếu thẻ, hiển thị **Cần gắn sản phẩm** để xử lý trên chính bài đó.
4. Nếu yêu cầu bị gián đoạn sau khi gửi, trạng thái chuyển sang **Cần xác minh**. Kiểm tra bài theo mã tác vụ hoặc yêu cầu người dùng đối chiếu trên kênh khi tích hợp thiếu khả năng tra cứu. Khi kênh thiếu quyền gắn sản phẩm, chọn bộ đăng tay hoặc gắn thủ công trên bài đã xuất bản nếu kênh hỗ trợ.

**Đầu vào**

Bài đã duyệt, tài khoản đích, chế độ đăng và mặt hàng cần gắn.

**Đầu ra và dữ liệu giữ lại**

Mã bài, URL, tài khoản đích, trạng thái xuất bản và trạng thái gắn sản phẩm.

**Tình huống cần thử**

Kênh đã nhận bài nhưng kết nối mất trước khi tool nhận xác nhận. Tool đưa tác vụ sang xác minh, đối chiếu được bài nếu kênh hỗ trợ và tránh gửi lại khi kết quả còn chưa rõ.

**Hoàn thành khi** bài thử hiển thị đúng video và đúng thẻ sản phẩm trên kênh hỗ trợ. Nếu kênh chỉ hỗ trợ đăng video, người vận hành có thể gắn sản phẩm khi đăng tay.

## 7. Trả lời bình luận bằng link sản phẩm

- [ ] Nhập hoặc đồng bộ bình luận trên bài của kênh mình qua phương thức được hỗ trợ. Nhận diện câu hỏi xin link và tra sản phẩm theo mã bài.
- [ ] Tạo câu trả lời kèm link phù hợp. Chuyển câu hỏi mơ hồ, bài có nhiều sản phẩm hoặc sản phẩm hết hàng sang duyệt.
- [ ] Cho phép sao chép, sửa và duyệt câu trả lời. Bổ sung tùy chọn tự gửi nếu kênh hỗ trợ, kèm lịch sử gửi, giới hạn tần suất và công tắc tắt.

### Luồng thao tác

1. Màn hình **Bình luận** lấy bình luận mới dưới các bài đã lưu của kênh mình qua kết nối được hỗ trợ. Khi thiếu tích hợp, cho phép dán bình luận kèm bài tương ứng để soạn câu trả lời.
2. Nhận diện câu hỏi xin link, chẳng hạn “xin link” hoặc “mua ở đâu?”. Tra danh sách sản phẩm gắn trên bài. Với bài có nhiều món và câu hỏi chưa chỉ rõ món, hiển thị các lựa chọn cho người duyệt.
3. Tạo câu trả lời ngắn có link affiliate của đúng mặt hàng. Nếu link chưa xác thực, sản phẩm hết hàng hoặc kênh hạn chế link trong bình luận, chuyển sang xử lý tay.
4. Người dùng chọn sao chép, duyệt gửi hoặc bật tự gửi cho các trường hợp đã cấu hình. Khi tool có thể gửi qua tích hợp được hỗ trợ, lưu mã bình luận gốc, mã phản hồi và trạng thái. Nếu kết quả gửi chưa rõ, đối chiếu trước khi thử lại.

**Đầu vào**

Bình luận, bài đăng, sản phẩm gắn trên bài, link affiliate và chế độ xử lý của kênh.

**Đầu ra và dữ liệu giữ lại**

Câu trả lời đề xuất, lý do chuyển duyệt, lịch sử gửi và mã phản hồi. Khi sao chép câu trả lời, người dùng xác nhận thủ công sau khi gửi.

**Tình huống cần thử**

Nhận cùng bình luận hai lần, gặp câu hỏi xin link dưới bài có hai món và gặp sản phẩm hết hàng. Hai tình huống sau vào hàng chờ duyệt, bình luận trùng chỉ có một tác vụ.

**Hoàn thành khi** bình luận mẫu nhận đúng link và thao tác thử lại không gửi hai lần cho cùng một bình luận.

## 8. Theo dõi hiệu quả và vận hành tool

- [ ] Nhập báo cáo Shopee và số liệu kênh. Nối lượt nhấp, đơn hàng và hoa hồng với nội dung qua SubID hoặc mã bài theo dữ liệu có sẵn.
- [ ] Hiển thị trạng thái xử lý, lỗi và chi phí của từng lô. Cho phép lọc mục lỗi và mở lại đúng công việc cần xử lý.
- [ ] Lưu cấu hình nguồn dữ liệu, mẫu nội dung và kênh đăng. Giữ thông tin kết nối tài khoản ngoài file xuất.
- [ ] Kiểm thử toàn luồng với dữ liệu mẫu và một bài thật. Kiểm tra tình huống nguồn ngoài lỗi, lô lỗi một phần, chạy lại, đăng trùng và trả nhầm link.

### Luồng thao tác

1. Màn hình **Báo cáo** cho nhập tệp báo cáo Shopee và số liệu kênh. Xác định mỗi nguồn báo cáo theo SubID, mã bài hay mức tổng hợp. Ghép theo khóa đã xác minh, lưu riêng các dòng chưa khớp để người dùng kiểm tra.
2. Giữ nguyên mức chi tiết của nguồn. Đơn, lượt nhấp và hoa hồng hiển thị theo sản phẩm, nội dung hoặc kênh khi có khóa đối chiếu. Khi nguồn chỉ cung cấp số tổng, hiển thị ở mức tổng đó. Nhập lại cùng kỳ báo cáo cập nhật dữ liệu hoặc gộp theo mã bản ghi mà nguồn cung cấp để tránh đếm đôi.
3. Màn hình **Vận hành** tập hợp lỗi theo lô và theo công đoạn. Mỗi lỗi có lý do, đối tượng bị ảnh hưởng và thao tác mở lại đúng bước. Lưu cấu hình kết nối ngoài các tệp xuất cho người vận hành.
4. Theo dõi số video được duyệt, chi phí trên mỗi video được duyệt và khối lượng thao tác tay còn lại. Dùng số liệu để quyết định nên điều chỉnh mẫu, công cụ dựng hay bước duyệt. Khi so sánh đăng tay với tự đăng, đối chiếu các bài có sản phẩm và định dạng tương đương.

**Đầu vào**

Báo cáo Shopee, số liệu kênh, nhật ký lô, chi phí dịch vụ và dữ liệu bài đã đăng.

**Đầu ra và dữ liệu giữ lại**

Bảng hiệu quả affiliate, danh sách dòng chưa khớp, số liệu vận hành theo lô và lỗi có thể truy lại theo sản phẩm, nội dung hoặc bài đăng.

**Tình huống cần thử**

Nhập cùng tệp hai lần, sau đó nhập một bản cập nhật và một dòng thiếu SubID. Số liệu trùng chỉ tính một lần, bản cập nhật được ghi đúng mức và dòng thiếu SubID hiển thị riêng.

**Hoàn thành khi** tra được từ một sản phẩm đến nội dung, link, bài đã đăng và kết quả affiliate. Các tác vụ lỗi có thể khôi phục riêng.

## Phụ thuộc giữa các phần

- **Sản xuất nội dung:** Kho sản phẩm → kịch bản và ảnh → render → duyệt và xuất.
- **Theo dõi affiliate:** Kho sản phẩm → link và SubID → ghép link vào nội dung → ghi nhận bài → đối chiếu báo cáo.
- **Đăng và bình luận:** Bài đã duyệt → đăng tay hoặc tự đăng → lưu mã bài và sản phẩm đã gắn → tra link để trả lời bình luận.

Người vận hành giữ quyền chọn sản phẩm, duyệt video, chọn cách đăng và xử lý bình luận khó. Công cụ đảm nhiệm các thao tác lặp lại ở mỗi bước.

## Ví dụ nghiệm thu toàn luồng

1. Nhập tệp có hai sản phẩm và một dòng trùng. Lọc ra một sản phẩm để làm hai biến thể video.
2. Tạo hai SubID và xuất CSV. Tạo ảnh, lời đọc và caption cho hai biến thể. Nếu một tác vụ dựng lỗi, sửa và chạy lại riêng tác vụ đó.
3. Duyệt một video, xuất bộ đăng tay, đăng trên kênh đã chọn và lưu URL bài. Nếu quyền tự đăng và gắn thẻ đã được xác minh, thử biến thể còn lại bằng luồng tự đăng.
4. Đưa bình luận mẫu “xin link” vào bài thử. Kiểm tra câu trả lời dùng link đúng sản phẩm và không tạo tác vụ gửi trùng khi nhập lại bình luận.
5. Nhập báo cáo mẫu có dòng khớp SubID và dòng thiếu SubID. Kiểm tra dòng khớp xuất hiện dưới đúng nội dung, dòng còn lại vẫn có thể tra cứu riêng.

| Khi kiểm tra thêm | Kết quả cần thấy |
| --- | --- |
| Một biến thể có tư liệu hoàn chỉnh nhưng chưa có link. | Video vẫn dựng được. Bài hiển thị thiếu link và chưa thể duyệt, xuất hoặc gửi đăng. Khi bổ sung đúng link, dùng lại video đã dựng. |
| Người dùng xuất bộ đăng tay hai lần. | Hai lần tải cùng bản đã duyệt. Hồ sơ bài chỉ được tạo khi người dùng ghi nhận URL hoặc mã bài. |
| Người dùng sửa caption sau khi đã duyệt. | Bản mới trở về chờ duyệt. Lịch sử giữ bản cũ và liên kết của bài đã đăng, nếu có. |
| Kênh xác nhận bài đã lên nhưng thao tác gắn sản phẩm thất bại. | Hồ sơ giữ mã bài và trạng thái cần gắn sản phẩm. Xử lý tiếp trên bài đó. |
| Tool mất kết nối sau khi gửi một yêu cầu đăng hoặc trả lời. | Yêu cầu được đánh dấu cần xác minh và chặn gửi lặp cho đến khi có kết quả đối chiếu. |
| Bình luận dưới bài có hai sản phẩm nhưng chỉ ghi “xin link”. | Tool đưa bình luận vào hàng chờ và hiển thị hai sản phẩm để người dùng chọn. |

## Thông tin cần xác minh trước khi tích hợp

| Phần | Cần xác minh | Luồng có thể dùng khi thiếu tích hợp |
| --- | --- | --- |
| Nguồn sản phẩm | Nguồn Shopee được phép dùng và các trường thực có | Nhập CSV |
| Shopee Affiliate | Tạo link và truyền SubID theo cách nào, báo cáo chi tiết tới đâu | Nhập link tạo từ công cụ Shopee và nhập báo cáo |
| Muse | Tên công cụ cụ thể, khả năng chạy theo lô, giới hạn và giá | Thử dựng theo mẫu bằng FFmpeg |
| Kênh đăng | Kênh mục tiêu và quyền đăng, gắn thẻ sản phẩm, đọc hoặc trả lời bình luận | Xuất để đăng tay và soạn câu trả lời để sao chép |
