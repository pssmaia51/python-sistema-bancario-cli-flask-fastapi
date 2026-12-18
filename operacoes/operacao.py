from decimal import Decimal

from entidades.conta import Conta
from entidades.transacao import Transacao
from utils import validar_valor_monetario


class Operacao:
    """Coordena as operações bancárias e mantém o histórico de transações."""

    def __init__(self):
        # Armazena todas as transações concluídas com sucesso
        self._transacoes: list[Transacao] = []

    @property
    def transacoes(self) -> tuple[Transacao, ...]:
        """Retorna uma tupla imutável com o histórico de transações."""
        return tuple(self._transacoes)

    def _validar_conta(self, conta: Conta, mensagem: str) -> Conta:
        """Garante que o objeto informado seja uma instância válida de Conta."""
        if not isinstance(conta, Conta):
            raise TypeError(mensagem)
        return conta

    def depositar(
        self,
        conta: Conta,
        valor: Decimal,
        descricao: str = "Depósito em conta",
    ) -> Transacao:
        """Credita um valor na conta e registra a transação no histórico."""
        conta_valida = self._validar_conta(
            conta, "É necessário informar uma conta válida para depósito."
        )
        valor_valido = validar_valor_monetario(valor)

        # Executa o crédito primeiro para só registrar a transação se for válido
        conta_valida._creditar(valor_valido)

        transacao = Transacao(
            tipo="Deposito",
            valor=valor_valido,
            descricao=descricao,
        )
        self._transacoes.append(transacao)
        return transacao

    def sacar(
        self,
        conta: Conta,
        valor: Decimal,
        descricao: str = "Saque em conta",
    ) -> Transacao:
        """Debita um valor da conta (se houver saldo e conta ativa) e registra."""
        conta_valida = self._validar_conta(
            conta, "É necessário informar uma conta válida para saque."
        )
        valor_valido = validar_valor_monetario(valor)

        # Debita primeiro para evitar registro caso falte saldo ou conta esteja inativa
        conta_valida._debitar(valor_valido)

        transacao = Transacao(
            tipo="Saque",
            valor=valor_valido,
            descricao=descricao,
        )
        self._transacoes.append(transacao)
        return transacao

    def transferir(
        self,
        conta_origem: Conta,
        conta_destino: Conta,
        valor: Decimal,
        descricao: str = "Transferência entre contas",
    ) -> Transacao:
        """Transfere um valor entre duas contas válidas e registra a operação."""
        origem = self._validar_conta(
            conta_origem, "É necessário informar uma conta de origem válida."
        )
        destino = self._validar_conta(
            conta_destino, "É necessário informar uma conta de destino válida."
        )
        valor_valido = validar_valor_monetario(valor)

        if origem is destino:
            raise ValueError(
                "A conta de origem e a conta de destino devem ser diferentes."
            )

        # Valida e debita na origem antes de creditar no destino
        origem._debitar(valor_valido)
        try:
            destino._creditar(valor_valido)
        except Exception:
            # Estorna na origem caso o crédito no destino falhe (ex.: conta destino inativa)
            origem._creditar(valor_valido)
            raise

        transacao = Transacao(
            tipo="Transferencia",
            valor=valor_valido,
            descricao=descricao,
        )
        self._transacoes.append(transacao)
        return transacao

    def filtrar_transacoes(self, tipo: str) -> tuple[Transacao, ...]:
        """Retorna as transações filtradas pelo tipo ('Deposito', 'Saque' ou 'Transferencia')."""
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("O tipo para filtro deve ser um texto válido.")

        tipo_padrao = tipo.strip().capitalize()
        return tuple(t for t in self._transacoes if t.tipo == tipo_padrao)

    def extrato(self, conta: Conta | None = None) -> str:
        """Gera um extrato textual formatado das transações (e do saldo se uma conta for informada)."""
        if conta is not None:
            self._validar_conta(conta, "É necessário informar uma conta válida para o extrato.")

        linhas = ["=== EXTRATO BANCÁRIO ==="]

        if not self._transacoes:
            linhas.append("Nenhuma transação registrada.")
        else:
            for t in self._transacoes:
                linhas.append(f"- {t}")

        if conta is not None:
            linhas.append("-" * 24)
            linhas.append(f"Conta {conta.numero} | Saldo atual: R$ {conta.saldo:.2f}")

        return "\n".join(linhas)