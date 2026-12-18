from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.usuario import Usuario
from repositorios.sqlite import RepositorioSQLite


class ErroAutenticacao(PermissionError):
    """Falha de autenticação ou autorização no fluxo de acesso."""


class ServicoAcesso:
    """Coordena cadastro de usuários/clientes/contas e login com segurança."""

    def __init__(self, repo: RepositorioSQLite):
        self._repo = repo

    def registrar_usuario(self, username: str, senha: str, papel: str = "cliente") -> Usuario:
        return self._repo.cadastrar_usuario(username=username, senha=senha, papel=papel, ativo=True)

    def registrar_cliente_com_conta(
        self,
        nome: str,
        cpf: str,
        numero_conta: str,
        agencia: str = "0001",
        tipo_conta: str = "Corrente",
    ) -> tuple[Cliente, Conta]:
        cliente = Cliente(nome=nome, cpf=cpf)
        conta = Conta(numero=numero_conta, agencia=agencia, tipo=tipo_conta)
        self._repo.salvar_cliente(cliente)
        self._repo.salvar_conta(conta, cpf_cliente=cliente.cpf)
        return cliente, conta

    def login(self, username: str, senha: str) -> Usuario:
        usuario = self._repo.buscar_usuario(username)
        if usuario is None or not usuario.verificar_senha(senha):
            raise ErroAutenticacao("Usuário ou senha inválidos.")
        if not usuario.ativo:
            raise ErroAutenticacao("Usuário inativo. Contate o administrador.")
        return usuario