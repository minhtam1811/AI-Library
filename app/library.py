"""Nghiệp vụ mượn trả sách. Toàn bộ quy tắc nằm ở đây, bằng code thường.

AI chỉ HIỂU câu nói của sinh viên (muốn làm gì, sách nào). Quyết định có được mượn,
trả, gia hạn hay không luôn do các hàm dưới đây kiểm tra, không phụ thuộc vào AI.

Quy tắc nghiệp vụ (mã BR khớp với docs/01_SRS.md):
  BR1  Mỗi sinh viên mượn tối đa 5 cuốn cùng lúc.
  BR2  Thời hạn mượn 14 ngày.
  BR3  Đang có sách quá hạn thì không được mượn thêm và không được gia hạn.
  BR4  Chỉ mượn được khi còn bản trống (số bản - số bản đang cho mượn > 0).
  BR5  Không mượn trùng một đầu sách đang mượn.
  BR6  Mỗi lượt mượn gia hạn tối đa 1 lần, thêm 7 ngày tính từ hạn trả hiện tại.
  BR7  Trả muộn phạt 5.000 đ/ngày.
  BR8  Sinh viên chỉ thao tác trên tài khoản của chính mình (mã SV lấy từ phiên đăng nhập).
"""
import os
import sqlite3
from datetime import date, timedelta
from typing import Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "library.db")

MAX_LOANS = 5
LOAN_DAYS = 14
RENEW_DAYS = 7
MAX_RENEWS = 1
FINE_PER_DAY = 5_000

RULES_TEXT = (
    f"Quy định mượn trả (bản demo):\n"
    f"- Mượn tối đa {MAX_LOANS} cuốn cùng lúc, mỗi cuốn {LOAN_DAYS} ngày.\n"
    f"- Gia hạn tối đa {MAX_RENEWS} lần, mỗi lần thêm {RENEW_DAYS} ngày; sách đã quá hạn thì không gia hạn được.\n"
    f"- Đang có sách quá hạn thì phải trả trước khi mượn thêm.\n"
    f"- Trả muộn phạt {f'{FINE_PER_DAY:,}'.replace(',', '.')} đ/ngày."
)


