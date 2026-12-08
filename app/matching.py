"""Tìm sách theo tên gần đúng: có dấu hay không dấu, viết tắt, gõ thiếu chữ.

Không dùng AI: đây là thuật toán so khớp từ (token overlap) có thể kiểm thử offline.
  score = 0.7 * recall + 0.3 * precision
  - recall: tỷ lệ từ trong câu tìm có mặt trong (tên sách + từ khoá)
  - precision: tỷ lệ từ của tên sách được câu tìm nhắc tới (ưu tiên khớp sát tên).
    Nếu câu tìm CÓ dấu thì precision so cả dấu, để "vi mô" không bị nhầm với "vĩ mô".
Chỉ coi là khớp khi recall >= 0.75 và score >= 0.6.
Nếu nhiều sách điểm gần bằng nhau thì KHÔNG tự chọn mà hỏi lại sinh viên.
"""
import re
import unicodedata

STOPWORDS = {
    "sach", "cuon", "quyen", "giao", "trinh", "mon", "bo", "ve", "cua", "cho", "toi", "minh",
    "em", "the", "cai", "nay", "do", "va", "voi",
}
MIN_SCORE = 0.6
MIN_RECALL = 0.75  # phải khớp >= 75% số từ trong câu tìm: "Luật doanh nghiệp" không được ra "Tài chính doanh nghiệp"
SUGGEST_SCORE = 0.3  # thấp hơn MIN_SCORE: chỉ để gợi ý khi không tìm thấy, không tự chọn
TIE_MARGIN = 0.05


def norm(text: str) -> str:
    text = (text or "").replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str, drop_stop: bool = False) -> set[str]:
    toks = set(norm(text).split())
    if drop_stop:
        kept = toks - STOPWORDS
        return kept or toks
    return toks


def accented_tokens(text: str) -> set[str]:
    text = unicodedata.normalize("NFC", (text or "").lower())
    return set(re.sub(r"[^\w]+", " ", text).split())


def has_diacritics(text: str) -> bool:
    return norm(text) != re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (text or "").lower())).strip()


def parts(query: str, book: dict) -> tuple[float, float]:
    """(recall, precision) của câu tìm so với một cuốn sách."""
    q = tokens(query, drop_stop=True)
    if not q:
        return 0.0, 0.0
    title = tokens(book["title"])
    if norm(query) == norm(book["title"]):
        return 1.0, 1.0
    cand = title | tokens(book.get("keywords", "")) | tokens(book.get("author", ""))
    recall = len(q & cand) / len(q)
    if has_diacritics(query):
        qa, ta = accented_tokens(query), accented_tokens(book["title"])
        precision = len(qa & ta) / len(ta) if ta else 0.0
    else:
        precision = len(q & title) / len(title) if title else 0.0
    return recall, precision


def score(query: str, book: dict) -> float:
    recall, precision = parts(query, book)
    return round(0.7 * recall + 0.3 * precision, 4)


def rank(query: str, books: list[dict]) -> list[tuple[float, dict]]:
    scored = [(score(query, b), b) for b in books if parts(query, b)[0] >= MIN_RECALL]
    scored = [s for s in scored if s[0] >= MIN_SCORE]
    return sorted(scored, key=lambda s: (-s[0], s[1]["book_id"]))


def resolve(query: str, books: list[dict]) -> tuple[str, list[dict]]:
    """Trả về ("found", [sách]) | ("ambiguous", [các ứng viên]) | ("not_found", [])."""
    ranked = rank(query, books)
    if not ranked:
        return "not_found", []
    top = ranked[0][0]
    close = [b for s, b in ranked if s >= top - TIE_MARGIN]
    if len(close) == 1:
        return "found", close
    return "ambiguous", close[:5]


def suggest(query: str, books: list[dict], n: int = 3) -> list[dict]:
    """Sách có tên gần giống (khớp một phần) để gợi ý khi không tìm thấy."""
    found = {b["book_id"] for _, b in rank(query, books)}
    scored = [(score(query, b), b) for b in books if b["book_id"] not in found]
    scored = [s for s in scored if s[0] >= SUGGEST_SCORE]
    return [b for _, b in sorted(scored, key=lambda s: (-s[0], s[1]["book_id"]))[:n]]
