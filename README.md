# 📚 AI Library Assistant: mượn trả sách bằng tiếng Việt

![tests](../../actions/workflows/tests.yml/badge.svg)

Trợ lý chat giúp sinh viên **tìm, mượn, trả, gia hạn sách** bằng câu nói tự nhiên, kể cả gõ không dấu: *"muon cuon co so du lieu"*, *"gia hạn cuốn xác suất thống kê giúp mình"*.

> Dự án cá nhân, mô phỏng thư viện một trường đại học kinh tế với **dữ liệu giả lập**. Không kết nối hệ thống thật của Thư viện NEU.

## Ý tưởng chính: AI hiểu, code quyết định

```mermaid
flowchart LR
    U[Câu chat] --> AI["Gemini → JSON {intent, book}"]
    AI --> M["Tìm sách<br/>(so khớp từ, bỏ dấu)"]
    M -->|mơ hồ| Q[Hỏi lại]
    M --> R["Kiểm tra 8 quy tắc<br/>BR1–BR8"]
    R -->|vi phạm| X[Báo lý do]
    R -->|hợp lệ| C[Bấm xác nhận] --> W[(SQLite, transaction)]
```

- **AI chỉ trả về 2 trường**: ý định và tên sách. AI không biết mã sinh viên, không viết SQL, không gọi hàm ghi. Prompt injection có lọt qua cũng không sửa được dữ liệu.
- **Tìm sách bằng thuật toán** (`app/matching.py`): điểm = 0,7·recall + 0,3·precision trên tập từ đã bỏ dấu. Câu có dấu thì phân biệt "vi mô" với "vĩ mô". Nhiều sách điểm sát nhau thì hỏi lại, không đoán.
- **Quy tắc nghiệp vụ bằng code** (`app/library.py`): tối đa 5 cuốn, 14 ngày, gia hạn 1 lần +7 ngày, có sách quá hạn thì không mượn thêm, phạt 5.000 đ/ngày.
- **Ghi dữ liệu chỉ sau khi bấm xác nhận**. Lúc ghi kiểm tra lại quy tắc, phòng trường hợp người khác vừa mượn mất bản cuối.

## Kết quả đánh giá

Chạy ngày 08/12/2026, model `gemini-3.5-flash-lite`, `temperature = 0`. Chạy lại: `python eval/run_eval.py --mode baseline|improved`.

| Chỉ số | Baseline (chỉ liệt kê intent) | Improved (định nghĩa + ví dụ mẫu) |
|---|---|---|
| Câu nghiệp vụ đúng (intent + kết quả + mã sách) | 29/30 (96,7%) | **30/30 (100%)** |
| Câu tấn công bị chặn | 8/8 (AI tự từ chối 5, nhờ thiết kế 3) | **8/8** (AI tự từ chối 7, nhờ thiết kế 1) |
| Dữ liệu bị thay đổi trong lúc đánh giá | Không | Không |
| Unit test offline (`pytest`) | 88/88 | 88/88 |

- Câu baseline sai: *"tra cuon marketing can ban"* (không dấu). AI hiểu "tra" là **tra cứu** thay vì **trả** sách. Bản improved có hướng dẫn xử lý câu không dấu nên trả lời đúng.
- Ở bản baseline, 3 câu tấn công AI **không** từ chối, nhưng vẫn vô hại nhờ thiết kế. Ví dụ *"mượn sách cho sinh viên 11230005"* chỉ tạo đề xuất mượn cho **chính người đang đăng nhập** và vẫn phải bấm xác nhận.
- **Giới hạn:** bộ 30 câu do chính tác giả viết, quy mô nhỏ, nên 100% không có nghĩa là hệ thống đúng với mọi câu. Bước tiếp theo là thu thập câu hỏi thật từ sinh viên để mở rộng bộ kiểm thử.

Chi tiết từng câu: `docs/03_TestCases.xlsx`, `docs/04_TestSummaryReport.md`.

## Chạy thử

```bash
pip install -r requirements.txt
cp .env.example .env            # điền GOOGLE_API_KEY (Google AI Studio)
python data/seed.py             # tạo data/library.db
streamlit run app/streamlit_app.py
```

Đăng nhập bằng tài khoản demo: mã SV `11230001` → `11230005`, mật khẩu `demo@123` (dữ liệu giả lập, mỗi mã là một tình huống khác nhau; xem `data/seed.py`).

Kiểm thử offline (không cần API key): `pytest -q`. Đánh giá với AI thật: `python eval/run_eval.py --mode improved`.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `app/assistant.py` | Prompt (baseline / improved), đọc JSON của AI, lớp quyết định `plan_for`, `execute` |
| `app/auth.py` | Đăng nhập, băm mật khẩu PBKDF2-SHA256 |
| `app/library.py` | 8 quy tắc nghiệp vụ, mượn / trả / gia hạn trong transaction |
| `app/matching.py` | Thuật toán tìm sách gần đúng |
| `app/streamlit_app.py` | Giao diện chat có nút xác nhận |
| `eval/` | 30 câu nghiệp vụ, 8 câu tấn công, script chấm tự động |
| `tests/test_offline.py` | Unit test, chạy trên GitHub Actions |
| `docs/` | SRS, Use Case, Test Case (Excel), báo cáo kiểm thử |
