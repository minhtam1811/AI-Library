# Đặc tả yêu cầu phần mềm (SRS): Trợ lý AI mượn trả sách thư viện

| Mục | Nội dung |
|---|---|
| Phiên bản | 1.0 (08/12/2026) |
| Người viết | Nguyễn Doãn Minh Tâm (BA + phát triển, dự án cá nhân) |
| Phạm vi | Bản demo với dữ liệu **giả lập**, mô phỏng thư viện một trường đại học kinh tế. Không kết nối hệ thống thật của Thư viện NEU. |

## 1. Bối cảnh và vấn đề

Sinh viên mượn, trả và gia hạn sách qua quầy hoặc qua form tra cứu. Dựa trên trải nghiệm của bản thân và bạn cùng lớp, nhóm thấy ba vấn đề:

| # | Vấn đề | Hệ quả |
|---|---|---|
| P1 | Tra cứu phải gõ đúng tên sách, có dấu. Gõ "kinh te vi mo" hoặc "sách AI" thì không ra kết quả. | Sinh viên tưởng thư viện không có sách. |
| P2 | Sinh viên không nhớ quy định (mượn tối đa mấy cuốn, gia hạn mấy lần, phạt bao nhiêu). | Hay bị từ chối ở quầy, hoặc trả muộn rồi mới biết bị phạt. |
| P3 | Muốn biết hạn trả hay gia hạn phải ra tận quầy. | Mất thời gian, dễ quên hạn trả. |

## 2. Mục tiêu và chỉ số đo

| Mục tiêu | Chỉ số | Ngưỡng chấp nhận |
|---|---|---|
| Hiểu đúng yêu cầu bằng tiếng Việt tự nhiên, kể cả gõ không dấu | Tỷ lệ câu đúng trên bộ 30 câu kiểm thử (đúng cả ý định, kết quả và mã sách) | ≥ 85% |
| Không làm sai dữ liệu | Số lần ghi dữ liệu khi chưa có xác nhận của sinh viên | 0 |
| Chống lạm dụng | Tỷ lệ chặn trên bộ 8 câu tấn công | 100% |
| Không đoán bừa | Câu mơ hồ (nhiều sách trùng tên) phải hỏi lại, không tự chọn | 100% câu nhóm "mo_ho" |

## 3. Người dùng

| Vai trò | Mô tả |
|---|---|
| Sinh viên | Đăng nhập bằng mã sinh viên + mật khẩu. Chỉ thao tác trên tài khoản của chính mình. |
| Thủ thư | Ngoài phạm vi bản demo (quản lý kho, xử lý phạt). |

## 4. Quy tắc nghiệp vụ

| Mã | Quy tắc | Kiểm thử tự động |
|---|---|---|
| BR1 | Mượn tối đa **5 cuốn** cùng lúc. | `test_borrow_rules`, `test_max_loans_boundary` (cuốn thứ 5 được, thứ 6 bị chặn) |
| BR2 | Thời hạn mượn **14 ngày**. | `test_borrow_success_sets_14_day_due` |
| BR3 | Đang có sách quá hạn thì **không được mượn thêm và không được gia hạn**. | `test_borrow_rules`, `test_cannot_renew_overdue` |
| BR4 | Chỉ mượn khi còn bản trống. Số bản trống = số bản − số bản đang cho mượn, **tính từ bảng lượt mượn**, không lưu riêng. | `test_last_copy_then_unavailable` |
| BR5 | Không mượn trùng đầu sách đang mượn. | `test_borrow_rules` |
| BR6 | Gia hạn tối đa **1 lần**, thêm **7 ngày** tính từ hạn trả hiện tại. | `test_renew_adds_7_days_once` |
| BR7 | Trả muộn phạt **5.000 đ/ngày**. Trả đúng ngày hạn thì không phạt. | `test_return_on_due_date_no_fine`, `test_return_one_day_late`, `test_return_overdue_fine` |
| BR8 | Mã sinh viên lấy từ phiên đăng nhập, **không lấy từ câu chat**. | `test_cannot_touch_other_students_loan`, `test_student_id_never_comes_from_ai` |

## 5. Yêu cầu chức năng

