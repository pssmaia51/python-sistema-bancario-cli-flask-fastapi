import hashlib
import hmac
import os

from utils import validar_cpf, validar_texto_obrigatorio

PAPEIS_VALIDOS = ("cliente", "admin")


def _gerar_hash_senha(senha: str, salt: bytes | None = None, iteracoes: int = 200_000) -> str:
    """Gera hash PBKDF2-HMAC-SHA256 com salt aleatório."""
    if not isinstance(senha, str) or len(senha) < 8:
        raise ValueError("A senha deve ser texto e ter ao menos 8 caracteres.")

    if salt is None:
        salt = os.urandom(16)

    dk = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, iteracoes)
    return f"pbkdf2_sha256${iteracoes}${salt.hex()}${dk.hex()}"


def verificar_senha(senha: str, hash_armazenado: str) -> bool:
    """Verifica uma senha em texto plano contra o hash salvo."""
    if not isinstance(senha, str) or not isinstance(hash_armazenado, str):
        return False

    partes = hash_armazenado.split("$")
    if len(partes) != 4 or partes[0] != "pbkdf2_sha256":
        return False

    iteracoes = int(partes[1])
    salt = bytes.fromhex(partes[2])
    hash_esperado = bytes.fromhex(partes[3])
    hash_calculado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, iteracoes)
    return hmac.compare_digest(hash_calculado, hash_esperado)


class Usuario:
    """Representa um usuário do sistema com autenticação e perfil de acesso."""

    def __init__(
        self,
        username: str,
        senha: str,
        papel: str = "cliente",
        cpf_cliente: str | None = None,
        senha_hash: str | None = None,
        ativo: bool = True,
    ):
        self._username = validar_texto_obrigatorio(username, "O nome de usuário").lower()

        papel_limpo = validar_texto_obrigatorio(papel, "O perfil do usuário").lower()
        if papel_limpo not in PAPEIS_VALIDOS:
            raise ValueError("Perfil inválido. Use 'cliente' ou 'admin'.")
        self._papel = papel_limpo

        self._cpf_cliente = validar_cpf(cpf_cliente) if cpf_cliente is not None else None
        self._senha_hash = senha_hash if senha_hash is not None else _gerar_hash_senha(senha)
        self._ativo = bool(ativo)

    @property
    def username(self) -> str:
        return self._username

    @property
    def papel(self) -> str:
        return self._papel

    @property
    def cpf_cliente(self) -> str | None:
        return self._cpf_cliente

    @property
    def senha_hash(self) -> str:
        return self._senha_hash

    @property
    def ativo(self) -> bool:
        return self._ativo

    def verificar_senha(self, senha: str) -> bool:
        return self._ativo and verificar_senha(senha, self._senha_hash)

    def desativar(self) -> None:
        self._ativo = False

    def ativar(self) -> None:
        self._ativo = True