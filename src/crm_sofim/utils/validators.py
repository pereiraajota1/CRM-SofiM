"""Funções utilitárias de limpeza e validação de dados."""


def limpar_numeros(texto: str) -> str:
    """Remove caracteres de pontuação e mantém apenas os dígitos."""
    return "".join(char for char in texto if char.isdigit())


def validar_documento(documento: str) -> bool:
    """Valida se o documento possui 11 dígitos (CPF) ou 14 dígitos (CNPJ)."""
    doc_limpo = limpar_numeros(documento)
    return len(doc_limpo) in (11, 14)


def validar_email(email: str) -> bool:
    """Faz uma verificação básica de formato de e-mail."""
    email = email.strip()
    return "@" in email and "." in email.split("@")[-1]


def formatar_instagram(arroba: str) -> str:
    """Remove espaços e garante que o perfil comece com '@'."""
    arroba = arroba.strip()
    if not arroba:
        return ""
    return arroba if arroba.startswith("@") else f"@{arroba}"


def validar_valor_positivo(valor: float) -> bool:
    """Verifica se um valor financeiro ou numérico é maior que zero."""
    return valor > 0


def validar_dia_mes(dia: int) -> bool:
    """Verifica se o dia está dentro do intervalo válido de um mês (1 a 31)."""
    return 1 <= dia <= 31


def validar_status(status: str, permitidos: set[str]) -> bool:
    """Verifica se o status informado faz parte do conjunto permitido."""
    return status.strip().lower() in permitidos
