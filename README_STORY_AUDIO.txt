TRẠM KỂ STORY & AUDIO — PHIÊN BẢN 1.3.0
========================================

CÁCH DÙNG
---------
1. Giải nén toàn bộ ZIP vào một thư mục trên Windows 10/11 64-bit.
2. Mở TramKeStoryAudio.exe. Không tách EXE khỏi thư mục _internal.
3. Lần đầu mở, ứng dụng tự cài Ollama, tải mô hình Qwen3 phù hợp với RAM và tải
   mô hình giọng kể VieNeu-TTS v3 Turbo. Bạn không cần tự mở PowerShell, nhập API
   key hoặc cài từng thành phần. Giữ kết nối Internet trong lần chuẩn bị đầu tiên.
4. Khi trạng thái báo “Đã sẵn sàng”, nhập chủ đề, chọn 15 / 20 / 25 phút
   (mặc định 20 phút), rồi bấm “TẠO TRUYỆN VÀ XUẤT MP3”.

AI VIẾT TRUYỆN — CHẠY TRÊN MÁY
-----------------------------
- Ollama chạy mô hình Qwen3 trực tiếp trên máy tính.
- Ứng dụng tự chọn model theo RAM: Qwen3 0.6B khi RAM dưới 8 GB; Qwen3 1.7B
  khi RAM từ 8 đến dưới 16 GB; Qwen3 4B khi RAM từ 16 GB trở lên.
- Mô hình nhỏ hơn giúp máy ít RAM hoạt động ổn định hơn, nhưng khả năng viết có
  thể đơn giản hơn so với model lớn.

GIỌNG KỂ TIẾNG VIỆT
-------------------
- Dùng VieNeu-TTS v3 Turbo với nhiều giọng tiếng Việt dựng sẵn, phong cách đọc tự
  nhiên hoặc kể chuyện; mặc định là giọng nam miền Bắc “Thiện Minh”.
- Có thể đổi giọng trong Cài đặt. Các preset kể chuyện khác gồm “Thiền Tâm Đức”,
  “Thanh Bình”, “Thái Sơn”, “Ngọc Linh”, “Thục Đoan”, “Mỹ Duyên”, “Quỳnh Anh”,
  “Đức Trí” và “Kim Thanh”.
- Đây là giọng preset của mô hình, không phải bản sao giọng của một người cụ thể.
  Ứng dụng không có chức năng nhân bản giọng người thật.
- Audio được tạo ở 48 kHz và chuyển thành một file MP3 hoàn chỉnh.

MIỄN PHÍ THEO LƯỢT / CHẾ ĐỘ NGOẠI TUYẾN
--------------------------------------
- AI và giọng đọc chạy cục bộ sau khi tải model; không cần API key và không tính
  phí theo số phút TTS hay số lượt gọi API.
- Lần đầu cần Internet để cài Ollama và tải Qwen3 cùng dữ liệu VieNeu. Nên có
  nhiều GB dung lượng trống; model giọng kể VieNeu có dung lượng lớn hơn Piper.
- Sau khi tải và khởi tạo thành công, có thể tắt Internet để viết truyện / xuất MP3.
- Không kết hợp nhiều dịch vụ trực tuyến để né hạn mức miễn phí. Phiên bản này
  dùng một bộ máy giọng kể cục bộ thống nhất.
- Máy vẫn cần điện, dung lượng lưu trữ và RAM/CPU phù hợp. Tốc độ tạo audio phụ
  thuộc cấu hình; máy tính phổ thông có thể cần thời gian để tổng hợp truyện dài.

THỜI LƯỢNG AUDIO
----------------
- Mặc định 20 phút; có thêm lựa chọn 15 và 25 phút.
- Ứng dụng ước lượng văn bản theo tốc độ đọc, tạo audio chương đầu để đo tốc độ
  phát âm thực tế rồi cân chỉnh các chương tiếp theo.
- Với mốc 20 phút, ứng dụng khởi tạo kế hoạch khoảng 3.600 đơn vị tiếng Việt và
  khoảng 7 chương. Thời lượng MP3 thực tế có thể chênh lệch do phát âm, dấu câu,
  khoảng nghỉ và độ dài nội dung AI thực tế; không cam kết chính xác từng giây.

FILE MP3 VÀ BẢN THẢO
--------------------
- File MP3 cuối được sao chép vào: %USERPROFILE%\Music\TramKeAudio\
- Dự án và tiến độ tự lưu tại: %APPDATA%\TramKeStoryAudio\Projects\
- Các model cục bộ lưu tại: %APPDATA%\TramKeStoryAudio\Models\VieNeu\
- Mỗi chương được lưu riêng; nếu dừng giữa chừng, mở “Truyện đã lưu” để tiếp tục.
- Các bản thảo cũ từ v1.1 / v1.2 vẫn được giữ. Các dự án cũ tiếp tục theo thời lượng
  đã lưu; mặc định 20 phút áp dụng cho dự án mới.
- Không xóa thư mục AppData nếu còn cần bản thảo hoặc model đã tải.

KHẮC PHỤC SỰ CỐ
----------------
- Nếu lần đầu cài đặt bị gián đoạn, kiểm tra Internet và dung lượng ổ đĩa rồi bấm
  “THỬ KẾT NỐI / CÀI AI LẠI”. Model đã tải hợp lệ được giữ lại trong cache.
- Nếu máy hết RAM, hãy đóng các ứng dụng nặng hoặc chọn model Qwen3 nhỏ hơn trong
  Cài đặt trước khi thử tạo truyện.
- Nếu Ollama chưa khởi động sau khi cài, khởi động lại Windows và mở Trạm Kể.
- Không xóa thư mục %USERPROFILE%\.ollama hoặc thư mục Models nếu muốn giữ model.
- Bản thảo được giữ nguyên ngay cả khi AI hoặc TTS gặp lỗi.

LƯU Ý VỀ GIẤY PHÉP VÀ NỘI DUNG
------------------------------
- Ollama, Qwen3, VieNeu-TTS và các thành phần phụ thuộc có giấy phép riêng; hãy đọc
  THIRD_PARTY_NOTICES.txt và điều khoản của từng model trước khi phân phối hoặc
  dùng nội dung cho mục đích thương mại.
- Chỉ sử dụng nội dung nguyên bản và giọng preset theo đúng điều khoản/giấy phép.
- Công cụ hướng tới nội dung phù hợp nhiều lứa tuổi; không tạo nội dung tình dục,
  tự hại, bạo lực đồ họa hay hướng dẫn hành vi nguy hiểm.

KIỂM THỬ
--------
Chạy: python -m pytest tests-story-audio -q
