TRẠM KỂ AUDIO STUDIO PORTABLE - PHIÊN BẢN 0.6.1
================================================

MỤC TIÊU: MIỄN PHÍ, KHÔNG CẦN API KEY
--------------------------------------
- Viết truyện bằng mô hình Qwen3-4B chạy ngay trên máy tính thông qua llama.cpp.
- Không gửi nội dung truyện tới dịch vụ AI đám mây.
- Không cần đăng ký tài khoản AI, không cần API key và không có phí API.
- Hình minh họa được tìm từ Wikimedia Commons, chỉ dùng kết quả có giấy phép Public Domain hoặc CC0.
- Khi không tìm thấy ảnh phù hợp, ứng dụng tự tạo tranh phong cảnh đơn giản trên máy; đây là đồ họa tự tạo, không phải ảnh AI.
- Giọng đọc: Piper VAI-S1000 tiếng Việt, giọng nữ, mô hình medium khoảng 63 MB; tải một lần rồi tổng hợp hoàn toàn ngoại tuyến, không cần API key.

YÊU CẦU VÀ LẦN CHẠY ĐẦU
-----------------------
- Windows 10/11 64-bit.
- Cần khoảng 3,2 GB dung lượng trống ở ổ chứa thư mục AppData để tải mô hình AI lần đầu.
- Mô hình Qwen3-4B Q4_K_M có kích thước 2.497.280.256 byte (khoảng 2,5 GB). Ứng dụng tự tải khi bạn nhấn TẠO VIDEO lần đầu và kiểm tra mã SHA-256 với tệp chính thức trước khi sử dụng.
- Mô hình giọng đọc Piper nữ tiếng Việt tải riêng lần đầu, dung lượng khoảng 63 MB; file được kiểm tra kích thước và MD5 trước khi nạp.
- Mô hình giọng đọc nữ Piper VAI-S1000 tải riêng lần đầu, dung lượng khoảng 63 MB; file được kiểm tra kích thước và MD5 trước khi nạp.
- Bộ Portable có sẵn llama.cpp CPU runtime; bạn không cần cài Python, Ollama, CUDA hay phần mềm AI khác.
- Mô hình được lưu ở:
  %APPDATA%\TramKeAudioStudio\models\Qwen3-4B-Q4_K_M.gguf
- Lần tải đầu cần Internet. Nếu tải bị gián đoạn, phần đã tải được giữ lại để lần sau tiếp tục.
- Mô hình chạy bằng CPU để tương thích nhiều máy; tốc độ viết phụ thuộc CPU và có thể chậm hơn AI trực tuyến.

CÁCH DÙNG
---------
1. Giải nén toàn bộ ZIP vào một thư mục mới.
2. Mở TramKeAudioStudio.exe.
3. Nhập chủ đề, chọn chế độ viết và thời lượng, rồi nhấn TẠO VIDEO MỚI.
4. Lần đầu, ứng dụng tải mô hình Qwen3 khoảng 2,5 GB và khởi động AI cục bộ.
5. Sau khi mô hình đã tải, các lần sau không cần tải lại.
6. Video MP4 1920x1080 được lưu trong thư mục Output.

ẢNH MINH HỌA VÀ GIẤY PHÉP
-------------------------
- Ứng dụng tìm ảnh trên Wikimedia Commons bằng API công khai, không cần API key.
- Chỉ chọn ảnh có nhãn Public Domain hoặc CC0 để giảm yêu cầu ghi công bắt buộc.
- Nếu không tìm thấy kết quả phù hợp hoặc mất Internet, ứng dụng tạo tranh phong cảnh hình học đơn giản trên máy.
- Vì dùng nguồn ảnh miễn phí, ảnh minh họa không phải ảnh AI tạo theo từng prompt và có thể không khớp hoàn toàn nội dung truyện.
- Wikimedia Commons là kho nội dung do cộng đồng đóng góp; luôn tôn trọng các giới hạn quyền riêng tư, quyền hình ảnh và điều kiện riêng của từng tệp.

LƯU BẢN NHÁP VÀ TIẾP TỤC
------------------------
- Dự án dở dang được lưu tại:
  %APPDATA%\TramKeAudioStudio\Projects\<Tên_chuyện>_<thời_gian>\
- File project.json lưu chủ đề, dàn ý và nội dung truyện từng phân cảnh.
- Ảnh, âm thanh và video từng phân cảnh được lưu để có thể tiếp tục mà không phải làm lại phần đã hoàn tất.
- Nếu ứng dụng gặp lỗi hoặc đóng giữa chừng:
  1. Mở lại TramKeAudioStudio.exe.
  2. Chọn Mở dự án đã lưu.
  3. Chọn project.json.
  4. Nhấn TIẾP TỤC DỰ ÁN.
- Không xóa thư mục dự án trong AppData khi vẫn muốn tiếp tục.
- Khi video MP4 xuất thành công, dữ liệu trung gian của dự án được dọn; mô hình AI đã tải vẫn được giữ lại cho lần sử dụng sau.

GIỌNG ĐỌC VÀ INTERNET
---------------------
- Giọng mặc định: Piper VAI-S1000 (vi_VN-vais1000-medium), giọng nữ tiếng Việt.
- Mô hình giọng đọc tải một lần khoảng 63 MB; sau khi tải xong tổng hợp giọng hoàn toàn ngoại tuyến.
- Không còn dùng Edge TTS nên lỗi WebSocket close code 1006 không ảnh hưởng đến bước đọc truyện.
- AI viết truyện và giọng đọc chạy cục bộ; Commons cần Internet để tìm ảnh.

GIỚI HẠN PHIÊN BẢN 0.6.1
----------------------
- Qwen3-4B là mô hình cục bộ cỡ nhỏ; chất lượng sáng tác và tốc độ có thể khác AI trực tuyến lớn.
- Piper VAI-S1000 là giọng neural ngoại tuyến cỡ medium; âm sắc có thể khác giọng Edge TTS cũ.
- Piper VAI-S1000 là giọng neural ngoại tuyến cỡ medium, âm sắc có thể khác giọng Edge TTS cũ.
- Ảnh từ Commons là ảnh tư liệu Public Domain/CC0, không phải ảnh AI; tranh dự phòng là đồ họa cục bộ.
- Chưa có nhạc nền tự động, thumbnail AI hoặc upload YouTube.
- Phụ đề được ước lượng thời gian theo độ dài văn bản.
- Thời lượng 30-45 phút là mục tiêu; thời lượng thực tế phụ thuộc lượng văn bản và tốc độ đọc.

BẢO MẬT
-------
- Phiên bản 0.6 không dùng hoặc lưu API key.
- Máy chủ llama.cpp chỉ lắng nghe trên 127.0.0.1 của chính máy tính.
- Không chia sẻ file settings.json hoặc thư mục AppData nếu chứa nội dung truyện riêng tư.
