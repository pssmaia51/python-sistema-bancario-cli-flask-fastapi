from utils import validar_cpf, validar_texto_obrigatorio


class Cliente:
    """Representa um cliente bancário e as contas vinculadas a ele."""

    def __init__(self, nome: str, cpf: str):
        # Delega as validações de formato e obrigatoriedade para o módulo utils
        self._nome = validar_texto_obrigatorio(nome, "O nome do cliente")
        self._cpf = validar_cpf(cpf)

        # Lista interna para armazenar as contas do cliente
        self._contas = []

    @property
    def nome(self) -> str:
        """Retorna o nome do cliente."""
        return self._nome

    @property
    def cpf(self) -> str:
        """Retorna o CPF do cliente (apenas dígitos)."""
        return self._cpf

    @property
    def contas(self) -> tuple:
        """Retorna uma tupla com as contas para evitar alteração externa direta da lista."""
        return tuple(self._contas)

    def adicionar_conta(self, conta):
        """Associa uma nova conta ao cliente após validar tipo e duplicidade."""
        # Importação local evita importação circular caso 'conta' importe 'cliente' no futuro
        from entidades.conta import Conta

        # Garante que o objeto recebido seja realmente uma instância de Conta
        if not isinstance(conta, Conta):
            raise TypeError(
                "Não é permitido adicionar esse tipo de conta."
            )

        # Impede adicionar exatamente a mesma instância de conta duas vezes
        if conta in self._contas:
            raise ValueError(
                "Esta conta já está associada ao cliente."
            )

        # Impede duas contas diferentes com o mesmo número para este cliente
        for conta_existente in self._contas:
            if conta.numero == conta_existente.numero:
                raise ValueError(
                    "Já existe uma conta com este número para o cliente."
                )

        self._contas.append(conta)

    def __str__(self) -> str:
        """Retorna a representação legível do cliente."""
        return f"Cliente: {self.nome} (CPF: {self.cpf})"