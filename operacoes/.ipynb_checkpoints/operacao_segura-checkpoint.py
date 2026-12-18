from decimal import Decimal

from entidades.conta import Conta
from entidades.transacao import Transacao
from entidades.usuario import Usuario
from repositorios.memoria import RepositorioMemoria
from utils import validar_valor_monetario


class PermissaoNegadaError(PermissionError):
    """Exceção lançada quando um usuário tenta acessar recurso sem autorização."""


class OperacaoSegura:
    """Coordena operações bancárias exigindo usuário autenticado e autorizado."""

    def __init__(self, repositorio: RepositorioMemoria):
        self._repo = repositorio

    def _exigir_usuario_ativo(self, usuario: Usuario | None) -> Usuario:
        if not isinstance(usuario, Usuario) or not usuario.ativo:
            raise PermissaoNegadaError("Usuário não autenticado ou inativo.")
        return usuario

    def _exigir_acesso_conta(self, usuario: Usuario, conta: Conta) -> None:
        if usuario.papel == "admin":
            return

        dono_cpf = self._repo.obter_cpf_dono_conta(conta.numero)
        if not usuario.cpf_cliente or dono_cpf != usuario.cpf_cliente:
            raise PermissaoNegadaError(
                "Acesso negado: esta conta não pertence ao usuário autenticado."
            )

    def depositar(
        self,
        usuario: Usuario,
        conta: Conta,
        valor: Decimal,
        descricao: str = "Depósito em conta",
    ) -> Transacao:
        user = self._exigir_usuario_ativo(usuario)
        self._exigir_acesso_conta(user, conta)
        valor_valido = validar_valor_monetario(valor)

        conta._creditar(valor_valido)
        transacao = Transacao(tipo="Deposito", valor=valor_valido, descricao=descricao)
        self._repo.registrar_transacao(transacao)
        return transacao

    def sacar(
        self,
        usuario: Usuario,
        conta: Conta,
        valor: Decimal,
        descricao: str = "Saque em conta",
    ) -> Transacao:
        user = self._exigir_usuario_ativo(usuario)
        self._exigir_acesso_conta(user, conta)
        valor_valido = validar_valor_monetario(valor)

        conta._debitar(valor_valido)
        transacao = Transacao(tipo="Saque", valor=valor_valido, descricao=descricao)
        self._repo.registrar_transacao(transacao)
        return transacao

    def transferir(
        self,
        usuario: Usuario,
        conta_origem: Conta,
        conta_destino: Conta,
        valor: Decimal,
        descricao: str = "Transferência entre contas",
    ) -> Transacao:
        user = self._exigir_usuario_ativo(usuario)
        self._exigir_acesso_conta(user, conta_origem)
        if conta_origem is conta_destino:
            raise ValueError("A conta de origem e a conta de destino devem ser diferentes.")

        valor_valido = validar_valor_monetario(valor)
        conta_origem._debitar(valor_valido)
        try:
            conta_destino._creditar(valor_valido)
        except Exception:
            conta_origem._creditar(valor_valido)
            raise

        transacao = Transacao(
            tipo="Transferencia",
            valor=valor_valido,
            descricao=descricao,
        )
        self._repo.registrar_transacao(transacao)
        return transacao