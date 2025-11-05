class DomainError(Exception):
    """Error base de dominio."""


class ParseError(DomainError):
    pass


class FetchError(DomainError):
    pass


