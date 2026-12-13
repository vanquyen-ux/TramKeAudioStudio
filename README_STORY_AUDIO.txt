TRẠM KỂ STORY & AUDIO — PHIÊN BẢN 1.1
====================================

CÁCH DÙNG — CHỈ MỘT QUY TRÌNH
-----------------------------
1. Giải nén toàn bộ ZIP vào một thư mục trên Windows 10/11 64-bit.
2. Mở TramKeStoryAudio.exe. Không tách EXE khỏi thư mục _internal.
3. Nhập duy nhất chủ đề câu chuyện.
4. Chọn thời lượng audio 30 / 35 / 40 / 45 phút (mặc định 35 phút).
5. Bấm “TẠO TRUYỆN VÀ XUẤT MP3”.

Ứng dụng tự chọn thể loại, sắc thái, nhân vật, bối cảnh, tên chương và diễn biến.
Ứng dụng tự lập dàn ý, viết đủ các chương, tự lưu sau từng chương, tạo giọng đọc
và ghép thành MỘT FILE MP3 hoàn chỉnh.

ĐỘ DÀI CÂU CHUYỆN
------------------
- Ứng dụng ước lượng lượng văn bản cần viết theo thời lượng yêu cầu.
- Ứng dụng tạo audio chương đầu để đo tốc độ đọc thực tế của giọng TTS đang chọn.
- Từ tốc độ đo được, ứng dụng tự cân chỉnh lượng nội dung các chương còn lại.
- Sau khi tạo xong, ứng dụng đọc thời lượng MP3 thực tế và hiển thị kết quả.
- Thời lượng có thể chênh lệch nhẹ do cách phát âm, dấu câu, khoảng nghỉ và việc AI
  đôi khi viết dài/ngắn hơn chỉ tiêu. 30–45 phút là thời lượng mục tiêu, không phải
  cam kết chính xác tuyệt đối đến từng giây.

CẤU HÌNH AI — CHỈ CẦN LÀM MỘT LẦN
---------------------------------
Nhấn nút “Cài đặt” hình bánh răng ở góc trên:
- Pollinations: cần API key hợp lệ. Dịch vụ trực tuyến có thể giới hạn hoặc tính phí;
  hãy xem hạn mức/giá và điều khoản của nhà cung cấp trước khi dùng.
- Ollama: dùng mô hình AI chạy trên máy. Cần tự cài Ollama và tải một model tương thích;
  mặc định ứng dụng dùng qwen2.5:7b tại http://127.0.0.1:11434.
- Ứng dụng không có API key bí mật cài sẵn và không kèm mô hình ngôn ngữ lớn.
- Sau khi cài đặt một lần, các lần sau chỉ cần nhập chủ đề, chọn thời lượng và bấm tạo.

GIỌNG ĐỌC & FILE MP3
--------------------
- Giọng mặc định: nữ tiếng Việt Hoài My. Có thể đổi sang nam Nam Minh trong Cài đặt.
- Edge TTS cần Internet.
- File MP3 cuối cùng được tự động sao chép vào:
  %USERPROFILE%\Music\TramKeAudio\
- Trong ứng dụng, bấm “Mở file MP3” để nghe hoặc “Mở thư mục” để xem file.
- Bản ghép và các chương MP3 trung gian vẫn được lưu cùng dự án để có thể khôi phục.

LƯU BẢN THẢO & TIẾP TỤC
-----------------------
- Dự án lưu tại: %APPDATA%\TramKeStoryAudio\Projects\
- Nội dung, dàn ý và trạng thái tự lưu sau mỗi chương.
- Nếu mất mạng, AI hết hạn mức hoặc ứng dụng bị đóng, mở “Truyện đã lưu” rồi chọn
  “Tiếp tục / tạo MP3”. Các chương và MP3 đã hoàn thành sẽ được dùng lại.
- Truyện đã xuất xong vẫn được giữ lại. Chọn “Mở MP3 đã có” để nghe lại.
- Không xóa thư mục AppData nếu còn cần bản thảo cũ.

LƯU Ý
-----
- Máy cần có kết nối Internet cho Pollinations (nếu chọn) và Edge TTS.
- Ollama có thể chạy cục bộ nhưng cần tài nguyên máy phù hợp và model đã tải.
- Chỉ sử dụng nội dung và giọng đọc theo đúng điều khoản, quyền sử dụng liên quan.
- Không nhập thông tin cá nhân/bí mật vào prompt. Đọc lại nội dung AI trước khi đăng tải.
- Công cụ hướng tới nội dung nguyên bản, phù hợp nhiều lứa tuổi; không tạo nội dung
  tình dục, tự hại, bạo lực đồ họa hay hướng dẫn hành vi nguy hiểm.

KIỂM THỬ
--------
Môi trường phát triển: python -m pytest tests -q
