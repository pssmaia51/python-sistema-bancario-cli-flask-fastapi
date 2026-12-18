import secrets
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import HTMLResponse

RAIZ_PROJETO = Path(__file__).resolve().parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.usuario import Usuario
from operacoes.autenticacao import ErroAutenticacao, ServicoAcesso
from repositorios.sqlite import RepositorioSQLite
from schemas.api_schemas import (
    ClienteCreateRequest,
    ClienteResponse,
    ContaCreateRequest,
    ContaResponse,
    LoginRequest,
    MovimentacaoRequest,
    RegistroUsuarioRequest,
    StatusContaRequest,
    TransacaoResponse,
    TransferenciaRequest,
    UsuarioResponse,
)
from servicos.banco_servico import BancoServico
from utils import validar_codigo_numerico, validar_cpf, validar_texto_obrigatorio

CAMINHO_DB = RAIZ_PROJETO / "banco_estudos.db"
repo = RepositorioSQLite(CAMINHO_DB)
acesso = ServicoAcesso(repo)
servico = BancoServico(repo)

# Mapa simples de sessões ativas em memória para a API: token -> username
SESSOES_API: dict[str, str] = {}

app = FastAPI(
    title="Sistema Bancário API",
    version="1.0.0",
    description="Camada de API REST sobre o repositório SQLite (banco_estudos.db).",
)


def _extrair_token(
    authorization: str | None = Header(default=None),
    x_api_token: str | None = Header(default=None),
) -> str | None:
    if x_api_token and x_api_token.strip():
        return x_api_token.strip()
    if authorization:
        partes = authorization.strip().split(" ", 1)
        if len(partes) == 2 and partes[0].lower() == "bearer":
            return partes[1].strip()
        return authorization.strip()
    return None


def obter_usuario_atual(token: str | None = Depends(_extrair_token)) -> Usuario:
    if not token or token not in SESSOES_API:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ausente ou inválido. Faça login em /api/v1/auth/login.",
        )
    username = SESSOES_API[token]
    usuario = repo.buscar_usuario(username)
    if usuario is None or not usuario.ativo:
        SESSOES_API.pop(token, None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão expirada ou usuário inativo.",
        )
    return usuario


def _serializar_conta(conta: Conta, cpf_cliente: str | None = None) -> ContaResponse:
    return ContaResponse(
        numero=conta.numero,
        agencia=conta.agencia,
        tipo=conta.tipo,
        saldo=f"{conta.saldo:.2f}",
        ativa=conta.ativa,
        cpf_cliente=cpf_cliente,
    )


def _serializar_cliente(cliente: Cliente) -> ClienteResponse:
    return ClienteResponse(
        nome=cliente.nome,
        cpf=cliente.cpf,
        contas=[_serializar_conta(c, cliente.cpf) for c in cliente.contas],
    )


@app.get("/")
def raiz():
    return {
        "servico": "Sistema Bancário API",
        "versao": "1.0.0",
        "docs": "/docs",
        "painel": "/painel",
    }


@app.get("/painel", response_class=HTMLResponse)
def painel_api():
    caminho_html = RAIZ_PROJETO / "templates" / "api_painel.html"
    if not caminho_html.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Arquivo templates/api_painel.html não encontrado.",
        )
    return caminho_html.read_text(encoding="utf-8")


@app.post(
    "/api/v1/auth/registro",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def registrar_usuario(payload: RegistroUsuarioRequest):
    try:
        username = validar_texto_obrigatorio(
            payload.username.strip().lower(), "Nome de usuário"
        )
        senha = validar_texto_obrigatorio(payload.senha, "Senha")
        novo = acesso.registrar_usuario(
            username=username, senha=senha, papel=payload.papel
        )
        return UsuarioResponse(username=novo.username, papel=novo.papel)
    except (ValueError, TypeError, ErroAutenticacao) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest):
    try:
        username = validar_texto_obrigatorio(
            payload.username.strip().lower(), "Nome de usuário"
        )
        senha = validar_texto_obrigatorio(payload.senha, "Senha")
        usuario = acesso.login(username=username, senha=senha)
        token = secrets.token_urlsafe(24)
        SESSOES_API[token] = usuario.username
        return {
            "mensagem": f"Login realizado como {usuario.username} ({usuario.papel}).",
            "token": token,
            "usuario": {"username": usuario.username, "papel": usuario.papel},
        }
    except (ValueError, TypeError, ErroAutenticacao) as erro:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(erro)
        ) from erro


@app.post("/api/v1/auth/logout")
def logout(token: str | None = Depends(_extrair_token)):
    if token and token in SESSOES_API:
        SESSOES_API.pop(token, None)
    return {"mensagem": "Logout efetuado na API."}


