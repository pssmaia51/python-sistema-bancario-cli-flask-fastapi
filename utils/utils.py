from decimal import Decimal, InvalidOperation


def validar_texto_obrigatorio(valor: str, nome_campo: str) -> str:
    if not isinstance(valor, str):
        raise TypeError(f"{nome_campo} deve ser texto.")
    texto = " ".join(valor.split())
    if not texto:
        raise ValueError(f"{nome_campo} é obrigatório.")
    if not any(ch.isalpha() for ch in texto):
        raise ValueError(f"{nome_campo} deve conter letras.")
    return texto

def validar_codigo_numerico(
    valor: str, nome_campo: str, permitir_hifen: bool = False
) -> str:
    """Valida códigos numéricos (como agência e conta), preservando zeros à esquerda."""
    if not isinstance(valor, str):
        raise TypeError(f"{nome_campo} deve ser texto.")

    codigo = "".join(valor.split())
    if not codigo:
        raise ValueError(f"{nome_campo} é obrigatório.")

    if permitir_hifen:
        partes = codigo.split("-")
        if (
            len(partes) > 2
            or any(not parte.isdigit() for parte in partes)
            or any(parte == "" for parte in partes)
        ):
            raise ValueError(
                f"{nome_campo} deve conter apenas números (opcionalmente com um hífen)."
            )
    else:
        if not codigo.isdigit():
            raise ValueError(f"{nome_campo} deve conter apenas números.")

    return codigo


def validar_cpf(cpf: str) -> str:
    if not isinstance(cpf, str):
        raise TypeError("O CPF deve ser texto.")

    cpf_limpo = cpf.strip()
    if not cpf_limpo:
        raise ValueError("O CPF do cliente é obrigatório.")

    if not cpf_limpo.isdigit() or len(cpf_limpo) != 11:
        raise ValueError("O CPF deve conter exatamente 11 números.")

    # Evita sequências repetidas óbvias (ex.: 00000000000, 11111111111)
    if cpf_limpo == cpf_limpo[0] * 11:
        raise ValueError("O CPF informado é inválido.")

    # Cálculo dos dois dígitos verificadores
    soma_1 = sum(int(cpf_limpo[i]) * (10 - i) for i in range(9))
    digito_1 = (soma_1 * 10) % 11
    digito_1 = 0 if digito_1 == 10 else digito_1

    soma_2 = sum(int(cpf_limpo[i]) * (11 - i) for i in range(10))
    digito_2 = (soma_2 * 10) % 11
    digito_2 = 0 if digito_2 == 10 else digito_2

    if cpf_limpo[-2:] != f"{digito_1}{digito_2}":
        raise ValueError("O CPF informado possui dígitos verificadores inválidos.")

    return cpf_limpo


def validar_valor_monetario(valor: Decimal, max_casas: int = 2) -> Decimal:
    if not isinstance(valor, Decimal):
        raise TypeError("O valor deve ser informado utilizando Decimal.")

    try:
        finito = valor.is_finite()
    except InvalidOperation:
        finito = False

    if not finito or valor <= Decimal("0.00"):
        raise ValueError("O valor deve ser positivo e válido.")

    if valor.as_tuple().exponent < -max_casas:
        raise ValueError(
            f"O valor não pode possuir mais de {max_casas} casas decimais."
        )

    return valor