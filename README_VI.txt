TRẠM KỂ AUDIO STUDIO PORTABLE - PHIÊN BẢN 0.5
================================================

CÀI ĐẶT VÀ MỞ ỨNG DỤNG
----------------------
1. Giải nén toàn bộ ZIP vào một thư mục mới trên máy tính.
2. Mở TramKeAudioStudio.exe.
3. Nhập chủ đề câu chuyện, chọn chế độ viết và thời lượng, sau đó nhấn TẠO VIDEO MỚI.
4. Video hoàn chỉnh được xuất dưới dạng MP4 1920x1080 trong thư mục Output đã chọn.

LƯU BẢN NHÁP VÀ TIẾP TỤC KHI BỊ GIÁN ĐOẠN
-----------------------------------------
- Khi đang tạo video, dự án dở dang được tự động lưu tại:
  %APPDATA%\TramKeAudioStudio\Projects\<Tên_chuyện>_<thời_gian>\
- File project.json lưu chủ đề, dàn ý và nội dung truyện từng phân cảnh.
- Ảnh, giọng đọc và video của từng phân cảnh được lưu cùng dự án. Phần nào đã làm xong sẽ được dùng lại khi tiếp tục.
- Nếu dịch vụ AI hết lượt, mất Internet hoặc ứng dụng gặp lỗi:
  1. Đóng thông báo lỗi. Dự án dở dang vẫn được giữ trên máy.
  2. Mở lại TramKeAudioStudio.exe.
  3. Nhấn Mở dự án đã lưu.
  4. Chọn file project.json trong thư mục dự án cần tiếp tục.
  5. Nhấn TIẾP TỤC DỰ ÁN.
- Nếu máy bị tắt đột ngột, các bước đã được ghi vào project.json và tài nguyên đã lưu vẫn còn. Phần việc đang xử lý dở tại đúng thời điểm bị ngắt có thể cần tạo lại.
- Khi video MP4 hoàn thành thành công, ứng dụng tự dọn thư mục dự án tạm để chỉ giữ video cuối cùng trong thư mục Output.
- Không tự xóa thư mục dự án trong AppData khi bạn vẫn muốn tiếp tục làm video.

CẤU HÌNH AI MIỄN PHÍ MẶC ĐỊNH
-----------------------------
Ứng dụng được cấu hình sẵn các endpoint Pollinations Classic để thử nghiệm:
- Viết truyện: https://text.pollinations.ai/openai (alias dự phòng: openai).
- Nếu file settings cũ có mô hình kết thúc bằng :classic, ứng dụng sẽ tự bỏ hậu tố này. Nếu endpoint Classic từ chối model ID mới, ứng dụng thử lại một lần bằng alias openai.
- Tạo ảnh: https://image.pollinations.ai/prompt (mô hình mặc định: flux).
- API key để trống ở chế độ mặc định.
- Giọng đọc: edge-tts, giọng nữ vi-VN-HoaiMyNeural, cần Internet.

LƯU Ý VỀ GIỚI HẠN DỊCH VỤ MIỄN PHÍ
---------------------------------
- Dịch vụ miễn phí có giới hạn lượt gọi/tốc độ và không cam kết hoạt động liên tục.
- Nhà cung cấp có thể thay đổi hoặc ngừng endpoint miễn phí bất cứ lúc nào.
- Một video 30-45 phút cần nhiều lần gọi AI; có thể phải tạm dừng rồi tiếp tục khi hạn mức được khôi phục.
- Miễn phí không đảm bảo đủ ổn định để cam kết sản xuất một video mỗi ngày.
- Không nhập thông tin cá nhân, riêng tư hoặc nhạy cảm vào prompt.

GIỚI HẠN PHIÊN BẢN 0.5
----------------------
- AI tạo ảnh tĩnh theo từng phân cảnh, sau đó ứng dụng tạo hiệu ứng pan/zoom; chưa tạo clip video AI chuyển động độc lập.
- Chưa có nhạc nền tự động, thumbnail AI hoặc upload YouTube.
- Phụ đề được ước lượng thời gian theo độ dài văn bản, không phải phụ đề căn chỉnh chính xác từng từ.
- Thời lượng 30-45 phút là mục tiêu; thời lượng thực tế phụ thuộc lượng nội dung AI tạo và tốc độ giọng đọc.
- Tác vụ AI chính xử lý trực tuyến; GPU RTX 2050 không bắt buộc.

BẢO MẬT
-------
- Cài đặt và API key tùy chỉnh (nếu bạn tự thêm) được lưu trong:
  %APPDATA%\TramKeAudioStudio\settings.json
- Không chia sẻ settings.json, API key hoặc đưa chúng lên GitHub.
