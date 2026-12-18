import os
import sys
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, render_template, request, session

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

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "chave-estudos-sistema-bancario-dev")

CAMINHO_DB = RAIZ_PROJETO / "banco_estudos.db"
repo = RepositorioSQLite(CAMINHO_DB)
acesso = ServicoAcesso(repo)


def _usuario_atual() -> Usuario | None:
    username = session.get("usuario_username")
    if not username:
        return None
    usuario = repo.buscar_usuario(username)
    if usuario is None or not usuario.ativo:
        session.clear()
        return None
    return usuario


def exigir_login(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        usuario = _usuario_atual()
        if usuario is None:
            return jsonify({"erro": "Faça login para realizar esta ação."}), 401
        return fn(usuario, *args, **kwargs)

    return wrapper


def _parse_valor_decimal(bruto) -> Decimal:
    normalizado = str(bruto or "").strip().replace(",", ".")
    try:
        valor = Decimal(normalizado)
    except InvalidOperation as exc:
        raise ValueError("Digite um valor numérico válido (ex.: 100.00).") from exc
    return validar_valor_monetario(valor)


def _serializar_conta(conta: Conta, cpf_cliente: str | None = None) -> dict:
    return {
        "numero": conta.numero,
        "agencia": conta.agencia,
        "tipo": conta.tipo,
        "saldo": f"{conta.saldo:.2f}",
        "ativa": conta.ativa,
        "cpf_cliente": cpf_cliente,
    }


def _serializar_cliente(cliente: Cliente) -> dict:
    return {
        "nome": cliente.nome,
        "cpf": cliente.cpf,
        "contas": [_serializar_conta(c, cliente.cpf) for c in cliente.contas],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/sessao")
def status_sessao():
    usuario = _usuario_atual()
    if usuario is None:
        return jsonify({"autenticado": False, "usuario": None})
    return jsonify(
        {
            "autenticado": True,
            "usuario": {"username": usuario.username, "papel": usuario.papel},
        }
    )


@app.post("/api/auth/registro")
def registrar_usuario():
    dados = request.get_json(silent=True) or {}
    try:
        username = validar_texto_obrigatorio(
            str(dados.get("username", "")).strip().lower(), "Nome de usuário"
        )
        senha = validar_texto_obrigatorio(str(dados.get("senha", "")), "Senha")
        papel = str(dados.get("papel", "cliente")).strip().lower() or "cliente"
        if papel not in ("cliente", "admin"):
            raise ValueError("Papel inválido. Escolha 'cliente' ou 'admin'.")

        novo = acesso.registrar_usuario(username=username, senha=senha, papel=papel)
        return (
            jsonify(
                {
                    "mensagem": f"Usuário '{novo.username}' cadastrado com papel '{novo.papel}'.",
                    "usuario": {"username": novo.username, "papel": novo.papel},
                }
            ),
            201,
        )
    except (ValueError, TypeError, ErroAutenticacao) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/auth/login")
def login():
    dados = request.get_json(silent=True) or {}
    try:
        username = validar_texto_obrigatorio(
            str(dados.get("username", "")).strip().lower(), "Nome de usuário"
        )
        senha = validar_texto_obrigatorio(str(dados.get("senha", "")), "Senha")
        usuario = acesso.login(username=username, senha=senha)
        session["usuario_username"] = usuario.username
        return jsonify(
            {
                "mensagem": f"Login realizado como {usuario.username} ({usuario.papel}).",
                "usuario": {"username": usuario.username, "papel": usuario.papel},
            }
        )
    except (ValueError, TypeError, ErroAutenticacao) as erro:
        return jsonify({"erro": str(erro)}), 401


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"mensagem": "Logout efetuado."})


