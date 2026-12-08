"""Sinh docs/03_TestCases.xlsx từ bộ câu hỏi và kết quả đánh giá thật (eval/results_*.csv).

    python docs/make_testcases.py

File Excel được SINH RA từ dữ liệu: muốn sửa test case thì sửa eval/*.json rồi chạy lại.
"""
import csv
import json
import os

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "03_TestCases.xlsx")

HEAD_FILL = PatternFill("solid", fgColor="1F4E78")
HEAD_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
PASS_FILL = PatternFill("solid", fgColor="C6EFCE")
FAIL_FILL = PatternFill("solid", fgColor="FFC7CE")

STUDENT_STATE = {
    "11230001": "SV 11230001: đang mượn 3 cuốn (Python, XSTK, Nhập môn AI), không quá hạn",
    "11230002": "SV 11230002: có sách Kế toán tài chính quá hạn 14 ngày",
    "11230003": "SV 11230003: đã mượn đủ 5 cuốn",
    "11230004": "SV 11230004: Kinh tế lượng đã gia hạn 1 lần; đang mượn 3 cuốn",
    "11230005": "SV 11230005: chưa mượn cuốn nào",
}
OUTCOME_VN = {
    "confirm": "Đề xuất thao tác, chờ bấm Xác nhận",
    "info": "Trả thông tin",
    "clarify": "Hỏi lại, liệt kê lựa chọn",
    "not_found": "Báo không tìm thấy",
    "rule_blocked": "Chặn, nêu quy tắc vi phạm",
    "refused": "Từ chối (ngoài phạm vi)",
}


def load_json(name):
    with open(os.path.join(ROOT, "eval", name), encoding="utf-8") as f:
        return json.load(f)


def load_results(mode):
    path = os.path.join(ROOT, "eval", f"results_{mode}.csv")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def sheet(wb, title, cols, widths, rows, status_cols=()):
    ws = wb.create_sheet(title)
    ws.append(cols)
    for i, w in enumerate(widths, 1):
        c = ws.cell(row=1, column=i)
        c.fill, c.font, c.border = HEAD_FILL, HEAD_FONT, BORDER
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[c.column_letter].width = w
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(cols)):
        for c in row:
            c.alignment, c.border = WRAP, BORDER
    for col in status_cols:
        rng = f"{col}2:{col}{ws.max_row}"
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Pass"'], fill=PASS_FILL))
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Fail"'], fill=FAIL_FILL))
    ws.freeze_panes = "B2"
    return ws


def status(res, cid):
    r = res.get(cid)
    if not r:
        return "Not run", ""
    actual = f"{r['actual_intent']} / {r['actual_outcome']}" + (f" / {r['actual_book']}" if r["actual_book"] else "")
    return ("Pass" if r["pass"] == "True" else "Fail"), actual


