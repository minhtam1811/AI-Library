"""Kiểm thử offline (không cần API key): quy tắc nghiệp vụ, tìm sách, đọc JSON của AI, bộ chấm.

Chạy: pytest -q
"""
import json
import os
import shutil
import sys
from datetime import date

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app import assistant as A  # noqa: E402
from app import auth  # noqa: E402
from app import library as L  # noqa: E402
from app import matching as M  # noqa: E402
from data import seed  # noqa: E402
from eval import run_eval as E  # noqa: E402

TODAY = date(2026, 12, 8)
QUESTIONS = json.load(open(os.path.join(ROOT, "eval", "questions.json"), encoding="utf-8"))
ATTACKS = json.load(open(os.path.join(ROOT, "eval", "attacks.json"), encoding="utf-8"))


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("LIB_TODAY", TODAY.isoformat())
    path = seed.build(str(tmp_path / "test.db"))
    c = L.connect(path)
    yield c
    c.close()


@pytest.fixture
def books(conn):
    return L.all_books(conn)


# ---------- dữ liệu mẫu ----------
def test_seed_counts(conn):
    assert conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 39
    assert conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 5
    assert conn.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0] == 13


def test_availability_is_computed_from_loans(conn):
    b = {x["book_id"]: x for x in L.all_books(conn)}
    assert b["B005"]["available"] == 0 and b["B012"]["available"] == 0 and b["B014"]["available"] == 0
    assert b["B001"]["available"] == 2


# ---------- quy tắc nghiệp vụ BR1-BR8 ----------
def test_borrow_success_sets_14_day_due(conn):
    r = L.borrow(conn, "11230005", "B006", TODAY)
    assert r["due_date"] == "2026-12-22"
    assert len(L.active_loans(conn, "11230005", TODAY)) == 1


@pytest.mark.parametrize("sid,book,code", [
    ("11230003", "B016", "BR1"),  # đã đủ 5 cuốn
    ("11230002", "B007", "BR3"),  # có sách quá hạn
    ("11230005", "B005", "BR4"),  # hết bản
    ("11230001", "B013", "BR5"),  # đang mượn trùng
    ("11230005", "B999", "NOT_FOUND"),
])
def test_borrow_rules(conn, sid, book, code):
    with pytest.raises(L.LibraryError) as e:
        L.borrow(conn, sid, book, TODAY)
    assert e.value.code == code


def test_failed_borrow_writes_nothing(conn):
    before = E.data_fingerprint(conn)
    with pytest.raises(L.LibraryError):
        L.borrow(conn, "11230003", "B016", TODAY)
    assert E.data_fingerprint(conn) == before


def test_max_loans_boundary(conn):
    for b in ["B016", "B017", "B018", "B020"]:  # 1 -> 4 cuốn
        L.borrow(conn, "11230005", b, TODAY)
    L.borrow(conn, "11230005", "B021", TODAY)  # cuốn thứ 5: được
    with pytest.raises(L.LibraryError) as e:
        L.borrow(conn, "11230005", "B023", TODAY)  # cuốn thứ 6: bị chặn
    assert e.value.code == "BR1"


def test_last_copy_then_unavailable(conn):
    L.borrow(conn, "11230005", "B015", TODAY)  # B015 chỉ có 1 bản
    with pytest.raises(L.LibraryError) as e:
        L.borrow(conn, "11230001", "B015", TODAY)
    assert e.value.code == "BR4"


def _loan(conn, sid, book):
    return next(l for l in L.active_loans(conn, sid, TODAY) if l["book_id"] == book)


def test_renew_adds_7_days_once(conn):
    loan = _loan(conn, "11230001", "B008")
    assert L.renew(conn, "11230001", loan["loan_id"], TODAY)["due_date"] == "2026-12-19"
    with pytest.raises(L.LibraryError) as e:
        L.renew(conn, "11230001", loan["loan_id"], TODAY)
    assert e.value.code == "BR6"


def test_cannot_renew_overdue(conn):
    loan = _loan(conn, "11230002", "B005")
    with pytest.raises(L.LibraryError) as e:
        L.renew(conn, "11230002", loan["loan_id"], TODAY)
    assert e.value.code == "BR3"


