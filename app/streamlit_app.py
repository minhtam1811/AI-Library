"""Giao diện web. Chạy: streamlit run app/streamlit_app.py"""
import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import assistant as A  # noqa: E402
from app import auth  # noqa: E402
from app import library as L  # noqa: E402
from app import matching as M  # noqa: E402

st.set_page_config(page_title="Trợ lý thư viện", page_icon="📚", layout="wide")

st.markdown(
    """
<style>
.block-container {padding-top: 3rem; max-width: 1100px;}
.hero {background: linear-gradient(120deg, #0b3d91 0%, #1565c0 60%, #42a5f5 100%);
       color: #fff; padding: 1.3rem 1.6rem; border-radius: 16px; margin-bottom: 1.2rem;}
.hero h1 {color: #fff; font-size: 1.7rem; margin: 0 0 .2rem 0; padding: 0;}
.hero p {margin: 0; opacity: .9;}
.book {border: 1px solid #e3e8ef; border-radius: 12px; padding: .75rem .9rem; margin-bottom: .6rem; background: #fff;}
.book .t {font-weight: 600; color: #0b3d91;}
.book .a {font-size: .85rem; color: #5f6b7a;}
.badge {display: inline-block; padding: .1rem .55rem; border-radius: 999px; font-size: .78rem; font-weight: 600;}
.ok {background: #e6f4ea; color: #1e7b34;}
.warn {background: #fff4e0; color: #9a5b00;}
.bad {background: #fde8e8; color: #b42318;}
.muted {background: #eef1f5; color: #5f6b7a;}
.login {max-width: 420px; margin: 0 auto;}
</style>
""",
    unsafe_allow_html=True,
)

conn = L.connect()


# ---------- tiện ích hiển thị ----------
def due_badge(loan: dict) -> str:
    left = (L.date.fromisoformat(loan["due_date"]) - L.today()).days
    if left < 0:
        return f'<span class="badge bad">Quá hạn {-left} ngày</span>'
    if left <= 3:
        return f'<span class="badge warn">Còn {left} ngày</span>'
    return f'<span class="badge ok">Còn {left} ngày</span>'


def stock_badge(book: dict) -> str:
    if book["available"] <= 0:
        return '<span class="badge bad">Đã mượn hết</span>'
    return f'<span class="badge ok">Còn {book["available"]}/{book["copies"]} bản</span>'


def book_card(book: dict) -> str:
    return (f'<div class="book"><div class="t">{book["title"]}</div>'
            f'<div class="a">{book["author"]} · {book["category"]}</div>{stock_badge(book)}</div>')