@app.get("/api/v1/clientes/{cpf}", response_model=ClienteResponse)
def buscar_cliente(cpf: str, _usuario: Usuario = Depends(obter_usuario_atual)):
    try:
        cliente = servico.buscar_cliente(cpf)
        if cliente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Cliente não encontrado."
            )
        return _serializar_cliente(cliente)
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.post(
    "/api/v1/clientes",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED,
)
def cadastrar_cliente(
    payload: ClienteCreateRequest, _usuario: Usuario = Depends(obter_usuario_atual)
):
    try:
        cliente = servico.cadastrar_cliente(nome=payload.nome, cpf=payload.cpf)
        cliente_completo = repo.buscar_cliente_por_cpf(cliente.cpf) or cliente
        return _serializar_cliente(cliente_completo)
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.post(
    "/api/v1/contas",
    response_model=ContaResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_conta(
    payload: ContaCreateRequest, _usuario: Usuario = Depends(obter_usuario_atual)
):
    try:
        conta = servico.criar_conta(
            cpf_cliente=payload.cpf_cliente,
            numero=payload.numero,
            agencia=payload.agencia,
            tipo=payload.tipo,
        )
        return _serializar_conta(
            conta, cpf_cliente=validar_cpf(payload.cpf_cliente.strip())
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.patch("/api/v1/contas/{numero}/status", response_model=ContaResponse)
def alterar_status_conta(
    numero: str,
    payload: StatusContaRequest,
    usuario: Usuario = Depends(obter_usuario_atual),
):
    try:
        conta = servico.alterar_status_conta(
            usuario=usuario, numero=numero, ativa=payload.ativa
        )
        cpf_dono = repo.obter_cpf_dono_conta(conta.numero)
        return _serializar_conta(conta, cpf_cliente=cpf_dono)
    except PermissionError as erro:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(erro)
        ) from erro
    except KeyError as erro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(erro)
        ) from erro
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.post("/api/v1/operacoes/movimentar")
def movimentar_conta(
    payload: MovimentacaoRequest, usuario: Usuario = Depends(obter_usuario_atual)
):
    try:
        transacao, conta_atual = servico.movimentar(
            usuario=usuario,
            numero_conta=payload.numero_conta,
            tipo=payload.tipo,
            valor_bruto=payload.valor,
            descricao=payload.descricao,
            cpf_titular=payload.cpf_titular,
        )
        num_limpo = validar_codigo_numerico(
            payload.numero_conta.strip(), "Número da conta", permitir_hifen=True
        )
        cpf_dono = repo.obter_cpf_dono_conta(num_limpo)
        return {
            "mensagem": f"{transacao.tipo} de R$ {transacao.valor:.2f} realizado na conta {num_limpo}.",
            "transacao": TransacaoResponse(
                tipo=transacao.tipo,
                valor=f"{transacao.valor:.2f}",
                descricao=transacao.descricao,
                data=transacao.data.strftime("%d/%m/%Y %H:%M:%S"),
            ),
            "conta": _serializar_conta(conta_atual, cpf_dono) if conta_atual else None,
        }
    except PermissionError as erro:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(erro)
        ) from erro
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.post("/api/v1/operacoes/transferir")
def transferir_contas(
    payload: TransferenciaRequest, usuario: Usuario = Depends(obter_usuario_atual)
):
    try:
        transacao = servico.transferir(
            usuario=usuario,
            conta_origem=payload.conta_origem,
            conta_destino=payload.conta_destino,
            valor_bruto=payload.valor,
            descricao=payload.descricao,
            cpf_titular=payload.cpf_titular,
        )
        return {
            "mensagem": (
                f"Transferência de R$ {transacao.valor:.2f} da conta "
                f"{payload.conta_origem.strip()} para {payload.conta_destino.strip()} concluída."
            ),
            "transacao": TransacaoResponse(
                tipo=transacao.tipo,
                valor=f"{transacao.valor:.2f}",
                descricao=transacao.descricao,
                data=transacao.data.strftime("%d/%m/%Y %H:%M:%S"),
            ),
        }
    except PermissionError as erro:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(erro)
        ) from erro
    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro)
        ) from erro


@app.get("/api/v1/transacoes", response_model=list[TransacaoResponse])
def listar_transacoes(
    tipo: str | None = Query(default=None),
    _usuario: Usuario = Depends(obter_usuario_atual),
):
    txs = servico.listar_transacoes(tipo)
    return [
        TransacaoResponse(
            tipo=t.tipo,
            valor=f"{t.valor:.2f}",
            descricao=t.descricao,
            data=t.data.strftime("%d/%m/%Y %H:%M:%S"),
        )
        for t in txs
    ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)