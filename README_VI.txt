TRẠM KỂ AUDIO STUDIO PORTABLE - 0.5
========================================

TRẠNG THÁI
----------
Đây là bộ mã nguồn MVP cho Windows. ZIP này CHƯA phải file EXE đã biên dịch.
Môi trường hiện tại là Linux nên không thể tạo và kiểm thử EXE Windows trực tiếp ở đây.

CẤU HÌNH AI MIỄN PHÍ MẶC ĐỊNH
----------------------------
Ứng dụng được đặt sẵn các địa chỉ Pollinations Classic để thử nghiệm:
- Văn bản: https://text.pollinations.ai/openai  (mô hình mặc định: openai)
- Hình ảnh: https://image.pollinations.ai/prompt  (mô hình mặc định: flux)
- API key: để trống; chế độ Classic được công bố là có lượt dùng miễn phí, không cần tài khoản/key.
- Giọng đọc: edge-tts, giọng vi-VN-HoaiMyNeural, cần Internet, không cần API key.

CỰC KỲ QUAN TRỌNG VỀ GIỚI HẠN MIỄN PHÍ
-------------------------------------
- Các endpoint miễn phí bị giới hạn tốc độ/lượt gọi; không có cam kết hoạt động liên tục.
- Nhà cung cấp có thể thay đổi, giới hạn hoặc ngừng endpoint miễn phí bất cứ lúc nào.
- Một video 30-45 phút cần nhiều lần gọi văn bản và tạo ảnh; vì thế có thể phải chờ, bị giới hạn hoặc không hoàn tất ở một thời điểm.
- Miễn phí không đồng nghĩa đủ ổn định để cam kết sản xuất một video mỗi ngày.
- Không gửi dữ liệu cá nhân, thông tin riêng tư hoặc tài liệu nhạy cảm vào prompt.

CÁCH BUILD BẢN WINDOWS PORTABLE
-------------------------------
CÁCH A - BUILD TRÊN MÁY WINDOWS (máy build cần Python 3.11/3.12 64-bit)
1. Giải nén bộ mã nguồn.
2. Chạy build_windows.bat.
3. Sau khi hoàn tất, lấy dist\TramKeAudioStudio_Portable.zip.
4. Máy người dùng cuối chỉ cần giải nén ZIP và mở TramKeAudioStudio.exe.

CÁCH B - BUILD TRÊN GITHUB ACTIONS (không cần cài Python trên máy cá nhân)
1. Tạo một repository GitHub mới (có thể để Public để dùng runner Windows tiêu chuẩn miễn phí).
2. Đưa toàn bộ nội dung thư mục TramKeAudioStudio_Portable vào thư mục gốc repository,
   bao gồm thư mục ẩn .github/workflows.
3. Mở tab Actions; bật GitHub Actions nếu được yêu cầu.
4. Chọn workflow “Build Windows Portable” → Run workflow.
5. Khi workflow chạy thành công, tải artifact “TramKeAudioStudio-Windows-Portable”.
6. Giải nén artifact, sau đó mở TramKeAudioStudio.exe.

CÁCH DÙNG
---------
1. Mở TramKeAudioStudio.exe.
2. Nhập chủ đề, chọn AI tự sáng tác hoặc phát triển ý tưởng, chọn 30/45 phút.
3. Chọn TẠO VIDEO.
4. Chờ phần mềm gọi AI, tạo ảnh, tạo giọng đọc, dựng và xuất MP4 1920x1080.
5. Video cuối cùng được lưu trong thư mục Output. Dữ liệu tạm chỉ được xóa sau khi xuất thành công hoặc kết thúc quy trình.

GIỚI HẠN 0.5
----------------
- AI tạo ảnh hiện tạo ảnh tĩnh theo từng phân cảnh rồi áp dụng chuyển động pan/zoom; chưa tạo clip video AI chuyển động độc lập.
- Chưa có nhạc nền tự động, thumbnail AI, upload YouTube hoặc quản lý nhiều phiên bản của cùng một dự án.
- Dự án dở dang được lưu cục bộ; nếu máy bị tắt đột ngột, các bước đã ghi vào project.json vẫn được giữ.
- Phụ đề được ước lượng thời gian theo độ dài văn bản; không phải phụ đề căn chỉnh chính xác từng từ.
- Một câu chuyện 30-45 phút chỉ là mục tiêu. Thời lượng thực tế phụ thuộc độ dài AI sinh ra và tốc độ giọng đọc.
- RTX 2050 không bắt buộc ở MVP này vì tác vụ AI chính xử lý trực tuyến.

BẢO MẬT
-------
- API key tùy chỉnh (nếu bạn tự thêm) được lưu trong %APPDATA%\TramKeAudioStudio\settings.json.
- Không gửi settings.json hoặc API key cho người khác; không đưa API key vào GitHub.
- Không tải lên GitHub file settings.json cá nhân.
