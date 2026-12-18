from typing import Literal
from pydantic import BaseModel, Field


# --- Autenticação ---
class RegistroUsuarioRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    senha: str = Field(..., min_length=1)
    papel: Literal["cliente", "admin"] = "cliente"


class LoginRequest(BaseModel):
    username: str
    senha: str


class UsuarioResponse(BaseModel):
    username: str
    papel: Literal["cliente", "admin"]


# --- Clientes e Contas ---
class ClienteCreateRequest(BaseModel):
    nome: str
    cpf: str


class ContaCreateRequest(BaseModel):
    cpf_cliente: str
    numero: str
    agencia: str
    tipo: str


class StatusContaRequest(BaseModel):
    ativa: bool


class ContaResponse(BaseModel):
    numero: str
    agencia: str
    tipo: str
    saldo: str
    ativa: bool
    cpf_cliente: str | None = None


class ClienteResponse(BaseModel):
    nome: str
    cpf: str
    contas: list[ContaResponse] = []


# --- Operações e Extrato ---
class MovimentacaoRequest(BaseModel):
    numero_conta: str
    tipo: Literal["Deposito", "Saque"]
    valor: str
    descricao: str | None = None
    cpf_titular: str | None = None


class TransferenciaRequest(BaseModel):
    conta_origem: str
    conta_destino: str
    valor: str
    descricao: str | None = None
    cpf_titular: str | None = None


class TransacaoResponse(BaseModel):
    tipo: str
    valor: str
    descricao: str
    data: str


class ErroResponse(BaseModel):
    erro: str