from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.transacao import Transacao
from entidades.usuario import Usuario


class RepositorioMemoria:
    """Repositório em memória para testes antes da persistência em SQLite."""

    def __init__(self):
        self._usuarios: dict[str, Usuario] = {}
        self._clientes: dict[str, Cliente] = {}
        self._contas: dict[str, Conta] = {}
        self._donos_conta: dict[str, str | None] = {}
        self._transacoes: list[Transacao] = []

    # --- Usuários ---
    def salvar_usuario(self, usuario: Usuario) -> None:
        if usuario.username in self._usuarios:
            raise ValueError("Já existe um usuário com este username.")
        self._usuarios[usuario.username] = usuario

    def buscar_usuario(self, username: str) -> Usuario | None:
        return self._usuarios.get(username.strip().lower())

    def autenticar(self, username: str, senha: str) -> Usuario | None:
        usuario = self.buscar_usuario(username)
        if usuario and usuario.verificar_senha(senha):
            return usuario
        return None

    # --- Clientes ---
    def salvar_cliente(self, cliente: Cliente) -> None:
        if cliente.cpf in self._clientes:
            raise ValueError("Já existe um cliente cadastrado com este CPF.")
        self._clientes[cliente.cpf] = cliente

    def buscar_cliente_por_cpf(self, cpf: str) -> Cliente | None:
        return self._clientes.get(cpf)

    def listar_clientes(self) -> tuple[Cliente, ...]:
        return tuple(self._clientes.values())

    # --- Contas ---
    def salvar_conta(self, conta: Conta, cpf_cliente: str | None = None) -> None:
        if conta.numero in self._contas:
            raise ValueError("Já existe uma conta com este número.")

        if cpf_cliente is not None:
            cliente = self.buscar_cliente_por_cpf(cpf_cliente)
            if cliente is None:
                raise ValueError("Cliente não encontrado para vincular a conta.")
            cliente.adicionar_conta(conta)

        self._contas[conta.numero] = conta
        self._donos_conta[conta.numero] = cpf_cliente

    def buscar_conta(self, numero: str) -> Conta | None:
        return self._contas.get(numero)

    def obter_cpf_dono_conta(self, numero_conta: str) -> str | None:
        return self._donos_conta.get(numero_conta)

    def listar_contas(self, cpf_cliente: str | None = None) -> tuple[Conta, ...]:
        if cpf_cliente is None:
            return tuple(self._contas.values())
        return tuple(
            conta
            for numero, conta in self._contas.items()
            if self._donos_conta.get(numero) == cpf_cliente
        )

    # --- Transações ---
    def registrar_transacao(self, transacao: Transacao) -> None:
        self._transacoes.append(transacao)

    def listar_transacoes(self, tipo: str | None = None) -> tuple[Transacao, ...]:
        if tipo is None:
            return tuple(self._transacoes)
        tipo_padrao = tipo.strip().capitalize()
        return tuple(t for t in self._transacoes if t.tipo == tipo_padrao)