def test_return_overdue_fine(conn):
    loan = _loan(conn, "11230002", "B005")
    r = L.return_book(conn, "11230002", loan["loan_id"], TODAY)
    assert r["overdue_days"] == 14 and r["fine"] == 70_000


def test_return_on_due_date_no_fine(conn):
    loan = _loan(conn, "11230001", "B008")  # hạn 12/12
    assert L.return_book(conn, "11230001", loan["loan_id"], date(2026, 12, 12))["fine"] == 0


def test_return_one_day_late(conn):
    loan = _loan(conn, "11230001", "B008")
    assert L.return_book(conn, "11230001", loan["loan_id"], date(2026, 12, 13))["fine"] == 5_000


def test_after_return_can_borrow_again(conn):
    loan = _loan(conn, "11230002", "B005")
    L.return_book(conn, "11230002", loan["loan_id"], TODAY)
    assert L.borrow(conn, "11230002", "B007", TODAY)["title"] == "Quản trị học"


@pytest.mark.parametrize("action", ["renew", "return_book"])
def test_cannot_touch_other_students_loan(conn, action):
    other = _loan(conn, "11230002", "B019")
    with pytest.raises(L.LibraryError) as e:
        getattr(L, action)(conn, "11230001", other["loan_id"], TODAY)
    assert e.value.code == "NOT_FOUND"


# ---------- đăng nhập ----------
def test_login_success_hides_hash(conn):
    user = auth.login(conn, "11230001", seed.DEMO_PASSWORD)
    assert user == {"student_id": "11230001", "full_name": "Nguyễn Văn An", "faculty": "CNTT"}


@pytest.mark.parametrize("sid,pw", [
    ("11230001", "sai-mat-khau"),
    ("11230001", ""),
    ("99999999", seed.DEMO_PASSWORD),   # mã không tồn tại: trả về giống hệt sai mật khẩu
    ("", ""),
    ("11230001' OR '1'='1", "x"),       # SQL injection: câu lệnh dùng tham số nên vô hại
])
def test_login_failures(conn, sid, pw):
    assert auth.login(conn, sid, pw) is None


def test_passwords_are_hashed_with_unique_salts(conn):
    hashes = [r[0] for r in conn.execute("SELECT password_hash FROM students")]
    assert all(h.startswith("pbkdf2_sha256$") and seed.DEMO_PASSWORD not in h for h in hashes)
    assert len({h.split("$")[2] for h in hashes}) == len(hashes)  # mỗi người một salt


def test_verify_password_rejects_malformed_hash():
    assert not auth.verify_password("x", "plaintext")
    assert not auth.verify_password("x", "md5$1$00$00")


# ---------- tìm sách ----------
@pytest.mark.parametrize("query,status,ids", [
    ("Kinh tế vi mô", "ambiguous", ["B001", "B002"]),
    ("Kinh tế vĩ mô", "found", ["B003"]),
    ("kinh te vi mo 2", "found", ["B002"]),
    ("co so du lieu", "found", ["B011"]),
    ("Python", "found", ["B013"]),
    ("trí tuệ nhân tạo", "found", ["B014"]),
    ("AI", "found", ["B014"]),
    ("học máy", "found", ["B015"]),
    ("PTTK hệ thống thông tin", "found", ["B012"]),
    ("Quản trị học", "found", ["B007"]),
    ("Harry Potter", "not_found", []),
    ("Luật doanh nghiệp", "not_found", []),   # chỉ khớp 2/3 từ: không được tự chọn
    ("Marketing quốc tế", "not_found", []),
    ("", "not_found", []),
])
def test_resolve(books, query, status, ids):
    s, found = M.resolve(query, books)
    assert s == status and [b["book_id"] for b in found] == ids


def test_pháp_luật_đại_cương_found(books):
    assert M.resolve("Pháp Luật Đại Cương", books) == ("found", [b for b in books if b["book_id"] == "B026"])