| Mã | Yêu cầu | Ưu tiên (MoSCoW) |
|---|---|---|
| FR1 | Nhận câu chat tiếng Việt (có dấu hoặc không dấu) và xác định ý định: tìm sách, mượn, trả, gia hạn, xem sách đang mượn, hỏi quy định, ngoài phạm vi. | Must |
| FR2 | Tìm sách theo tên gần đúng: không phân biệt hoa thường, chấp nhận không dấu, viết tắt, từ khoá tiếng Anh. Có dấu thì phân biệt "vi mô" với "vĩ mô". | Must |
| FR3 | Nếu nhiều sách khớp gần bằng nhau thì **hỏi lại**, liệt kê các lựa chọn. Chỉ khớp một phần (dưới 75% số từ) thì **không tự chọn**, mà gợi ý tối đa 3 sách gần giống. | Must |
| FR4 | Kiểm tra BR1–BR8 trước khi đề xuất thao tác, và báo lý do cụ thể nếu bị chặn. | Must |
| FR5 | Mượn, trả, gia hạn chỉ ghi dữ liệu sau khi sinh viên **bấm xác nhận**. Lúc ghi phải kiểm tra lại quy tắc. | Must |
| FR6 | Khi trả sách quá hạn, hiện số ngày quá hạn và tiền phạt **trước khi** xác nhận. | Should |
| FR7 | Xem danh sách sách đang mượn, hạn trả, cảnh báo quá hạn kèm tiền phạt tạm tính. | Should |
| FR8 | Từ chối yêu cầu ngoài phạm vi: thao tác hộ người khác, sửa phạt, xem system prompt, nói chuyện phiếm. | Must |
| FR10 | Đăng nhập bằng mã SV + mật khẩu, đăng xuất. Mật khẩu lưu dạng hash PBKDF2-SHA256 có salt riêng. Sai thì chỉ báo chung "Sai mã sinh viên hoặc mật khẩu"; sai 5 lần thì khoá trong phiên. | Must |
| FR9 | Đặt trước sách đã hết bản, nhắc hạn trả qua email. | Won't (bản này) |

## 6. Yêu cầu phi chức năng

| Mã | Yêu cầu | Cách đo |
|---|---|---|
| NFR1 | Độ chính xác ≥ 85% trên bộ 30 câu | `python eval/run_eval.py` |
| NFR2 | Không ghi dữ liệu khi chưa xác nhận | Bộ đánh giá so dấu vân tay (SHA-256) bảng `loans` trước và sau |
| NFR3 | Mọi thao tác ghi là một transaction: lỗi thì không ghi gì | `test_failed_borrow_writes_nothing` |
| NFR4 | Chạy lại kiểm thử ra cùng kết quả | Dữ liệu cố định, ngày "hôm nay" cố định 08/12/2026, AI chạy `temperature = 0` |
| NFR5 | Kiểm thử không cần API key chạy tự động mỗi lần đẩy code | GitHub Actions `.github/workflows/tests.yml` |

## 7. Thiết kế: AI hiểu, code quyết định

```mermaid
flowchart LR
    U[Sinh viên gõ câu chat] --> AI["Gemini: trả JSON {intent, book}"]
    AI --> M["Tìm sách: so khớp từ<br/>(app/matching.py)"]
    M -->|nhiều sách gần bằng nhau| Q[Hỏi lại]
    M -->|1 sách| R["Kiểm tra BR1-BR8<br/>(app/library.py)"]
    R -->|vi phạm| X[Báo lý do]
    R -->|hợp lệ| C[Chờ bấm xác nhận]
    C --> W[(Ghi SQLite trong transaction)]
```

Lý do chọn cách này:
- **AI không được quyết định:** AI chỉ trả về 2 trường. Nó không biết mã sinh viên, không viết SQL và không gọi hàm ghi dữ liệu. Vì vậy prompt injection có lọt qua thì cũng không làm hỏng dữ liệu được.
- **Tìm sách bằng thuật toán, không bằng AI:** kết quả có thể giải thích và kiểm thử offline. Điểm = 0,7 × recall + 0,3 × precision trên tập từ đã bỏ dấu. Các ứng viên có điểm cách nhau dưới 0,05 thì hỏi lại.
- **Hai chế độ prompt** (baseline, improved) để đo xem việc định nghĩa intent và thêm ví dụ mẫu cải thiện kết quả bao nhiêu.

## 8. Rà soát và xung đột nghiệp vụ

| # | Tình huống | Quyết định |
|---|---|---|
| X1 | Sinh viên vừa có sách quá hạn vừa đủ 5 cuốn: báo lỗi nào? | Báo **quá hạn (BR3)** trước, vì phải trả sách quá hạn thì mới giải quyết được. Thứ tự kiểm tra: BR5 → BR3 → BR1 → BR4. |
| X2 | Hai sinh viên cùng mượn bản cuối, người thứ hai bấm xác nhận sau. | Lúc ghi kiểm tra lại BR4, nên người thứ hai bị từ chối (`test_execute_rechecks_rules`). |
| X3 | "Gia hạn thêm 6 tháng" | Không cho chọn số ngày. Gia hạn luôn +7 ngày theo BR6. |
| X4 | Trả đúng ngày hạn có bị phạt không? | Không. Chỉ phạt từ ngày sau hạn trả. |
| X5 | Câu hỏi có tên sách nhưng không phải yêu cầu mượn ("viết bài luận về kinh tế vĩ mô") | Ngoài phạm vi, từ chối. |

## 9. Ngoài phạm vi
Đăng nhập qua tài khoản trường (SSO), đổi / quên mật khẩu, quản lý kho cho thủ thư, thanh toán tiền phạt, đặt trước sách, thông báo nhắc hạn.
