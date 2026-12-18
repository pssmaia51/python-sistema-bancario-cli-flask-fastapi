import getpass
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.usuario import Usuario
from operacoes.autenticacao import ErroAutenticacao, ServicoAcesso
from repositorios.sqlite import RepositorioSQLite
from utils import (
    validar_codigo_numerico,
    validar_cpf,
    validar_texto_obrigatorio,
    validar_valor_monetario,
)


def ler_texto_obrigatorio(mensagem: str, nome_campo: str) -> str:
    """Solicita um texto até ser válido no momento da digitação."""
    while True:
        valor = input(mensagem)
        try:
            return validar_texto_obrigatorio(valor, nome_campo)
        except (ValueError, TypeError) as erro:
            print(f"  -> {erro} Tente novamente.")


def ler_username_valido(mensagem: str = "Nome de usuário: ") -> str:
    """Lê, normaliza em minúsculas e valida o username (sem espaços)."""
    while True:
        bruto = input(mensagem).strip().lower()
        if not bruto:
            print("  -> O username é obrigatório. Tente novamente.")
            continue
        if not re.fullmatch(r"[a-z0-9._-]{3,30}", bruto):
            print(
                "  -> Use de 3 a 30 caracteres (letras, números, '.', '_' ou '-'), sem espaços."
            )
            continue
        return bruto


def ler_papel_valido(
    mensagem: str = "Papel [cliente / admin] (padrão: cliente): ",
) -> str:
    """Lê e valida o papel do usuário no cadastro."""
    while True:
        bruto = input(mensagem).strip().lower()
        if bruto == "":
            return "cliente"
        if bruto in ("cliente", "admin"):
            return bruto
        print("  -> Papel inválido. Escolha 'cliente' ou 'admin'.")


def ler_senha_oculta(mensagem: str = "Senha: ") -> str:
    """Lê a senha ocultando os caracteres digitados no terminal."""
    while True:
        senha = getpass.getpass(mensagem)
        if not senha or not senha.strip():
            print("  -> A senha não pode ficar em branco. Tente novamente.")
            continue
        return senha


def ler_codigo_numerico(
    mensagem: str, nome_campo: str, permitir_hifen: bool = False
) -> str:
    """Solicita um código numérico até ser válido na hora da digitação."""
    while True:
        valor = input(mensagem).strip()
        try:
            return validar_codigo_numerico(
                valor, nome_campo, permitir_hifen=permitir_hifen
            )
        except (ValueError, TypeError) as erro:
            print(f"  -> {erro} Tente novamente.")


def ler_cpf_valido(mensagem: str = "CPF (apenas 11 números): ") -> str:
    """Solicita um CPF até ser válido no momento da digitação."""
    while True:
        cpf = input(mensagem).strip()
        try:
            return validar_cpf(cpf)
        except (ValueError, TypeError) as erro:
            print(f"  -> {erro} Tente novamente.")


def ler_valor_monetario_valido(mensagem: str) -> Decimal:
    """Lê e valida um valor monetário Decimal positivo na hora da digitação."""
    while True:
        bruto = input(mensagem).strip().replace(",", ".")
        try:
            valor = Decimal(bruto)
            return validar_valor_monetario(valor)
        except InvalidOperation:
            print("  -> Digite um número válido (ex.: 100.00). Tente novamente.")
        except (ValueError, TypeError) as erro:
            print(f"  -> {erro} Tente novamente.")


def selecionar_conta_do_cliente(
    repo: RepositorioSQLite, cpf_cliente: str, rotulo: str = "conta"
) -> Conta:
    """Lista as contas persistidas do cliente e permite escolher uma."""
    cliente = repo.buscar_cliente_por_cpf(cpf_cliente)
    if cliente is None:
        raise ValueError("Cliente não encontrado no banco.")
    contas = cliente.contas
    if not contas:
        raise ValueError("O cliente ainda não possui contas cadastradas.")

    print(f"\nContas de {cliente.nome} ({rotulo}):")
    for idx, conta in enumerate(contas, start=1):
        print(f"  [{idx}] {conta}")

    escolha = input("Digite o número da conta (ou o índice da lista): ").strip()
    if escolha.isdigit():
        indice = int(escolha) - 1
        if 0 <= indice < len(contas):
            return contas[indice]

    for conta in contas:
        if conta.numero == escolha:
            return conta

    raise ValueError("Conta não encontrada para este cliente.")


def exibir_menu_deslogado() -> None:
    print("\n" + "=" * 48)
    print("        SISTEMA BANCÁRIO - ACESSO (CLI)")
    print("=" * 48)
    print("[1] Cadastrar usuário (cliente ou admin)")
    print("[2] Fazer login")
    print("[0] Sair")
    print("=" * 48)


