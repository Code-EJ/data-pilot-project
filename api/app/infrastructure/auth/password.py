import bcrypt
from passlib.context import CryptContext

if not hasattr(bcrypt, "__about__"):
    class _BcryptAbout:
        __version__ = getattr(bcrypt, "__version__", "4.0.0")

    bcrypt.__about__ = _BcryptAbout()  # type: ignore[attr-defined]

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__truncate_error=True)


def _valid_bcrypt_input(password: str) -> bool:
    try:
        return bool(password) and "\x00" not in password and len(password.encode("utf-8")) <= 72
    except UnicodeError:
        return False


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not _valid_bcrypt_input(plain_password):
        simulate_password_verification()
        return False
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    if not _valid_bcrypt_input(password):
        raise ValueError("A senha não é compatível com o limite bcrypt.")
    return pwd_context.hash(password)


def simulate_password_verification(elapsed: float = 0.0) -> bool:
    return pwd_context.dummy_verify(elapsed=elapsed)