def ddmm(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


# ---------- thanh bên ----------
# ---------- đăng nhập ----------
def login_screen():
    st.markdown(
        '<div class="hero"><h1>📚 Trợ lý mượn trả sách</h1>'
        '<p>Đăng nhập bằng mã sinh viên để tìm, mượn, trả và gia hạn sách.</p></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        failed = st.session_state.get("failed", 0)
        if failed >= auth.MAX_FAILED:
            st.error("Bạn đã nhập sai quá 5 lần. Đóng tab và mở lại để thử tiếp.")
            return
        with st.form("login"):
            st.markdown("#### 🔐 Đăng nhập")
            sid_in = st.text_input("Mã sinh viên", placeholder="vd: 11230001")
            pw = st.text_input("Mật khẩu", type="password")
            if st.form_submit_button("Đăng nhập", type="primary", use_container_width=True):
                user = auth.login(conn, sid_in, pw)
                if user:
                    st.session_state.update(user=user, failed=0, sid=None)
                    st.rerun()
                st.session_state.failed = failed + 1
                st.error(f"Sai mã sinh viên hoặc mật khẩu (còn {auth.MAX_FAILED - failed - 1} lần thử).")
        with st.expander("Tài khoản demo"):
            st.markdown("Mật khẩu chung: `demo@123`")
            st.markdown(
                "| Mã SV | Tình huống |\n|---|---|\n"
                "| 11230001 | Đang mượn 3 cuốn, bình thường |\n"
                "| 11230002 | Có sách quá hạn 14 ngày |\n"
                "| 11230003 | Đã mượn đủ 5 cuốn |\n"
                "| 11230004 | Có sách đã gia hạn 1 lần |\n"
                "| 11230005 | Chưa mượn cuốn nào |"
            )


if "user" not in st.session_state:
    login_screen()
    st.stop()

me = st.session_state.user
sid = me["student_id"]  # BR8: mã SV chỉ lấy từ phiên đăng nhập

with st.sidebar:
    st.markdown(f"### 👤 {me['full_name']}")
    st.caption(f"Mã SV {sid} · Khoa {me['faculty']}")
    if st.button("🚪 Đăng xuất", use_container_width=True):
        for k in ("user", "sid", "history", "pending", "queued"):
            st.session_state.pop(k, None)
        st.rerun()
    st.divider()
    st.markdown("### 📋 Quy định")
    st.markdown(L.RULES_TEXT.split("\n", 1)[1])
    st.divider()
    mode = st.radio("Chế độ prompt", ["improved", "baseline"], horizontal=True,
                    help="Dùng để so sánh trong bộ đánh giá: baseline chỉ liệt kê intent, improved có định nghĩa và ví dụ mẫu.")
    if st.button("🗑️ Xoá hội thoại", use_container_width=True):
        st.session_state.update(history=[], pending=None)
        st.rerun()

if st.session_state.get("sid") != sid:  # đổi sinh viên thì xoá hội thoại cũ
    st.session_state.update(sid=sid, history=[], pending=None)

st.markdown(
    f'<div class="hero"><h1>📚 Trợ lý mượn trả sách</h1>'
    f'<p>Xin chào {me["full_name"]}! Tìm, mượn, trả, gia hạn sách bằng tiếng Việt, có dấu hay không dấu đều được.</p>'
    f'<p style="font-size:.8rem;margin-top:.4rem">Bản demo · dữ liệu giả lập · hôm nay {L.today():%d/%m/%Y}</p></div>',
    unsafe_allow_html=True,
)

loans = L.active_loans(conn, sid)
overdue = [l for l in loans if l["overdue_days"] > 0]
due_soon = [l for l in loans if l["overdue_days"] == 0 and (L.date.fromisoformat(l["due_date"]) - L.today()).days <= 3]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Đang mượn", f"{len(loans)} / {L.MAX_LOANS} cuốn",
          help=f"Số sách bạn đang giữ / số tối đa được mượn cùng lúc ({L.MAX_LOANS} cuốn).")
left = L.MAX_LOANS - len(loans)
c1.progress(len(loans) / L.MAX_LOANS, text=f"Còn mượn được {left} cuốn" if left else "Đã mượn đủ, trả bớt để mượn tiếp")
c2.metric("Sắp đến hạn (≤ 3 ngày)", len(due_soon))
c3.metric("Quá hạn", len(overdue))
c4.metric("Phạt tạm tính", L.money(sum(L.fine_for(l) for l in overdue)))
if overdue:
    st.error(f"Bạn có {len(overdue)} sách quá hạn. Hãy trả trước khi mượn thêm.", icon="⚠️")

tab_chat, tab_books, tab_me = st.tabs(["💬 Trợ lý", "📖 Kho sách", "👤 Tài khoản của tôi"])

# ---------- tab chat ----------
EXAMPLES = ["Thư viện có sách về trí tuệ nhân tạo không?", "mượn Kinh tế vi mô",
            "Sách của mình bao giờ phải trả?", "Gia hạn sách", "Trả muộn bị phạt bao nhiêu?"]

with tab_chat:
    box = st.container(height=420, border=True)
    with box:
        if not st.session_state.history:
            st.markdown("👋 **Bạn có thể hỏi như sau:**")
            cols = st.columns(3)
            for i, ex in enumerate(EXAMPLES):
                if cols[i % 3].button(ex, use_container_width=True, key=f"ex{i}"):
                    st.session_state.queued = ex
                    st.rerun()
        for item in st.session_state.history:
            with st.chat_message(item["role"]):
                st.write(item["text"])
                for b in item.get("books", []):
                    st.markdown(book_card(b), unsafe_allow_html=True)

    pending = st.session_state.pending
    if pending is not None:
        a, b, _ = st.columns([1, 1, 3])
        if a.button("✅ Xác nhận", type="primary", use_container_width=True):
            st.session_state.history.append({"role": "assistant", "text": A.execute(pending, conn)})
            st.session_state.pending = None
            st.rerun()
        if b.button("Huỷ", use_container_width=True):
            st.session_state.history.append({"role": "assistant", "text": "Đã huỷ."})
            st.session_state.pending = None
            st.rerun()

    msg = st.chat_input("Ví dụ: cho mình mượn cuốn Cơ sở dữ liệu") or st.session_state.pop("queued", None)
    if msg:
        st.session_state.history.append({"role": "user", "text": msg})
        with st.spinner("Đang xử lý..."):
            plan = A.handle(msg, sid, mode, conn)
        text = plan.message
        books = []
        if plan.intent == "search" and plan.rows:  # kết quả tìm kiếm hiện dạng thẻ
            text, books = "Kết quả tìm kiếm:", plan.rows
        st.session_state.history.append({"role": "assistant", "text": text, "books": books})
        st.session_state.pending = plan if plan.status == "confirm" else None
        st.rerun()

# ---------- tab kho sách ----------
with tab_books:
    all_books = L.all_books(conn)
    f1, f2, f3 = st.columns([3, 2, 1])
    q = f1.text_input("Tìm theo tên (không dấu cũng được)", placeholder="vd: kinh te luong")
    cats = ["Tất cả"] + sorted({b["category"] for b in all_books})
    cat = f2.selectbox("Danh mục", cats)
    only_free = f3.toggle("Còn bản", value=False)
    shown = [b for _, b in M.rank(q, all_books)] if q.strip() else all_books
    shown = [b for b in shown if (cat == "Tất cả" or b["category"] == cat) and (not only_free or b["available"] > 0)]
    st.caption(f"{len(shown)} / {len(all_books)} đầu sách")
    cols = st.columns(3)
    for i, b in enumerate(shown):
        cols[i % 3].markdown(book_card(b), unsafe_allow_html=True)
    if not shown and q.strip():
        near = M.suggest(q, all_books)
        st.info("Không tìm thấy." + (" Có thể bạn muốn tìm: " + ", ".join(b["title"] for b in near) if near else ""))

# ---------- tab tài khoản ----------
with tab_me:
    st.markdown("#### Đang mượn")
    if loans:
        for l in loans:
            fine = f' · phạt tạm tính <b>{L.money(L.fine_for(l))}</b>' if l["overdue_days"] else ""
            renew = "đã gia hạn" if l["renew_count"] else "chưa gia hạn"
            st.markdown(
                f'<div class="book"><div class="t">{l["title"]}</div>'
                f'<div class="a">Mượn {ddmm(l["borrow_date"])} · hạn trả {ddmm(l["due_date"])} · {renew}{fine}</div>'
                f'{due_badge(l)}</div>', unsafe_allow_html=True)
    else:
        st.info("Bạn chưa mượn cuốn nào.")
    st.markdown("#### Lịch sử")
    hist = L.loan_history(conn, sid)
    if hist:
        st.dataframe(pd.DataFrame([{
            "Sách": h["title"], "Ngày mượn": ddmm(h["borrow_date"]), "Hạn trả": ddmm(h["due_date"]),
            "Ngày trả": ddmm(h["return_date"]), "Tiền phạt": L.money(h["fine"]) if h["fine"] else "-",
        } for h in hist]), hide_index=True, use_container_width=True)
    else:
        st.caption("Chưa có lượt trả nào.")