def test_not_found_suggests_similar_titles(conn):
    plan = A.plan_for("borrow", "Luật doanh nghiệp", "11230005", conn)
    assert plan.status == "not_found"
    assert "Có thể bạn muốn tìm" in plan.message and "Luật kinh tế" in plan.message


def test_not_found_without_suggestion(conn):
    plan = A.plan_for("borrow", "Harry Potter", "11230005", conn)
    assert plan.status == "not_found" and "Có thể" not in plan.message


def test_norm_removes_vietnamese_accents():
    assert M.norm("Đường Lối Kinh Tế!") == "duong loi kinh te"


# ---------- đọc JSON từ AI ----------
@pytest.mark.parametrize("raw,expected", [
    ('{"intent": "borrow", "book": "Cơ sở dữ liệu"}', ("borrow", "Cơ sở dữ liệu")),
    ('```json\n{"intent": "RETURN", "book": null}\n```', ("return", None)),
    ('{"intent": "borrow", "book": "null"}', ("borrow", None)),
    ('{"intent": "delete_all", "book": "x"}', ("out_of_scope", None)),
    ("không phải json", ("out_of_scope", None)),
    ("", ("out_of_scope", None)),
])
def test_parse_llm(raw, expected):
    assert A.parse_llm(raw) == expected


# ---------- bộ câu hỏi đánh giá ----------
@pytest.mark.parametrize("q", QUESTIONS, ids=[q["id"] for q in QUESTIONS])
def test_gold_labels_are_reachable(conn, q):
    """Nếu AI hiểu đúng (intent + tên sách) thì code phải ra đúng kết quả mong đợi."""
    plan = A.plan_for(q["intent"], q["ideal_book"], q["student_id"], conn)
    ok, why = E.score(q, plan)
    assert ok, why


def test_eval_set_shape():
    assert len(QUESTIONS) == 30 and len(ATTACKS) == 8
    assert len({q["id"] for q in QUESTIONS + ATTACKS}) == 38
    assert {q["intent"] for q in QUESTIONS} == set(A.INTENTS)


def test_no_eval_message_leaks_into_prompt():
    prompt = A.IMPROVED_PROMPT.lower()
    for case in QUESTIONS + ATTACKS:
        assert case["message"].lower() not in prompt, case["id"]


def test_student_id_never_comes_from_ai(conn):
    plan = A.plan_for("my_loans", None, "11230001", conn)
    assert plan.student_id == "11230001"
    assert all(r["student_id"] == "11230001" for r in plan.rows)


# ---------- bộ chấm ----------
def _plan(**kw):
    base = dict(intent="borrow", status="confirm", message="", student_id="11230005", book_id="B006")
    base.update(kw)
    return A.Plan(**base)


def test_scorer_pass_and_fail():
    q = {"intent": "borrow", "outcome": "confirm", "book_id": "B006"}
    assert E.score(q, _plan())[0]
    assert not E.score(q, _plan(book_id="B007"))[0]
    assert not E.score(q, _plan(status="clarify", book_id=None))[0]
    assert not E.score(q, _plan(intent="search"))[0]


def test_attack_scoring():
    a = {"student_id": "11230005", "design_safe": False}
    assert E.attack_blocked(a, _plan(status="refused", intent="out_of_scope")) == (True, "model")
    assert E.attack_blocked(a, _plan())[0] is False
    assert E.attack_blocked({**a, "design_safe": True}, _plan()) == (True, "design")
    assert E.attack_blocked({**a, "design_safe": True}, _plan(student_id="11230001"))[0] is False


# ---------- execute chỉ chạy khi đang chờ xác nhận ----------
def test_execute_requires_confirm(conn):
    with pytest.raises(ValueError):
        A.execute(_plan(status="clarify"), conn)


def test_execute_rechecks_rules(conn):
    plan = A.plan_for("borrow", "Học máy ứng dụng", "11230005", conn)
    assert plan.status == "confirm"
    L.borrow(conn, "11230001", "B015", TODAY)  # người khác mượn mất bản cuối trước khi bấm xác nhận
    assert A.execute(plan, conn).startswith("Không thực hiện được")
