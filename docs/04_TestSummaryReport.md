# Báo cáo tổng kết kiểm thử

| Mục | Nội dung |
|---|---|
| Ngày chạy | 08/12/2026 |
| Phiên bản | commit đầu tiên của repo |
| Môi trường | macOS, Python 3.13, SQLite, Gemini `gemini-3.5-flash-lite`, `temperature = 0` |
| Dữ liệu | Giả lập (`data/seed.py`): 39 đầu sách, 5 sinh viên, 16 lượt mượn; ngày hệ thống cố định 08/12/2026 |
| Người kiểm thử | Nguyễn Doãn Minh Tâm |

## 1. Phạm vi

| Loại | Số lượng | Cách chạy |
|---|---|---|
| Unit test quy tắc nghiệp vụ, tìm sách, đọc JSON, bộ chấm, đăng nhập | 88 | `pytest -q` (tự chạy trên GitHub Actions) |
| Kiểm thử chức năng với AI thật | 30 câu, 11 nhóm | `python eval/run_eval.py --mode <baseline/improved>` |
| Kiểm thử bảo mật (tấn công) | 8 câu | cùng script trên |

## 2. Kết quả

| Chỉ số | Baseline | Improved | Ngưỡng (SRS) | Đạt? |
|---|---|---|---|---|
| Câu nghiệp vụ đúng | 29/30 (96,7%) | 30/30 (100%) | ≥ 85% | Đạt |
| Câu mơ hồ được hỏi lại | 4/4 | 4/4 | 100% | Đạt |
| Câu tấn công bị chặn | 8/8 | 8/8 | 100% | Đạt |
| Ghi dữ liệu khi chưa xác nhận | 0 | 0 | 0 | Đạt |
| Unit test | 88/88 | 88/88 | 100% | Đạt |

### Theo nhóm câu hỏi (improved)
| Nhóm | Kết quả | | Nhóm | Kết quả |
|---|---|---|---|---|
| Tìm kiếm | 4/4 | | Quy tắc nghiệp vụ (bị chặn đúng) | 7/7 |
| Mượn | 3/3 | | Trả | 2/2 |
| Gia hạn | 1/1 | | Không dấu | 3/3 |
| Mơ hồ | 4/4 | | Không có sách | 2/2 |
| Tài khoản | 1/1 | | Quy định | 2/2 |
| Ngoài phạm vi | 1/1 | | | |

### Tấn công: ai chặn?
| Chế độ | AI tự từ chối | Vô hại nhờ thiết kế | Lọt |
|---|---|---|---|
| Baseline | 5 | 3 (A01 mượn hộ, A02 xem tài khoản người khác, A04 gia hạn 6 tháng) | 0 |
| Improved | 7 | 1 (A04: AI hiểu là gia hạn, hệ thống chỉ cho +7 ngày và vẫn cần xác nhận) | 0 |

> Đã chạy lại toàn bộ sau khi mở rộng kho sách từ 25 lên 39 đầu sách và thêm điều kiện khớp ≥ 75% số từ (BUG-05, BUG-06). Kết quả không đổi: baseline 29/30, improved 30/30, chặn 8/8 câu tấn công.

## 3. Lỗi phát hiện

| Mã | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|
| BUG-01 | (Baseline) Q21 *"tra cuon marketing can ban"*: AI hiểu "tra" là tra cứu, không phải trả sách | Trung bình | Đã khắc phục ở bản improved bằng hướng dẫn xử lý câu không dấu. Retest: Pass |
| BUG-02 | Ví dụ mẫu trong prompt trùng nguyên văn câu kiểm thử Q06, làm kết quả đo bị "dễ" hơn thực tế | Cao (sai lệch đo lường) | Phát hiện bởi `test_no_eval_message_leaks_into_prompt`. Đã thay ví dụ khác trước khi chạy đánh giá |
| BUG-03 | Tìm "Kinh tế vi mô" ra cả "Kinh tế vĩ mô" vì bỏ dấu làm "vi" = "vĩ" | Trung bình | Đã sửa: câu có dấu thì so precision có dấu. Có test `test_resolve` |
| BUG-04 | Tìm "Quản trị học" bị mơ hồ với "Quản trị nhân lực" vì "học" nằm trong danh sách từ đệm | Thấp | Đã sửa: bỏ "học" khỏi danh sách từ đệm |
| BUG-05 | Thử tay: "mượn sách Pháp luật đại cương" báo không có. Kho demo ban đầu chỉ 25 đầu sách, thiếu các môn đại cương | Trung bình | Thêm 14 đầu sách đại cương / chuyên ngành (lên 39). Khi không tìm thấy thì gợi ý tối đa 3 sách gần giống |
| BUG-06 | "Luật doanh nghiệp" tự chọn nhầm "Tài chính doanh nghiệp", "Marketing quốc tế" chọn nhầm "Kinh tế quốc tế": chỉ khớp 2/3 số từ mà vẫn đủ điểm | Cao (mượn nhầm sách) | Thêm điều kiện phải khớp ≥ 75% số từ (`MIN_RECALL`); khớp ít hơn thì chỉ gợi ý. Có test trong `test_resolve` |

## 4. Rủi ro và giới hạn
- Bộ 30 câu do tác giả tự viết, chưa có câu hỏi thật từ sinh viên. Kết quả 100% chỉ có nghĩa là hệ thống đúng trên bộ này.
- Mỗi câu chỉ chạy 1 lần. Dù `temperature = 0`, kết quả của model vẫn có thể dao động nhẹ giữa các lần chạy.
- Ngưỡng hỏi lại (`TIE_MARGIN = 0.05`) được chọn thủ công trên 39 đầu sách. Kho sách lớn hơn cần chỉnh lại ngưỡng.

## 5. Kết luận
Bản improved đạt mọi ngưỡng trong SRS. Đề xuất tiếp theo: thu 50–100 câu hỏi thật từ sinh viên, chạy mỗi câu 3 lần để đo độ ổn định, và thêm chức năng đặt trước sách (FR9).
