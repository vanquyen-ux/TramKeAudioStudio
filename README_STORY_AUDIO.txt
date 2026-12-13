TRẠM KỂ STORY & AUDIO — PHIÊN BẢN 1.2.0
========================================

CÁCH DÙNG
---------
1. Giải nén toàn bộ ZIP vào một thư mục trên Windows 10/11 64-bit.
2. Mở TramKeStoryAudio.exe. Không tách EXE khỏi thư mục _internal.
3. Lần đầu mở, ứng dụng tự cài Ollama, tải mô hình Qwen3 phù hợp với RAM và tải
   giọng đọc tiếng Việt Piper. Bạn không cần tự mở PowerShell, nhập API key hay
   cài từng thành phần. Giữ kết nối Internet trong lần chuẩn bị đầu tiên.
4. Khi trạng thái báo “Đã sẵn sàng”, nhập chủ đề, chọn 30 / 35 / 40 / 45 phút,
   rồi bấm “TẠO TRUYỆN VÀ XUẤT MP3”.

CHẠY CỤC BỘ / MIỄN PHÍ THEO LƯỢT
-------------------------------
- AI viết truyện: Ollama chạy mô hình Qwen3 trực tiếp trên máy tính.
- Mô hình tự chọn theo RAM: Qwen3 1.7B cho máy ít RAM; Qwen3 4B khi máy có
  từ 12 GB RAM trở lên. Có thể đổi model trong Cài đặt nếu biết model mình muốn dùng.
- Giọng đọc: Piper với mô hình tiếng Việt vais1000 (medium), chạy ngoại tuyến.
- Không cần API key, không tính phí theo số lượt gọi API và không gửi nội dung
  truyện lên Pollinations/Edge TTS khi đang dùng cấu hình mặc định.
- Ollama và Piper là phần mềm/mô hình chạy trên máy. Máy vẫn cần điện, dung lượng
  lưu trữ và tài nguyên CPU/GPU; hiệu năng phụ thuộc cấu hình máy tính.

TẢI LẦN ĐẦU VÀ YÊU CẦU
----------------------
- Lần đầu cần Internet để tải bộ cài Ollama, mô hình Qwen3 và giọng Piper.
- Nên có ít nhất khoảng 6 GB dung lượng trống; mô hình AI chiếm khoảng 1.4 GB
  (Qwen3 1.7B) hoặc 2.5 GB (Qwen3 4B), giọng Piper khoảng 60 MB; Ollama cần
  thêm dung lượng cài đặt.
- Cần Windows 10 22H2 trở lên hoặc Windows 11 64-bit. Ollama cài trong tài khoản
  người dùng, không yêu cầu quyền Administrator trong cấu hình mặc định.
- Bộ cài Ollama được xác minh chữ ký số trước khi chạy. File model Piper được
  kiểm tra mã MD5 đã công bố trước khi sử dụng.
- Sau khi báo sẵn sàng, có thể tắt Internet và vẫn viết truyện / xuất MP3.

ĐỘ DÀI CÂU CHUYỆN
------------------
- Ứng dụng ước lượng lượng văn bản theo thời lượng mục tiêu.
- Ứng dụng tạo audio chương đầu để đo tốc độ đọc thực tế của Piper, rồi cân chỉnh
  lượng nội dung các chương còn lại.
- Thời lượng cuối có thể chênh lệch do tốc độ phát âm, dấu câu, khoảng nghỉ và độ
  dài văn bản AI thực tế. 30–45 phút là thời lượng mục tiêu, không phải cam kết
  chính xác tuyệt đối đến từng giây.

FILE MP3 VÀ BẢN THẢO
--------------------
- File MP3 cuối được sao chép vào: %USERPROFILE%\Music\TramKeAudio\
- Dự án và tiến độ tự lưu tại: %APPDATA%\TramKeStoryAudio\Projects\
- Mỗi chương được lưu riêng; nếu dừng giữa chừng, mở “Truyện đã lưu” để tiếp tục.
- Không xóa thư mục AppData nếu còn cần bản thảo cũ.

KHẮC PHỤC SỰ CỐ
----------------
- Nếu lần đầu cài đặt bị gián đoạn, bảo đảm máy có Internet và dung lượng trống,
  sau đó bấm nút chính “THỬ KẾT NỐI / CÀI AI LẠI”. Các file đã tải hợp lệ sẽ được giữ.
- Nếu Ollama chưa khởi động sau khi cài, khởi động lại Windows và mở Trạm Kể.
- Không xóa thư mục %USERPROFILE%\.ollama vì nơi này chứa các model đã tải.
- Bản thảo được giữ nguyên ngay cả khi AI hoặc TTS gặp lỗi.

LƯU Ý VỀ GIẤY PHÉP VÀ NỘI DUNG
------------------------------
- Ollama/Qwen3 và Piper có giấy phép riêng; hãy xem điều khoản của từng thành phần
  nếu dùng nội dung tạo ra cho mục đích thương mại.
- Chỉ sử dụng nội dung nguyên bản và giọng đọc theo đúng điều khoản/giấy phép.
- Công cụ hướng tới nội dung phù hợp nhiều lứa tuổi; không tạo nội dung tình dục,
  tự hại, bạo lực đồ họa hay hướng dẫn hành vi nguy hiểm.

KIỂM THỬ
--------
Chạy: python -m pytest tests -q
