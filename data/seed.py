"""Tạo database mẫu (SQLite) cho trợ lý mượn trả sách.

Dữ liệu là GIẢ LẬP để demo, không phải dữ liệu thật của thư viện NEU.
Ngày "hôm nay" cố định là 2026-12-08 để kết quả kiểm thử luôn giống nhau.

Chạy: python data/seed.py
"""
import os
import sqlite3
import sys
from datetime import date
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.auth import hash_password  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "library.db")

# (id, tên sách, đơn vị biên soạn, danh mục, số bản, từ khoá tìm kiếm thêm)
BOOKS = [
    ("B001", "Kinh tế vi mô 1", "Khoa Kinh tế học", "Kinh tế", 3, "microeconomics"),
    ("B002", "Kinh tế vi mô 2", "Khoa Kinh tế học", "Kinh tế", 2, "microeconomics"),
    ("B003", "Kinh tế vĩ mô 1", "Khoa Kinh tế học", "Kinh tế", 3, "macroeconomics"),
    ("B004", "Nguyên lý kế toán", "Viện Kế toán - Kiểm toán", "Kế toán", 2, "accounting"),
    ("B005", "Kế toán tài chính", "Viện Kế toán - Kiểm toán", "Kế toán", 1, "financial accounting"),
    ("B006", "Marketing căn bản", "Khoa Marketing", "Marketing", 2, "marketing"),
    ("B007", "Quản trị học", "Khoa Quản trị kinh doanh", "Quản trị", 2, "management"),
    ("B008", "Lý thuyết xác suất và thống kê toán", "Khoa Toán kinh tế", "Toán", 3, "xstk probability statistics"),
    ("B009", "Toán cao cấp cho các nhà kinh tế", "Khoa Toán kinh tế", "Toán", 2, "toan cao cap math"),
    ("B010", "Kinh tế lượng", "Khoa Toán kinh tế", "Toán", 2, "econometrics"),
    ("B011", "Cơ sở dữ liệu", "Viện CNTT và Kinh tế số", "CNTT", 2, "csdl database sql"),
    ("B012", "Phân tích và thiết kế hệ thống thông tin", "Viện CNTT và Kinh tế số", "CNTT", 1, "pttk httt system analysis"),
    ("B013", "Lập trình Python cơ bản", "Viện CNTT và Kinh tế số", "CNTT", 2, "python programming"),
    ("B014", "Nhập môn trí tuệ nhân tạo", "Viện CNTT và Kinh tế số", "CNTT", 1, "ai artificial intelligence"),
    ("B015", "Học máy ứng dụng", "Viện CNTT và Kinh tế số", "CNTT", 1, "machine learning ml"),
    ("B016", "Tài chính doanh nghiệp", "Viện Ngân hàng - Tài chính", "Tài chính", 2, "corporate finance"),
    ("B017", "Tiền tệ ngân hàng", "Viện Ngân hàng - Tài chính", "Tài chính", 2, "money banking"),
    ("B018", "Luật kinh tế", "Khoa Luật", "Luật", 1, "business law"),
    ("B019", "Triết học Mác - Lênin", "Khoa Lý luận chính trị", "Chính trị", 3, "triet hoc philosophy"),
    ("B020", "Kinh tế chính trị Mác - Lênin", "Khoa Lý luận chính trị", "Chính trị", 2, "political economy"),
    ("B021", "Tiếng Anh thương mại", "Khoa Ngoại ngữ kinh tế", "Ngoại ngữ", 2, "business english"),
    ("B022", "Thương mại điện tử", "Viện Thương mại và Kinh tế quốc tế", "Thương mại", 1, "ecommerce tmdt"),
    ("B023", "Kinh tế quốc tế", "Viện Thương mại và Kinh tế quốc tế", "Thương mại", 2, "international economics"),
    ("B024", "Quản trị nhân lực", "Khoa Kinh tế và Quản lý nguồn nhân lực", "Quản trị", 1, "hrm human resource"),
    ("B025", "Thống kê kinh doanh", "Khoa Thống kê", "Toán", 2, "business statistics"),
    ("B026", "Pháp luật đại cương", "Khoa Luật", "Luật", 3, "phap luat law"),
    ("B027", "Tư tưởng Hồ Chí Minh", "Khoa Lý luận chính trị", "Chính trị", 3, "tthcm"),
    ("B028", "Lịch sử Đảng Cộng sản Việt Nam", "Khoa Lý luận chính trị", "Chính trị", 2, "lsd lich su dang"),
    ("B029", "Chủ nghĩa xã hội khoa học", "Khoa Lý luận chính trị", "Chính trị", 2, "cnxhkh"),
    ("B030", "Nguyên lý thống kê", "Khoa Thống kê", "Toán", 2, "statistics"),
    ("B031", "Kinh tế phát triển", "Khoa Kế hoạch và Phát triển", "Kinh tế", 2, "development economics"),
    ("B032", "Quản trị chiến lược", "Khoa Quản trị kinh doanh", "Quản trị", 1, "strategic management"),
    ("B033", "Hành vi người tiêu dùng", "Khoa Marketing", "Marketing", 1, "consumer behavior"),
    ("B034", "Tin học đại cương", "Viện CNTT và Kinh tế số", "CNTT", 3, "tin hoc co ban"),
    ("B035", "Kinh tế đầu tư", "Khoa Đầu tư", "Kinh tế", 2, "investment"),
    ("B036", "Kiểm toán căn bản", "Viện Kế toán - Kiểm toán", "Kế toán", 2, "auditing"),
    ("B037", "Ngân hàng thương mại", "Viện Ngân hàng - Tài chính", "Tài chính", 2, "commercial banking"),
    ("B038", "Khởi nghiệp và đổi mới sáng tạo", "Viện Quản trị kinh doanh", "Quản trị", 1, "startup innovation"),
    ("B039", "Tiếng Anh cơ bản", "Khoa Ngoại ngữ kinh tế", "Ngoại ngữ", 3, "general english"),
]

