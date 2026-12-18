from decimal import Decimal, InvalidOperation

from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.transacao import Transacao
from entidades.usuario import Usuario
from repositorios.sqlite import RepositorioSQLite
from utils import (
    validar_codigo_numerico,
    validar_cpf,
    validar_texto_obrigatorio,
    validar_valor_monetario,
)


class BancoServico:
    """Casos de uso bancários reaproveitáveis por API, web ou CLI."""

    def __init__(self, repo: RepositorioSQLite):
        self._repo = repo

    @staticmethod
    def converter_valor(bruto: str) -> Decimal:
        normalizado = str(bruto or "").strip().replace(",", ".")
        try:
            valor = Decimal(normalizado)
        except InvalidOperation as exc:
            raise ValueError("Digite um valor numérico válido (ex.: 100.00).") from exc
        return validar_valor_monetario(valor)

    def buscar_cliente(self, cpf: str) -> Cliente | None:
        cpf_limpo = validar_cpf(cpf.strip())
        return self._repo.buscar_cliente_por_cpf(cpf_limpo)

    def cadastrar_cliente(self, nome: str, cpf: str) -> Cliente:
        nome_limpo = validar_texto_obrigatorio(nome, "Nome do cliente")
        cpf_limpo = validar_cpf(cpf.strip())
        cliente = Cliente(nome=nome_limpo, cpf=cpf_limpo)
        self._repo.salvar_cliente(cliente)
        return cliente

    def criar_conta(self, cpf_cliente: str, numero: str, agencia: str, tipo: str) -> Conta:
        cpf_limpo = validar_cpf(cpf_cliente.strip())
        if self._repo.buscar_cliente_por_cpf(cpf_limpo) is None:
            raise ValueError("Cliente titular não encontrado. Cadastre o cliente primeiro.")

        num_limpo = validar_codigo_numerico(numero.strip(), "Número da conta", permitir_hifen=True)
        ag_limpa = validar_codigo_numerico(agencia.strip(), "Agência", permitir_hifen=False)
        tipo_limpo = validar_texto_obrigatorio(tipo, "Tipo de conta")

        conta = Conta(numero=num_limpo, agencia=ag_limpa, tipo=tipo_limpo)
        self._repo.salvar_conta(conta, cpf_cliente=cpf_limpo)
        return conta

    def alterar_status_conta(self, usuario: Usuario, numero: str, ativa: bool) -> Conta:
        if usuario.papel != "admin":
            raise PermissionError(
                "Apenas usuários com papel 'admin' podem ativar ou desativar contas."
            )
        num_limpo = validar_codigo_numerico(numero.strip(), "Número da conta", permitir_hifen=True)
        conta = self._repo.buscar_conta(num_limpo)
        if conta is None:
            raise KeyError("Conta não encontrada.")

        if ativa:
            conta.ativar()
        else:
            conta.desativar()

        self._repo.atualizar_conta(conta)
        return conta

    def movimentar(
        self,
        usuario: Usuario,
        numero_conta: str,
        tipo: str,
        valor_bruto: str,
        descricao: str | None = None,
        cpf_titular: str | None = None,
    ) -> tuple[Transacao, Conta | None]:
        num_limpo = validar_codigo_numerico(
            numero_conta.strip(), "Número da conta", permitir_hifen=True
        )
        tipo_norm = tipo.strip().capitalize()
        if tipo_norm not in ("Deposito", "Saque"):
            raise ValueError("Operação inválida. Use Deposito ou Saque.")

        valor = self.converter_valor(valor_bruto)
        desc_final = (descricao or "").strip() or tipo_norm
        cpf_aut = validar_cpf(cpf_titular.strip()) if cpf_titular else None

        transacao = self._repo.executar_movimentacao_atomica(
            usuario=usuario,
            numero_conta=num_limpo,
            tipo=tipo_norm,
            valor=valor,
            descricao=desc_final,
            cpf_titular_autorizado=cpf_aut,
        )
        return transacao, self._repo.buscar_conta(num_limpo)

    def transferir(
        self,
        usuario: Usuario,
        conta_origem: str,
        conta_destino: str,
        valor_bruto: str,
        descricao: str | None = None,
        cpf_titular: str | None = None,
    ) -> Transacao:
        orig_limpa = validar_codigo_numerico(
            conta_origem.strip(), "Conta de origem", permitir_hifen=True
        )
        dest_limpa = validar_codigo_numerico(
            conta_destino.strip(), "Conta de destino", permitir_hifen=True
        )
        valor = self.converter_valor(valor_bruto)
        desc_final = (descricao or "").strip() or "Transferência entre contas"
        cpf_aut = validar_cpf(cpf_titular.strip()) if cpf_titular else None

        return self._repo.executar_transferencia_atomica(
            usuario=usuario,
            conta_origem_num=orig_limpa,
            conta_destino_num=dest_limpa,
            valor=valor,
            descricao=desc_final,
            cpf_titular_autorizado=cpf_aut,
        )

    def listar_transacoes(self, tipo: str | None = None) -> tuple[Transacao, ...]:
        filtro = None if not tipo or tipo == "Todas" else tipo
        return self._repo.listar_transacoes(filtro)