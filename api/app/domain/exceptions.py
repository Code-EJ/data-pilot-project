class DomainException(Exception):
    """Exceção base para regras de negócio e validações de domínio."""

    def __init__(self, message: str, code: str = "domain_error", status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code


class InvalidCredentialsException(DomainException):
    """Exceção lançada quando credenciais de autenticação são inválidas."""

    def __init__(self, message: str = "Credenciais inválidas"):
        super().__init__(message=message, code="unauthorized", status_code=401)

class UserNotFoundException(DomainException):
    """Exceção lançada quando o usuário autenticado não é encontrado."""

    def __init__(self, message: str = "Usuário não encontrado"):
        super().__init__(message=message, code="unauthorized", status_code=401)