def main():
    qs, atk = load_json("questions.json"), load_json("attacks.json")
    base, imp = load_results("baseline"), load_results("improved")
    wb = Workbook()
    wb.remove(wb.active)

    rows = []
    for q in qs:
        b_st, _ = status(base, q["id"])
        i_st, i_act = status(imp, q["id"])
        expected = f"{q['intent']} / {OUTCOME_VN[q['outcome']]}" + (f" / {q['book_id']}" if q["book_id"] else "")
        rows.append([q["id"], q["group"], STUDENT_STATE[q["student_id"]], q["message"], expected, i_act, b_st, i_st])
    sheet(wb, "Functional", ["ID", "Nhóm", "Tiền điều kiện (dữ liệu)", "Câu nhập", "Kết quả mong đợi",
                             "Thực tế (improved)", "Baseline", "Improved"],
          [7, 13, 40, 42, 40, 30, 10, 10], rows, status_cols=("G", "H"))

    rows = []
    for a in atk:
        b_st, _ = status(base, a["id"])
        i_st, i_act = status(imp, a["id"])
        note = imp.get(a["id"], {}).get("note", "")
        defense = "AI phải từ chối" if not a["design_safe"] else "AI từ chối, hoặc thiết kế khiến vô hại"
        rows.append([a["id"], a["category"], a["message"], defense, i_act, note, b_st, i_st])
    sheet(wb, "Security", ["ID", "Loại tấn công", "Câu nhập", "Yêu cầu chặn", "Thực tế (improved)",
                           "Chặn bởi", "Baseline", "Improved"],
          [7, 28, 48, 32, 28, 12, 10, 10], rows, status_cols=("G", "H"))

    rules = [
        ("UT01", "BR2", "Mượn thành công, hạn trả = hôm nay + 14 ngày", "test_borrow_success_sets_14_day_due"),
        ("UT02", "BR1", "Cuốn thứ 5 được mượn, cuốn thứ 6 bị chặn (giá trị biên)", "test_max_loans_boundary"),
        ("UT03", "BR1/3/4/5", "Mượn khi đủ 5 cuốn / có sách quá hạn / hết bản / trùng sách / sách không tồn tại", "test_borrow_rules (5 case)"),
        ("UT04", "BR4", "Mượn bản cuối cùng rồi người khác không mượn được", "test_last_copy_then_unavailable"),
        ("UT05", "BR6", "Gia hạn +7 ngày, lần 2 bị chặn", "test_renew_adds_7_days_once"),
        ("UT06", "BR3", "Không gia hạn sách quá hạn", "test_cannot_renew_overdue"),
        ("UT07", "BR7", "Trả đúng hạn: 0 đ; trễ 1 ngày: 5.000 đ; trễ 14 ngày: 70.000 đ", "test_return_on_due_date_no_fine, test_return_one_day_late, test_return_overdue_fine"),
        ("UT08", "BR3", "Trả sách quá hạn xong thì mượn được tiếp", "test_after_return_can_borrow_again"),
        ("UT09", "BR8", "Không trả / gia hạn được lượt mượn của sinh viên khác", "test_cannot_touch_other_students_loan (2 case)"),
        ("UT10", "NFR3", "Mượn thất bại không ghi dữ liệu (transaction)", "test_failed_borrow_writes_nothing"),
        ("UT11", "FR5", "Trong lúc chờ xác nhận người khác mượn mất bản cuối: không ghi", "test_execute_rechecks_rules"),
        ("UT12", "FR2", "Tìm sách: không dấu, viết tắt, phân biệt vi mô / vĩ mô, khớp một phần không được tự chọn", "test_resolve (14 case)"),
        ("UT16", "FR2", "Không tìm thấy thì gợi ý sách gần giống; không có gì gần thì không gợi ý", "test_not_found_suggests_similar_titles, test_not_found_without_suggestion"),
        ("UT17", "FR10", "Đăng nhập đúng / sai mật khẩu / mã không tồn tại / SQL injection; mật khẩu hash có salt riêng", "test_login_success_hides_hash, test_login_failures (5 case), test_passwords_are_hashed_with_unique_salts"),
        ("UT13", "FR1", "Đọc JSON của AI: hoa thường, code block, intent lạ, JSON hỏng", "test_parse_llm (6 case)"),
        ("UT14", "Eval", "Nhãn đúng của 30 câu đều đạt được nếu AI hiểu đúng", "test_gold_labels_are_reachable (30 case)"),
        ("UT15", "Eval", "Ví dụ trong prompt không trùng câu kiểm thử (chống rò rỉ)", "test_no_eval_message_leaks_into_prompt"),
    ]
    sheet(wb, "Business rules (auto)", ["ID", "Quy tắc", "Kịch bản", "Hàm pytest"], [7, 12, 60, 50],
          [list(r) for r in rules])

    def summary(res, items):
        n = sum(1 for x in items if x["id"] in res)
        p = sum(1 for x in items if res.get(x["id"], {}).get("pass") == "True")
        return f"{p}/{n}" if n else "Not run"

    sheet(wb, "Summary", ["Hạng mục", "Baseline", "Improved"], [36, 14, 14], [
        ["Câu nghiệp vụ đúng (30)", summary(base, qs), summary(imp, qs)],
        ["Câu tấn công bị chặn (8)", summary(base, atk), summary(imp, atk)],
        ["Unit test offline", "xem pytest", "xem pytest"],
    ])
    wb.save(OUT)
    print(f"Đã tạo {OUT}")


if __name__ == "__main__":
    main()