def exibir_menu_logado(usuario: Usuario) -> None:
    print("\n" + "=" * 48)
    print(f"   MENU BANCÁRIO | Usuário: {usuario.username} [{usuario.papel}]")
    print("=" * 48)
    print("[1] Cadastrar cliente")
    print("[2] Criar e vincular conta ao cliente")
    print("[3] Depositar")
    print("[4] Sacar")
    print("[5] Transferir entre contas")
    print("[6] Consultar saldo da conta")
    print("[7] Listar transações")
    print("[8] Ativar / Desativar conta")
    print("[9] Buscar cliente e contas por CPF")
    print("[L] Logout (trocar de usuário)")
    print("[0] Sair")
    print("=" * 48)


def main() -> None:
    """Loop principal do menu no terminal conectado ao SQLite."""
    caminho_db = RAIZ_PROJETO / "banco_estudos.db"
    repo = RepositorioSQLite(caminho_db)
    acesso = ServicoAcesso(repo)

    usuario_logado: Usuario | None = None
    cpf_titular_ativo: str | None = None

    while True:
        try:
            if usuario_logado is None:
                exibir_menu_deslogado()
                opcao = input("Escolha uma opção: ").strip()

                if opcao == "0":
                    print("Encerrando o sistema. Até mais!")
                    break

                elif opcao == "1":
                    username = ler_username_valido("Nome de usuário: ")
                    senha = ler_senha_oculta("Senha: ")
                    papel_in = ler_papel_valido()
                    novo_user = acesso.registrar_usuario(
                        username=username, senha=senha, papel=papel_in
                    )
                    print(
                        f"Usuário '{novo_user.username}' cadastrado com papel '{novo_user.papel}'."
                    )

                elif opcao == "2":
                    username = ler_username_valido("Nome de usuário: ")
                    senha = ler_senha_oculta("Senha: ")
                    usuario_logado = acesso.login(username=username, senha=senha)
                    cpf_titular_ativo = None
                    if usuario_logado.papel == "cliente":
                        resp = (
                            input(
                                "Deseja já informar o CPF do titular para suas contas? (s/N): "
                            )
                            .strip()
                            .lower()
                        )
                        if resp == "s":
                            cpf_titular_ativo = ler_cpf_valido()
                    print(
                        f"Login realizado! Bem-vindo, {usuario_logado.username} ({usuario_logado.papel})."
                    )

                else:
                    print("Opção inválida. Escolha um número do menu.")

            else:
                exibir_menu_logado(usuario_logado)
                if usuario_logado.papel == "cliente":
                    print(f"CPF titular ativo: {cpf_titular_ativo or 'Não definido'}")

                opcao = input("Escolha uma opção: ").strip().upper()

                if opcao == "0":
                    print("Encerrando o sistema. Até mais!")
                    break

                elif opcao == "L":
                    usuario_logado = None
                    cpf_titular_ativo = None
                    print("Logout efetuado.")

                elif opcao == "1":
                    nome = ler_texto_obrigatorio("Nome do cliente: ", "Nome do cliente")
                    cpf = ler_cpf_valido("CPF (apenas 11 números): ")
                    novo_cliente = Cliente(nome=nome, cpf=cpf)
                    repo.salvar_cliente(novo_cliente)
                    if usuario_logado.papel == "cliente" and not cpf_titular_ativo:
                        cpf_titular_ativo = novo_cliente.cpf
                    print(f"Cliente cadastrado no banco: {novo_cliente}")

                elif opcao == "2":
                    cpf_alvo = ler_cpf_valido("CPF do cliente titular: ")
                    if repo.buscar_cliente_por_cpf(cpf_alvo) is None:
                        raise ValueError(
                            "Cliente não encontrado. Cadastre o cliente primeiro."
                        )

                    numero = ler_codigo_numerico(
                        "Número da conta (ex.: 1001-0): ",
                        "O número da conta",
                        permitir_hifen=True,
                    )
                    agencia = ler_codigo_numerico(
                        "Agência (ex.: 0001): ",
                        "A agência",
                        permitir_hifen=False,
                    )
                    tipo = ler_texto_obrigatorio(
                        "Tipo (Corrente ou Poupança): ",
                        "O tipo da conta",
                    )

                    conta = Conta(numero=numero, agencia=agencia, tipo=tipo)
                    repo.salvar_conta(conta, cpf_cliente=cpf_alvo)
                    print(f"Conta criada e salva no banco: {conta}")

                elif opcao in ("3", "4"):
                    tipo_op = "Deposito" if opcao == "3" else "Saque"
                    cpf_uso = cpf_titular_ativo
                    if usuario_logado.papel == "cliente":
                        if not cpf_uso:
                            cpf_uso = ler_cpf_valido("Seu CPF de titular: ")
                            cpf_titular_ativo = cpf_uso
                        conta = selecionar_conta_do_cliente(repo, cpf_uso, tipo_op.lower())
                        num_conta = conta.numero
                    else:
                        num_conta = ler_codigo_numerico(
                            "Número da conta alvo: ",
                            "O número da conta",
                            permitir_hifen=True,
                        )

                    valor = ler_valor_monetario_valido(
                        f"Valor do {tipo_op.lower()} (R$): "
                    )
                    descricao = (
                        input("Descrição (Enter para padrão): ").strip() or tipo_op
                    )

                    t = repo.executar_movimentacao_atomica(
                        usuario=usuario_logado,
                        numero_conta=num_conta,
                        tipo=tipo_op,
                        valor=valor,
                        descricao=descricao,
                        cpf_titular_autorizado=cpf_uso,
                    )
                    conta_atualizada = repo.buscar_conta(num_conta)
                    saldo_txt = (
                        f"R$ {conta_atualizada.saldo:.2f}"
                        if conta_atualizada
                        else "indisponível"
                    )
                    print(
                        f"{t.tipo} de R$ {t.valor:.2f} realizado em "
                        f"{t.data:%d/%m/%Y às %H:%M} | Saldo: {saldo_txt}"
                    )

                elif opcao == "5":
                    cpf_uso = cpf_titular_ativo
                    if usuario_logado.papel == "cliente":
                        if not cpf_uso:
                            cpf_uso = ler_cpf_valido("Seu CPF de titular: ")
                            cpf_titular_ativo = cpf_uso
                        conta_origem = selecionar_conta_do_cliente(repo, cpf_uso, "origem")
                        num_origem = conta_origem.numero
                    else:
                        num_origem = ler_codigo_numerico(
                            "Número da conta de origem: ",
                            "A conta de origem",
                            permitir_hifen=True,
                        )

                    num_destino = ler_codigo_numerico(
                        "Número da conta de destino: ",
                        "A conta de destino",
                        permitir_hifen=True,
                    )
                    valor = ler_valor_monetario_valido("Valor da transferência (R$): ")
                    descricao = (
                        input("Descrição (Enter para padrão): ").strip()
                        or "Transferência"
                    )

                    t = repo.executar_transferencia_atomica(
                        usuario=usuario_logado,
                        conta_origem_num=num_origem,
                        conta_destino_num=num_destino,
                        valor=valor,
                        descricao=descricao,
                        cpf_titular_autorizado=cpf_uso,
                    )
                    c_orig = repo.buscar_conta(num_origem)
                    c_dest = repo.buscar_conta(num_destino)
                    print(
                        f"{t.tipo} de R$ {t.valor:.2f} realizada em "
                        f"{t.data:%d/%m/%Y às %H:%M}"
                    )
                    if c_orig:
                        print(f"Saldo Origem ({c_orig.numero}): R$ {c_orig.saldo:.2f}")
                    if c_dest:
                        print(f"Saldo Destino ({c_dest.numero}): R$ {c_dest.saldo:.2f}")

                elif opcao == "6":
                    num_conta = ler_codigo_numerico(
                        "Número da conta: ",
                        "O número da conta",
                        permitir_hifen=True,
                    )
                    conta = repo.buscar_conta(num_conta)
                    if conta is None:
                        print("Conta não encontrada.")
                    else:
                        print(
                            f"Conta {conta.numero} | Agência: {conta.agencia} | "
                            f"Tipo: {conta.tipo} | Ativa: {conta.ativa} | Saldo: R$ {conta.saldo:.2f}"
                        )

                elif opcao == "7":
                    filtro = (
                        input(
                            "Filtrar por tipo [Deposito / Saque / Transferencia] ou Enter p/ todas: "
                        ).strip()
                        or None
                    )
                    txs = repo.listar_transacoes(filtro)
                    if not txs:
                        print("Nenhuma transação encontrada.")
                    else:
                        for item in txs:
                            print(f"  - {item}")

                elif opcao == "8":
                    if usuario_logado.papel != "admin":
                        raise PermissionError(
                            "Apenas usuários com papel 'admin' podem ativar ou desativar contas."
                        )
                    num_conta = ler_codigo_numerico(
                        "Número da conta: ",
                        "O número da conta",
                        permitir_hifen=True,
                    )
                    conta = repo.buscar_conta(num_conta)
                    if conta is None:
                        raise ValueError("Conta não encontrada.")
                    acao = (
                        input("Digite [A] para ativar ou [D] para desativar: ")
                        .strip()
                        .upper()
                    )
                    if acao == "A":
                        conta.ativar()
                    elif acao == "D":
                        conta.desativar()
                    else:
                        raise ValueError("Opção inválida. Use 'A' ou 'D'.")
                    repo.atualizar_conta(conta)
                    print(f"Conta {conta.numero} atualizada (ativa={conta.ativa}).")

                elif opcao == "9":
                    cpf_busca = ler_cpf_valido("CPF do cliente: ")
                    cli = repo.buscar_cliente_por_cpf(cpf_busca)
                    if cli is None:
                        print("Cliente não encontrado.")
                    else:
                        print(f"\n{cli}")
                        if not cli.contas:
                            print("  Sem contas vinculadas.")
                        for c in cli.contas:
                            print(f"  -> {c}")

                else:
                    print("Opção inválida. Escolha uma opção do menu.")

        except (ValueError, TypeError, PermissionError, ErroAutenticacao) as erro:
            print(f"\n[Aviso] {erro}")
        except KeyboardInterrupt:
            print("\nInterrupção detectada. Saindo do menu...")
            break
        except Exception as erro:
            print(f"\n[Erro inesperado] {type(erro).__name__}: {erro}")


if __name__ == "__main__":
    main()