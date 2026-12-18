from datetime import datetime
from decimal import Decimal
import unicodedata

from utils import validar_texto_obrigatorio, validar_valor_monetario


def _normalizar_tipo_transacao(tipo: str) -> str:
    """Padroniza o tipo da transação ignorando espaços, acentos e caixa."""
    texto_limpo = validar_texto_obrigatorio(tipo, "O tipo da transação")

    # Remove acentos para aceitar "deposito"/"depósito" e "transferencia"/"transferência"
    sem_acentos = "".join(
        ch for ch in unicodedata.normalize("NFKD", texto_limpo)
        if not unicodedata.combining(ch)
    )
    chave = sem_acentos.casefold()

    mapa_tipos = {
        "deposito": "Deposito",
        "saque": "Saque",
        "transferencia": "Transferencia",
    }

    if chave not in mapa_tipos:
        raise ValueError(
            "Tipo de transação inválido. Use 'Deposito', 'Saque' ou 'Transferencia'."
        )

    return mapa_tipos[chave]


class Transacao:
    """Representa uma movimentação financeira registrada no histórico."""

    def __init__(
        self,
        tipo: str,
        valor: Decimal,
        descricao: str = "",
        data: datetime | None = None,
    ):
        # Valida e padroniza tipo e valor usando o módulo utils
        self._tipo = _normalizar_tipo_transacao(tipo)
        self._valor = validar_valor_monetario(valor)

        # Valida a descrição apenas se for informada (ou diferente de string)
        if not isinstance(descricao, str):
            raise TypeError("A descrição da transação deve ser texto.")
        self._descricao = descricao.strip()

        # Usa a data informada (útil para testes) ou o momento atual
        if data is not None and not isinstance(data, datetime):
            raise TypeError("A data da transação deve ser um objeto datetime.")
        self._data = data if data is not None else datetime.now()

    @property
    def tipo(self) -> str:
        """Retorna o tipo da transação."""
        return self._tipo

    @property
    def valor(self) -> Decimal:
        """Retorna o valor monetário da transação."""
        return self._valor

    @property
    def data(self) -> datetime:
        """Retorna o timestamp de criação da transação."""
        return self._data

    @property
    def descricao(self) -> str:
        """Retorna a descrição da transação."""
        return self._descricao

    def __str__(self) -> str:
        """Retorna a representação legível da transação."""
        base = (
            f"Tipo: {self.tipo} | "
            f"Valor: R$ {self.valor:.2f} | "
            f"Data: {self.data:%d/%m/%Y %H:%M:%S}"
        )
        if self.descricao:
            return f"{base} | Descrição: {self.descricao}"
        return base