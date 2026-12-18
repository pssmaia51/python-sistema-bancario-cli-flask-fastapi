from fastapi.testclient import TestClient

import api
from operacoes.autenticacao import ServicoAcesso
from repositorios.sqlite import RepositorioSQLite
from servicos.banco_servico import BancoServico
import sys
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

def _criar_cliente_teste(tmp_path):
    db_path = tmp_path / "teste_api.db"
    repo = RepositorioSQLite(db_path)
    acesso = ServicoAcesso(repo)
    servico = BancoServico(repo)

    acesso.registrar_usuario("admin_teste", "SenhaAdmin123!", papel="admin")
    acesso.registrar_usuario("cli_teste", "SenhaCli123!", papel="cliente")

    api.repo = repo
    api.acesso = acesso
    api.servico = servico
    api.SESSOES_API.clear()

    return TestClient(api.app)


def _login(client: TestClient, username: str, senha: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "senha": senha},
    )
    assert resp.status_code == 200
    return resp.json()["token"]


def test_fluxo_auth_permissoes_e_status_conta(tmp_path):
    client = _criar_cliente_teste(tmp_path)

    # 1. Rota protegida sem token -> 401
    assert client.get("/api/v1/transacoes").status_code == 401

    token_admin = _login(client, "admin_teste", "SenhaAdmin123!")
    token_cli = _login(client, "cli_teste", "SenhaCli123!")
    headers_admin = {"Authorization": f"Bearer {token_admin}"}
    headers_cli = {"Authorization": f"Bearer {token_cli}"}

    # 2. Cadastra cliente e conta (CPF válido de exemplo)
    cpf = "52998224725"
    r_cli = client.post(
        "/api/v1/clientes",
        json={"nome": "Ana Teste", "cpf": cpf},
        headers=headers_admin,
    )
    assert r_cli.status_code == 201

    r_cta = client.post(
        "/api/v1/contas",
        json={"cpf_cliente": cpf, "numero": "9001-0", "agencia": "0001", "tipo": "Corrente"},
        headers=headers_admin,
    )
    assert r_cta.status_code == 201

    # 3. Cliente tentando alterar status -> 403
    r_negado = client.patch(
        "/api/v1/contas/9001-0/status",
        json={"ativa": False},
        headers=headers_cli,
    )
    assert r_negado.status_code == 403

    # 4. Admin desativando conta -> 200
    r_ok = client.patch(
        "/api/v1/contas/9001-0/status",
        json={"ativa": False},
        headers=headers_admin,
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["ativa"] is False

    # 5. Logout revoga token -> 401
    assert client.post("/api/v1/auth/logout", headers=headers_admin).status_code == 200
    assert client.get("/api/v1/transacoes", headers=headers_admin).status_code == 401