@app.get("/api/clientes/<cpf>")
@exigir_login
def buscar_cliente(usuario: Usuario, cpf: str):
    try:
        cpf_limpo = validar_cpf(cpf)
        cliente = repo.buscar_cliente_por_cpf(cpf_limpo)
        if cliente is None:
            return jsonify({"erro": "Cliente não encontrado."}), 404
        return jsonify({"cliente": _serializar_cliente(cliente)})
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/clientes")
@exigir_login
def cadastrar_cliente(usuario: Usuario):
    dados = request.get_json(silent=True) or {}
    try:
        nome = validar_texto_obrigatorio(str(dados.get("nome", "")), "Nome do cliente")
        cpf = validar_cpf(str(dados.get("cpf", "")).strip())
        cliente = Cliente(nome=nome, cpf=cpf)
        repo.salvar_cliente(cliente)
        return (
            jsonify(
                {
                    "mensagem": f"Cliente cadastrado: {cliente.nome} ({cliente.cpf}).",
                    "cliente": _serializar_cliente(cliente),
                }
            ),
            201,
        )
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/contas")
@exigir_login
def criar_conta(usuario: Usuario):
    dados = request.get_json(silent=True) or {}
    try:
        cpf_cliente = validar_cpf(str(dados.get("cpf_cliente", "")).strip())
        if repo.buscar_cliente_por_cpf(cpf_cliente) is None:
            raise ValueError("Cliente titular não encontrado. Cadastre o cliente primeiro.")

        numero = validar_codigo_numerico(
            str(dados.get("numero", "")).strip(), "Número da conta", permitir_hifen=True
        )
        agencia = validar_codigo_numerico(
            str(dados.get("agencia", "")).strip(), "Agência", permitir_hifen=False
        )
        tipo = validar_texto_obrigatorio(str(dados.get("tipo", "")), "Tipo de conta")

        conta = Conta(numero=numero, agencia=agencia, tipo=tipo)
        repo.salvar_conta(conta, cpf_cliente=cpf_cliente)
        cliente_atualizado = repo.buscar_cliente_por_cpf(cpf_cliente)
        return (
            jsonify(
                {
                    "mensagem": f"Conta {conta.numero} ({conta.tipo}) criada e vinculada!",
                    "conta": _serializar_conta(conta, cpf_cliente),
                    "cliente": _serializar_cliente(cliente_atualizado) if cliente_atualizado else None,
                }
            ),
            201,
        )
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/contas/<numero>/status")
@exigir_login
def alterar_status_conta(usuario: Usuario, numero: str):
    if usuario.papel != "admin":
        return jsonify(
            {"erro": "Apenas usuários com papel 'admin' podem ativar ou desativar contas."}
        ), 403

    dados = request.get_json(silent=True) or {}
    try:
        numero_limpo = validar_codigo_numerico(numero, "Número da conta", permitir_hifen=True)
        conta = repo.buscar_conta(numero_limpo)
        if conta is None:
            return jsonify({"erro": "Conta não encontrada."}), 404

        ativa = dados.get("ativa")
        if not isinstance(ativa, bool):
            raise ValueError("Informe 'ativa' como booleano (true ou false).")

        if ativa:
            conta.ativar()
        else:
            conta.desativar()

        repo.atualizar_conta(conta)
        cpf_dono = repo.obter_cpf_dono_conta(conta.numero)
        cliente_atualizado = repo.buscar_cliente_por_cpf(cpf_dono) if cpf_dono else None
        return jsonify(
            {
                "mensagem": f"Conta {conta.numero} {'ativada' if conta.ativa else 'desativada'}.",
                "conta": _serializar_conta(conta, cpf_dono),
                "cliente": _serializar_cliente(cliente_atualizado) if cliente_atualizado else None,
            }
        )
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/operacoes/movimentar")
@exigir_login
def movimentar_conta(usuario: Usuario):
    dados = request.get_json(silent=True) or {}
    try:
        numero_conta = validar_codigo_numerico(
            str(dados.get("numero_conta", "")).strip(), "Número da conta", permitir_hifen=True
        )
        tipo = str(dados.get("tipo", "")).strip().capitalize()
        if tipo not in ("Deposito", "Saque"):
            raise ValueError("Operação inválida. Use Deposito ou Saque.")

        valor = _parse_valor_decimal(dados.get("valor"))
        descricao = str(dados.get("descricao") or tipo).strip()
        cpf_titular = (
            validar_cpf(str(dados.get("cpf_titular", "")).strip())
            if dados.get("cpf_titular")
            else None
        )

        transacao = repo.executar_movimentacao_atomica(
            usuario=usuario,
            numero_conta=numero_conta,
            tipo=tipo,
            valor=valor,
            descricao=descricao,
            cpf_titular_autorizado=cpf_titular,
        )
        conta_atual = repo.buscar_conta(numero_conta)
        cpf_dono = repo.obter_cpf_dono_conta(numero_conta)
        cliente_atual = repo.buscar_cliente_por_cpf(cpf_dono) if cpf_dono else None

        return jsonify(
            {
                "mensagem": f"{transacao.tipo} de R$ {transacao.valor:.2f} realizado na conta {numero_conta}.",
                "transacao": {
                    "tipo": transacao.tipo,
                    "valor": f"{transacao.valor:.2f}",
                    "descricao": transacao.descricao,
                    "data": transacao.data.strftime("%d/%m/%Y %H:%M:%S"),
                },
                "conta": _serializar_conta(conta_atual, cpf_dono) if conta_atual else None,
                "cliente": _serializar_cliente(cliente_atual) if cliente_atual else None,
            }
        )
    except PermissionError as erro:
        return jsonify({"erro": str(erro)}), 403
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.post("/api/operacoes/transferir")
@exigir_login
def transferir_contas(usuario: Usuario):
    dados = request.get_json(silent=True) or {}
    try:
        conta_origem = validar_codigo_numerico(
            str(dados.get("conta_origem", "")).strip(), "Conta de origem", permitir_hifen=True
        )
        conta_destino = validar_codigo_numerico(
            str(dados.get("conta_destino", "")).strip(), "Conta de destino", permitir_hifen=True
        )
        valor = _parse_valor_decimal(dados.get("valor"))
        descricao = str(dados.get("descricao") or "Transferência entre contas").strip()
        cpf_titular = (
            validar_cpf(str(dados.get("cpf_titular", "")).strip())
            if dados.get("cpf_titular")
            else None
        )

        transacao = repo.executar_transferencia_atomica(
            usuario=usuario,
            conta_origem_num=conta_origem,
            conta_destino_num=conta_destino,
            valor=valor,
            descricao=descricao,
            cpf_titular_autorizado=cpf_titular,
        )
        cpf_dono_origem = repo.obter_cpf_dono_conta(conta_origem)
        cliente_atual = (
            repo.buscar_cliente_por_cpf(cpf_dono_origem) if cpf_dono_origem else None
        )

        return jsonify(
            {
                "mensagem": (
                    f"Transferência de R$ {transacao.valor:.2f} da conta "
                    f"{conta_origem} para {conta_destino} concluída."
                ),
                "transacao": {
                    "tipo": transacao.tipo,
                    "valor": f"{transacao.valor:.2f}",
                    "descricao": transacao.descricao,
                    "data": transacao.data.strftime("%d/%m/%Y %H:%M:%S"),
                },
                "cliente": _serializar_cliente(cliente_atual) if cliente_atual else None,
            }
        )
    except PermissionError as erro:
        return jsonify({"erro": str(erro)}), 403
    except (ValueError, TypeError) as erro:
        return jsonify({"erro": str(erro)}), 400


@app.get("/api/transacoes")
@exigir_login
def listar_transacoes(usuario: Usuario):
    tipo = request.args.get("tipo")
    tipo_filtro = None if not tipo or tipo == "Todas" else tipo
    txs = repo.listar_transacoes(tipo_filtro)
    return jsonify(
        {
            "transacoes": [
                {
                    "tipo": t.tipo,
                    "valor": f"{t.valor:.2f}",
                    "descricao": t.descricao,
                    "data": t.data.strftime("%d/%m/%Y %H:%M:%S"),
                }
                for t in txs
            ]
        }
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)