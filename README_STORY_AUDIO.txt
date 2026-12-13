TRẠM KỂ STORY & AUDIO — PHIÊN BẢN 1.0
====================================

MỤC ĐÍCH
--------
Ứng dụng Windows để phát triển truyện tiếng Việt theo từng chương, tự lưu bản thảo,
khôi phục dự án dở dang và tạo giọng đọc MP3. Bản này tập trung vào TRUYỆN + AUDIO,
không tự tạo video và không tự đăng lên mạng.

MỞ ỨNG DỤNG
-----------
1. Giải nén toàn bộ ZIP vào một thư mục bình thường trên Windows 10/11 64-bit.
2. Mở TramKeStoryAudio.exe.
3. Chọn “Tạo truyện mới”, nhập chủ đề, thể loại, số chương và độ dài mong muốn.
4. Mở “Cài đặt AI / Giọng đọc” để chọn nhà cung cấp AI và giọng tiếng Việt.
5. Tạo dàn ý, chỉnh lại nếu cần, rồi viết các chương còn trống.
6. Sang tab “Lồng tiếng MP3” để tạo MP3 cho từng chương hoặc toàn bộ truyện.

AI VIẾT TRUYỆN
--------------
- Pollinations: cần API key hợp lệ. Dịch vụ trực tuyến có thể giới hạn hoặc tính phí;
  hãy xem giá/hạn mức trên trang nhà cung cấp trước khi dùng. Khóa được lưu cục bộ trong
  %APPDATA%\TramKeStoryAudio\settings.json.
- Ollama: chạy mô hình AI cục bộ tại máy. Cần tự cài Ollama và tải một model tương thích;
  mặc định ứng dụng dùng qwen2.5:7b tại http://127.0.0.1:11434.
- Ứng dụng không kèm model AI ngôn ngữ lớn và không có API key bí mật cài sẵn.
- Không gửi thông tin cá nhân hoặc bí mật vào nội dung yêu cầu AI.

GIỌNG ĐỌC
---------
- Edge TTS tạo giọng tổng hợp tiếng Việt (Hoài My hoặc Nam Minh).
- Cần Internet. Khả năng truy cập phụ thuộc dịch vụ của nhà cung cấp.
- MP3 từng chương được lưu riêng; ứng dụng ghép lại thành audio/full_story.mp3.
- Nếu tác vụ bị gián đoạn, các chương MP3 đã tạo được giữ lại để tiếp tục.

LƯU BẢN THẢO & KHÔI PHỤC
------------------------
- Bản thảo lưu tại: %APPDATA%\TramKeStoryAudio\Projects\
- Nội dung được tự lưu khi ngừng chỉnh sửa và ngay sau mỗi chương AI hoàn thành.
- Không tự xóa dự án khi xuất MP3 thành công.
- Mở lại ứng dụng, chọn bản thảo trong danh sách bên trái để tiếp tục.
- File story.txt và outline.txt được cập nhật cùng project.json; có project.backup.json để dự phòng.
- Không xóa thư mục AppData nếu còn cần các bản thảo cũ.

ĐẦU RA
------
Projects/<tên_truyện>/
  project.json
  project.backup.json        (khi có bản lưu trước đó)
  outline.txt
  story.txt
  audio/chapters/chapter_01.mp3 ...
  audio/full_story.mp3

LƯU Ý AN TOÀN & BẢN QUYỀN
------------------------
- Hãy đọc và chỉnh sửa truyện trước khi sử dụng hoặc chia sẻ.
- Công cụ hướng AI tạo nội dung nguyên bản, phù hợp nhiều lứa tuổi; không tạo nội dung
  tình dục, tự hại hoặc bạo lực đồ họa, và không hướng dẫn hành vi nguy hiểm.
- Không yêu cầu sao chép nhân vật/tác phẩm có bản quyền hoặc bắt chước phong cách riêng
  của một tác giả cụ thể.
- Chỉ sử dụng nội dung và giọng đọc mà bạn có quyền sử dụng.
- Không chia sẻ settings.json vì file này có thể chứa API key cá nhân.

KIỂM THỬ
--------
Chạy trên môi trường phát triển: python -m pytest tests-story-audio -q
