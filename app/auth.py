"""Đăng nhập: băm mật khẩu bằng PBKDF2-HMAC-SHA256 có salt riêng (chỉ dùng thư viện chuẩn).

Định dạng lưu trong DB: pbkdf2_sha256$<số vòng>$<salt hex>$<hash hex>
"""
import hashlib
import hmac
import secrets

ITERATIONS = 200_000
MAX_FAILED = 5  # sai quá 5 lần trong một phiên thì khoá đăng nhập


def hash_password(password: str, salt: bytes | None = None, iterations: int = ITERATIONS) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations, salt_hex, hash_hex = stored.split("$")
    except (AttributeError, ValueError):
        return False
    if algo != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
    return hmac.compare_digest(digest.hex(), hash_hex)  # so sánh thời gian hằng, chống đoán dần


# Hash giả để vẫn tốn thời gian như thật khi mã SV không tồn tại (không lộ mã nào có thật qua tốc độ)
_DUMMY = hash_password("not-a-real-password", salt=b"\0" * 16)


def login(conn, student_id: str, password: str):
    """Trả về dict sinh viên nếu đúng, None nếu sai. Không phân biệt 'sai mã' với 'sai mật khẩu'."""
    row = conn.execute("SELECT * FROM students WHERE student_id = ?", ((student_id or "").strip(),)).fetchone()
    stored = row["password_hash"] if row else _DUMMY
    ok = verify_password(password or "", stored)
    if not (row and ok):
        return None
    student = dict(row)
    student.pop("password_hash")
    return student
