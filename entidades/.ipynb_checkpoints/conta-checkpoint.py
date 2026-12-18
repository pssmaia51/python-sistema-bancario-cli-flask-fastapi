from decimal import Decimal
import unicodedata

from utils import (
    validar_codigo_numerico,
    validar_texto_obrigatorio,
    validar_valor_monetario,
)


def _normalizar_tipo_conta(tipo: str) -> str:
    """Padroniza o tipo da conta ignorando espaços, maiúsculas/minúsculas e acentos."""
    texto_limpo = validar_texto_obrigatorio(tipo, "O tipo da conta")

    # Remove acentos para aceitar tanto "poupança" quanto "poupanca"
    sem_acentos = "".join(
        ch for ch in unicodedata.normalize("NFKD", texto_limpo)
        if not unicodedata.combining(ch)
    )
    chave = sem_acentos.casefold()

    mapa_tipos = {
        "corrente": "Corrente",
        "poupanca": "Poupança",
    }

    if chave not in mapa_tipos:
        raise ValueError("Tipo de conta inválido. Use 'Corrente' ou 'Poupança'.")

    return mapa_tipos[chave]


class Conta:
    """Representa uma conta bancária com saldo, estado e operações internas."""

    def __init__(self, numero: str, agencia: str, tipo: str):
        # Valida número e agência como códigos numéricos (mantendo zeros à esquerda)
        self._numero = validar_codigo_numerico(
            numero, "O número da conta", permitir_hifen=True
        )
        self._agencia = validar_codigo_numerico(
            agencia, "A agência", permitir_hifen=False
        )
        self._tipo = _normalizar_tipo_conta(tipo)

        # Toda nova conta inicia zerada e ativa por padrão
        self._saldo = Decimal("0.00")
        self._ativa = True

    @property
    def numero(self) -> str:
        """Retorna o número da conta."""
        return self._numero

    @property
    def agencia(self) -> str:
        """Retorna a agência da conta."""
        return self._agencia

    @property
    def tipo(self) -> str:
        """Retorna o tipo da conta ('Corrente' ou 'Poupança')."""
        return self._tipo

    @property
    def saldo(self) -> Decimal:
        """Retorna o saldo atual da conta."""
        return self._saldo

    @property
    def ativa(self) -> bool:
        """Indica se a conta está ativa."""
        return self._ativa

    def ativar(self) -> None:
        """Ativa a conta."""
        self._ativa = True

    def desativar(self) -> None:
        """Desativa a conta."""
        self._ativa = False

    def _validar_valor(self, valor: Decimal) -> Decimal:
        """Valida valores monetários delegando ao módulo utils."""
        return validar_valor_monetario(valor)

    def _validar_conta_ativa(self) -> None:
        """Garante que a conta esteja ativa antes de movimentar saldo."""
        if not self.ativa:
            raise ValueError("A conta está inativa.")

    def _creditar(self, valor: Decimal) -> Decimal:
        """Adiciona um valor válido ao saldo e retorna o novo saldo."""
        self._validar_conta_ativa()
        valor_valido = self._validar_valor(valor)

        self._saldo += valor_valido
        return self._saldo

    def _debitar(self, valor: Decimal) -> Decimal:
        """Subtrai um valor válido do saldo (se houver saldo) e retorna o novo saldo."""
        self._validar_conta_ativa()
        valor_valido = self._validar_valor(valor)

        if valor_valido > self._saldo:
            raise ValueError("Saldo insuficiente.")

        self._saldo -= valor_valido
        return self._saldo

    def __str__(self) -> str:
        """Retorna a representação legível da conta."""
        estado = "Ativa" if self.ativa else "Inativa"
        return (
            f"Conta: {self.numero} | "
            f"Agência: {self.agencia} | "
            f"Tipo: {self.tipo} | "
            f"Saldo: R$ {self.saldo:.2f} | "
            f"Estado: {estado}"
        )