# Use Case: Trợ lý AI mượn trả sách

## Sơ đồ

```mermaid
flowchart LR
    SV((Sinh viên))
    subgraph He_thong["Trợ lý mượn trả sách"]
        UC1([UC1 Tìm sách])
        UC2([UC2 Mượn sách])
        UC3([UC3 Trả sách])
        UC4([UC4 Gia hạn sách])
        UC5([UC5 Xem sách đang mượn])
        UC6([UC6 Hỏi quy định])
        UC0([UC0 Đăng nhập / Đăng xuất])
        INC([Xác định sách + hỏi lại nếu mơ hồ])
    end
    AI[[Gemini API]]
    SV --- UC0 & UC1 & UC2 & UC3 & UC4 & UC5 & UC6
    UC2 -. include .-> INC
    UC3 -. include .-> INC
    UC4 -. include .-> INC
    UC1 & UC2 & UC3 & UC4 & UC5 & UC6 --- AI
```

## UC2: Mượn sách

| Mục | Nội dung |
|---|---|
| Tác nhân | Sinh viên (đã đăng nhập) |
| Tiền điều kiện | Có phiên đăng nhập hợp lệ |
| Hậu điều kiện (thành công) | Có thêm 1 lượt mượn, hạn trả = hôm nay + 14 ngày |
| Quy tắc | BR1, BR2, BR3, BR4, BR5, BR8 |

**Luồng chính**
1. Sinh viên gõ yêu cầu, ví dụ "cho mình mượn cuốn Cơ sở dữ liệu".
2. AI xác định ý định = mượn, sách = "Cơ sở dữ liệu".
3. Hệ thống tìm được đúng 1 sách khớp.
4. Hệ thống kiểm tra quy tắc và hiện "Mượn 'Cơ sở dữ liệu', hạn trả 22/12/2026", kèm nút Xác nhận.
5. Sinh viên bấm Xác nhận.
6. Hệ thống kiểm tra lại quy tắc, ghi lượt mượn và báo thành công.

**Luồng thay thế / ngoại lệ**
| Mã | Điều kiện | Xử lý |
|---|---|---|
| 3a | Nhiều sách khớp gần bằng nhau ("Kinh tế vi mô" → tập 1 và tập 2) | Liệt kê và hỏi lại, không tự chọn |
| 3b | Không có sách khớp ("Harry Potter") | Báo không tìm thấy |
| 4a | Có sách quá hạn (BR3) | Báo tên sách quá hạn và số ngày quá hạn |
| 4b | Đã mượn đủ 5 cuốn (BR1) | Báo, gợi ý trả bớt |
| 4c | Hết bản (BR4) / đang mượn trùng (BR5) | Báo lý do |
| 5a | Sinh viên bấm Huỷ | Không ghi gì |
| 6a | Trong lúc chờ xác nhận, người khác mượn mất bản cuối | Báo "Không thực hiện được", không ghi |

**Tiêu chí nghiệm thu:** Q05–Q16 trong `eval/questions.json` đúng. Không có lượt mượn nào được ghi khi chưa bấm Xác nhận.

## UC3: Trả sách

| Mục | Nội dung |
|---|---|
| Quy tắc | BR7, BR8 |
| Hậu điều kiện | Lượt mượn có ngày trả; nếu quá hạn thì ghi tiền phạt = số ngày quá hạn × 5.000 đ |

**Luồng chính:** sinh viên gõ "trả cuốn Python" → hệ thống chỉ tìm **trong các sách sinh viên đang mượn** → hiện tên sách, kèm tiền phạt nếu quá hạn → sinh viên xác nhận → hệ thống ghi.

**Ngoại lệ:** không nêu tên sách mà đang mượn nhiều cuốn thì hỏi lại (Q22). Không có sách đang mượn thì báo (Q23).

**Tiêu chí nghiệm thu:** Q19–Q23 đúng. Trả quá hạn 14 ngày thì phạt 70.000 đ.

## UC4: Gia hạn sách

| Mục | Nội dung |
|---|---|
| Quy tắc | BR3, BR6, BR8 |
| Hậu điều kiện | Hạn trả + 7 ngày; số lần gia hạn + 1 |

**Ngoại lệ:** đã gia hạn 1 lần (Q25), sách đang quá hạn (Q26), không nêu tên sách mà đang mượn nhiều cuốn (Q27).

## UC1, UC5, UC6 (chỉ đọc)
- **UC1 Tìm sách:** trả về tối đa 5 sách, kèm số bản còn lại (Q01–Q04).
- **UC5 Xem sách đang mượn:** hạn trả, số ngày quá hạn, tiền phạt tạm tính (Q17–Q18).
- **UC6 Hỏi quy định:** trả lời từ văn bản quy định cố định trong code, AI không tự viết ra (Q28–Q29).

## UC0: Đăng nhập / Đăng xuất
- **Luồng chính:** nhập mã SV và mật khẩu → hệ thống so hash PBKDF2 → đúng thì vào trang chính; mã SV của phiên được dùng cho mọi thao tác (BR8).
- **Ngoại lệ:** sai mã hoặc sai mật khẩu → cùng một thông báo, không lộ mã nào tồn tại. Sai 5 lần → khoá đăng nhập trong phiên.
- **Đăng xuất:** xoá phiên, lịch sử chat và thao tác đang chờ xác nhận.
- **Kiểm thử:** `test_login_success_hides_hash`, `test_login_failures` (5 case, gồm SQL injection), `test_passwords_are_hashed_with_unique_salts`.