STUDENTS = [
    ("11230001", "Nguyễn Văn An", "CNTT"),         # 3 sách đang mượn, bình thường
    ("11230002", "Trần Thị Bình", "Kế toán"),      # có 1 sách quá hạn 14 ngày
    ("11230003", "Lê Minh Châu", "Marketing"),     # đã mượn đủ 5 cuốn
    ("11230004", "Phạm Quốc Dũng", "Toán kinh tế"),  # 1 sách đã gia hạn 1 lần
    ("11230005", "Hoàng Thu Hà", "Tài chính"),     # chưa mượn gì
]

# Mật khẩu chung cho mọi tài khoản DEMO (dữ liệu giả lập, không phải tài khoản thật).
# Trong DB chỉ lưu bản hash PBKDF2, không lưu mật khẩu gốc.
DEMO_PASSWORD = "demo@123"

# (sinh viên, sách, ngày mượn, hạn trả, ngày trả, số lần gia hạn)
LOANS = [
    ("11230001", "B013", "2026-11-30", "2026-12-14", None, 0),
    ("11230001", "B008", "2026-11-28", "2026-12-12", None, 0),
    ("11230001", "B014", "2026-12-01", "2026-12-15", None, 0),
    ("11230002", "B005", "2026-11-10", "2026-11-24", None, 0),
    ("11230002", "B019", "2026-12-02", "2026-12-16", None, 0),
    ("11230003", "B001", "2026-11-27", "2026-12-11", None, 0),
    ("11230003", "B003", "2026-11-27", "2026-12-11", None, 0),
    ("11230003", "B004", "2026-12-01", "2026-12-15", None, 0),
    ("11230003", "B006", "2026-12-03", "2026-12-17", None, 0),
    ("11230003", "B007", "2026-12-03", "2026-12-17", None, 0),
    ("11230004", "B010", "2026-11-20", "2026-12-11", None, 1),
    ("11230004", "B011", "2026-12-01", "2026-12-15", None, 0),
    ("11230004", "B012", "2026-12-04", "2026-12-18", None, 0),
    # lịch sử đã trả
    ("11230001", "B011", "2026-10-01", "2026-10-15", "2026-10-14", 0),
    ("11230005", "B016", "2026-10-05", "2026-10-19", "2026-10-25", 0),
    ("11230002", "B006", "2026-09-20", "2026-10-04", "2026-10-03", 0),
]

SCHEMA = """
CREATE TABLE books (
    book_id   TEXT PRIMARY KEY,
    title     TEXT NOT NULL,
    author    TEXT NOT NULL,
    category  TEXT NOT NULL,
    copies    INTEGER NOT NULL CHECK (copies > 0),
    keywords  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE students (
    student_id    TEXT PRIMARY KEY,
    full_name     TEXT NOT NULL,
    faculty       TEXT NOT NULL,
    password_hash TEXT NOT NULL
);
CREATE TABLE loans (
    loan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  TEXT NOT NULL REFERENCES students(student_id),
    book_id     TEXT NOT NULL REFERENCES books(book_id),
    borrow_date TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    return_date TEXT,
    renew_count INTEGER NOT NULL DEFAULT 0,
    fine        INTEGER NOT NULL DEFAULT 0
);
"""


@lru_cache(maxsize=None)
def _demo_hash(student_id: str) -> str:
    """Mỗi sinh viên một salt riêng; tính 1 lần mỗi tiến trình để test không chậm."""
    return hash_password(DEMO_PASSWORD)


def _fine(due: str, returned) -> int:
    """Lượt đã trả muộn trong lịch sử cũng phải có tiền phạt, khớp quy tắc BR7 (5.000 đ/ngày)."""
    if not returned:
        return 0
    return max(0, (date.fromisoformat(returned) - date.fromisoformat(due)).days) * 5_000


def build(path: str = DB_PATH) -> str:
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    with conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO books VALUES (?,?,?,?,?,?)", BOOKS)
        conn.executemany(
            "INSERT INTO students VALUES (?,?,?,?)",
            [(*st, _demo_hash(st[0])) for st in STUDENTS],
        )
        conn.executemany(
            "INSERT INTO loans (student_id, book_id, borrow_date, due_date, return_date, renew_count, fine)"
            " VALUES (?,?,?,?,?,?,?)",
            [(*row, _fine(row[3], row[4])) for row in LOANS],
        )
    conn.close()
    return path


if __name__ == "__main__":
    p = build()
    print(f"Đã tạo {p}: {len(BOOKS)} đầu sách, {len(STUDENTS)} sinh viên, {len(LOANS)} lượt mượn.")