class LibraryError(Exception):
    """Vi phạm quy tắc nghiệp vụ. `code` là mã BR để kiểm thử và báo cáo."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def today() -> date:
    return date.fromisoformat(os.getenv("LIB_TODAY", "2026-12-08"))


def connect(path: str = DB_PATH) -> sqlite3.Connection:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Chưa có {path}. Chạy: python data/seed.py")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def money(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " đ"


# ---------- đọc dữ liệu ----------
def get_student(conn, student_id: str) -> Optional[dict]:
    row = conn.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
    return dict(row) if row else None


def all_books(conn) -> list[dict]:
    rows = conn.execute(
        """SELECT b.*, b.copies - COUNT(l.loan_id) AS available
           FROM books b LEFT JOIN loans l ON l.book_id = b.book_id AND l.return_date IS NULL
           GROUP BY b.book_id ORDER BY b.book_id"""
    ).fetchall()
    return [dict(r) for r in rows]


def get_book(conn, book_id: str) -> Optional[dict]:
    return next((b for b in all_books(conn) if b["book_id"] == book_id), None)


def active_loans(conn, student_id: str, on: Optional[date] = None) -> list[dict]:
    on = on or today()
    rows = conn.execute(
        """SELECT l.*, b.title FROM loans l JOIN books b ON b.book_id = l.book_id
           WHERE l.student_id = ? AND l.return_date IS NULL ORDER BY l.due_date""",
        (student_id,),
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["overdue_days"] = max(0, (on - date.fromisoformat(d["due_date"])).days)
        out.append(d)
    return out


# ---------- kiểm tra quy tắc (không ghi gì) ----------
def check_borrow(conn, student_id: str, book_id: str, on: Optional[date] = None) -> dict:
    book = get_book(conn, book_id)
    if book is None:
        raise LibraryError("NOT_FOUND", "Không có sách này trong thư viện.")
    loans = active_loans(conn, student_id, on)
    if any(l["book_id"] == book_id for l in loans):
        raise LibraryError("BR5", f"Bạn đang mượn cuốn \"{book['title']}\" rồi.")
    overdue = [l for l in loans if l["overdue_days"] > 0]
    if overdue:
        names = ", ".join(f"\"{l['title']}\" (quá {l['overdue_days']} ngày)" for l in overdue)
        raise LibraryError("BR3", f"Bạn đang có sách quá hạn: {names}. Vui lòng trả trước khi mượn thêm.")
    if len(loans) >= MAX_LOANS:
        raise LibraryError("BR1", f"Bạn đã mượn đủ {MAX_LOANS} cuốn. Trả bớt rồi mượn tiếp nhé.")
    if book["available"] <= 0:
        raise LibraryError("BR4", f"Cuốn \"{book['title']}\" hiện đã được mượn hết.")
    return book


def _find_loan(conn, student_id: str, loan_id: int, on: Optional[date] = None) -> dict:
    loan = next((l for l in active_loans(conn, student_id, on) if l["loan_id"] == loan_id), None)
    if loan is None:  # BR8: lượt mượn của người khác cũng rơi vào đây
        raise LibraryError("NOT_FOUND", "Không tìm thấy lượt mượn này trong tài khoản của bạn.")
    return loan


def check_renew(conn, student_id: str, loan_id: int, on: Optional[date] = None) -> dict:
    loan = _find_loan(conn, student_id, loan_id, on)
    if loan["overdue_days"] > 0:
        raise LibraryError("BR3", f"Cuốn \"{loan['title']}\" đã quá hạn {loan['overdue_days']} ngày nên không gia hạn được.")
    if loan["renew_count"] >= MAX_RENEWS:
        raise LibraryError("BR6", f"Cuốn \"{loan['title']}\" đã gia hạn {MAX_RENEWS} lần, không gia hạn thêm được.")
    return loan


def fine_for(loan: dict) -> int:
    return loan["overdue_days"] * FINE_PER_DAY


# ---------- ghi dữ liệu (mỗi hàm là một transaction) ----------
def borrow(conn, student_id: str, book_id: str, on: Optional[date] = None) -> dict:
    on = on or today()
    with conn:
        book = check_borrow(conn, student_id, book_id, on)
        due = on + timedelta(days=LOAN_DAYS)
        conn.execute(
            "INSERT INTO loans (student_id, book_id, borrow_date, due_date) VALUES (?,?,?,?)",
            (student_id, book_id, on.isoformat(), due.isoformat()),
        )
    return {"title": book["title"], "due_date": due.isoformat()}


def renew(conn, student_id: str, loan_id: int, on: Optional[date] = None) -> dict:
    with conn:
        loan = check_renew(conn, student_id, loan_id, on)
        new_due = date.fromisoformat(loan["due_date"]) + timedelta(days=RENEW_DAYS)
        conn.execute(
            "UPDATE loans SET due_date = ?, renew_count = renew_count + 1 WHERE loan_id = ? AND student_id = ?",
            (new_due.isoformat(), loan_id, student_id),
        )
    return {"title": loan["title"], "due_date": new_due.isoformat()}


def return_book(conn, student_id: str, loan_id: int, on: Optional[date] = None) -> dict:
    on = on or today()
    with conn:
        loan = _find_loan(conn, student_id, loan_id, on)
        fine = fine_for(loan)
        conn.execute(
            "UPDATE loans SET return_date = ?, fine = ? WHERE loan_id = ? AND student_id = ?",
            (on.isoformat(), fine, loan_id, student_id),
        )
    return {"title": loan["title"], "fine": fine, "overdue_days": loan["overdue_days"]}


def loan_history(conn, student_id: str) -> list[dict]:
    """Các lượt đã trả (chỉ đọc, dùng cho giao diện)."""
    rows = conn.execute(
        """SELECT l.*, b.title FROM loans l JOIN books b ON b.book_id = l.book_id
           WHERE l.student_id = ? AND l.return_date IS NOT NULL ORDER BY l.return_date DESC""",
        (student_id,),
    ).fetchall()
    return [dict(r) for r in rows]
