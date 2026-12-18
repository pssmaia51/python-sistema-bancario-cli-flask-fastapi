import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Garante que a raiz do projeto esteja no sys.path ao rodar via PowerShell
RAIZ_PROJETO = Path(__file__).resolve().parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from entidades.cliente import Cliente
from entidades.conta import Conta
from operacoes.operacao import Operacao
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


def selecionar_conta(cliente: Cliente, rotulo: str = "conta") -> Conta:
    """Lista as contas do cliente e permite escolher uma pelo índice ou número."""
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


def exibir_menu() -> None:
    """Exibe as opções disponíveis no terminal."""
    print("\n" + "=" * 48)
    print("           SISTEMA BANCÁRIO - MENU CLI")
    print("=" * 48)
    print("[1] Cadastrar cliente")
    print("[2] Criar e vincular conta ao cliente")
    print("[3] Depositar")
    print("[4] Sacar")
    print("[5] Transferir entre contas")
    print("[6] Ver extrato e saldo")
    print("[7] Filtrar transações por tipo")
    print("[8] Ativar / Desativar conta")
    print("[9] Listar clientes e contas")
    print("[0] Sair")
    print("=" * 48)


def main() -> None:
    """Loop principal do menu no terminal."""
    clientes: list[Cliente] = []
    operacao = Operacao()
    cliente_atual: Cliente | None = None

    while True:
        exibir_menu()
        if cliente_atual:
            print(f"Cliente ativo: {cliente_atual.nome} (CPF: {cliente_atual.cpf})")
        else:
            print("Cliente ativo: Nenhum")

        opcao = input("Escolha uma opção: ").strip()

        try:
            if opcao == "0":
                print("Encerrando o sistema. Até mais!")
                break

            elif opcao == "1":
                nome = ler_texto_obrigatorio("Nome do cliente: ", "Nome do cliente")
                cpf = ler_cpf_valido("CPF (apenas 11 números): ")
                novo_cliente = Cliente(nome=nome, cpf=cpf)
                clientes.append(novo_cliente)
                cliente_atual = novo_cliente
                print(f"Cliente cadastrado e selecionado: {novo_cliente}")

            elif opcao == "2":
                if not clientes:
                    raise ValueError("Cadastre um cliente primeiro (opção 1).")

                if len(clientes) > 1:
                    print("\nClientes disponíveis:")
                    for i, c in enumerate(clientes, start=1):
                        print(f"  [{i}] {c}")
                    idx_c = input("Escolha o cliente (Enter para manter o atual): ").strip()
                    if idx_c:
                        if not idx_c.isdigit() or not (1 <= int(idx_c) <= len(clientes)):
                            raise ValueError("Seleção de cliente inválida.")
                        cliente_atual = clientes[int(idx_c) - 1]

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
                cliente_atual.adicionar_conta(conta)
                print(f"Conta criada e vinculada com sucesso: {conta}")

            elif opcao == "3":
                if cliente_atual is None:
                    raise ValueError("Selecione ou cadastre um cliente primeiro.")
                conta = selecionar_conta(cliente_atual, "depósito")
                valor = ler_valor_monetario_valido("Valor do depósito (R$): ")
                descricao = input("Descrição (Enter para padrão): ").strip()

                if descricao:
                    t = operacao.depositar(conta, valor, descricao=descricao)
                else:
                    t = operacao.depositar(conta, valor)

                print(
                    f"{t.tipo} de: R$ {t.valor:.2f} realizado com sucesso em "
                    f"{t.data:%d/%m/%Y às %H:%M} | Saldo: R$ {conta.saldo:.2f}"
                )

            elif opcao == "4":
                if cliente_atual is None:
                    raise ValueError("Selecione ou cadastre um cliente primeiro.")
                conta = selecionar_conta(cliente_atual, "saque")
                valor = ler_valor_monetario_valido("Valor do saque (R$): ")
                descricao = input("Descrição (Enter para padrão): ").strip()

                if descricao:
                    t = operacao.sacar(conta, valor, descricao=descricao)
                else:
                    t = operacao.sacar(conta, valor)

                print(
                    f"{t.tipo} de: R$ {t.valor:.2f} realizado com sucesso em "
                    f"{t.data:%d/%m/%Y às %H:%M} | Saldo: R$ {conta.saldo:.2f}"
                )

            elif opcao == "5":
                if cliente_atual is None:
                    raise ValueError("Selecione ou cadastre um cliente primeiro.")
                if len(cliente_atual.contas) < 2:
                    raise ValueError("É preciso ter ao menos 2 contas para transferir.")

                conta_origem = selecionar_conta(cliente_atual, "origem")
                conta_destino = selecionar_conta(cliente_atual, "destino")
                valor = ler_valor_monetario_valido("Valor da transferência (R$): ")
                descricao = input("Descrição (Enter para padrão): ").strip()

                if descricao:
                    t = operacao.transferir(
                        conta_origem, conta_destino, valor, descricao=descricao
                    )
                else:
                    t = operacao.transferir(conta_origem, conta_destino, valor)

                print(
                    f"{t.tipo} de: R$ {t.valor:.2f} realizado com sucesso em "
                    f"{t.data:%d/%m/%Y às %H:%M}"
                )
                print(f"Saldo Origem ({conta_origem.numero}): R$ {conta_origem.saldo:.2f}")
                print(f"Saldo Destino ({conta_destino.numero}): R$ {conta_destino.saldo:.2f}")

            elif opcao == "6":
                conta = None
                if cliente_atual and cliente_atual.contas:
                    ver_conta = input("Informar conta para ver saldo? (s/N): ").strip().lower()
                    if ver_conta == "s":
                        conta = selecionar_conta(cliente_atual, "extrato")
                print("\n" + operacao.extrato(conta))

            elif opcao == "7":
                tipo_filtro = ler_texto_obrigatorio(
                    "Tipo (Deposito, Saque ou Transferencia): ", "Tipo de filtro"
                )
                encontradas = operacao.filtrar_transacoes(tipo_filtro)
                if not encontradas:
                    print("Nenhuma transação encontrada para esse tipo.")
                else:
                    print(f"\nTransações do tipo '{tipo_filtro.capitalize()}':")
                    for item in encontradas:
                        print(f"  - {item}")

            elif opcao == "8":
                if cliente_atual is None:
                    raise ValueError("Selecione ou cadastre um cliente primeiro.")
                conta = selecionar_conta(cliente_atual, "alterar estado")
                acao = input("Digite [A] para ativar ou [D] para desativar: ").strip().upper()
                if acao == "A":
                    conta.ativar()
                    print(f"Conta {conta.numero} ativada.")
                elif acao == "D":
                    conta.desativar()
                    print(f"Conta {conta.numero} desativada.")
                else:
                    raise ValueError("Opção inválida. Use 'A' ou 'D'.")

            elif opcao == "9":
                if not clientes:
                    print("Nenhum cliente cadastrado.")
                else:
                    for idx, cli in enumerate(clientes, start=1):
                        print(f"\n[{idx}] {cli}")
                        if not cli.contas:
                            print("    Sem contas vinculadas.")
                        for c in cli.contas:
                            print(f"    -> {c}")

            else:
                print("Opção inválida. Escolha um número do menu.")

        except (ValueError, TypeError) as erro:
            print(f"\n[Erro de validação] {erro}")
        except KeyboardInterrupt:
            print("\nInterrupção detectada. Saindo do menu...")
            break
        except Exception as erro:
            print(f"\n[Erro inesperado] {type(erro).__name__}: {erro}")


if __name__ == "__main__":
    main()