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


class DuplicateEmailException(DomainException):
    """A identidade da conta é única, inclusive em cadastros concorrentes."""

    def __init__(self):
        super().__init__(
            message="Este e-mail já está cadastrado.",
            code="conflict",
            status_code=409,
        )


class UserNotFoundException(DomainException):
    """Uma sessão válida não identifica uma conta existente."""

    def __init__(self):
        super().__init__(message="Unauthorized", code="unauthorized", status_code=401)
