import sqlite3
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from entidades.cliente import Cliente
from entidades.conta import Conta
from entidades.transacao import Transacao
from entidades.usuario import Usuario


class RepositorioSQLite:
    """Repositório persistente em SQLite com queries parametrizadas e transações."""

    def __init__(self, caminho_db: str | Path = "banco_estudos.db"):
        self._caminho_db = str(caminho_db)
        self._eh_memoria = self._caminho_db == ":memory:"
        self._conn_memoria: sqlite3.Connection | None = None

        if self._eh_memoria:
            self._conn_memoria = sqlite3.connect(":memory:")
            self._conn_memoria.row_factory = sqlite3.Row
            self._conn_memoria.execute("PRAGMA foreign_keys = ON;")

        self._criar_tabelas()

    def _conectar(self) -> sqlite3.Connection:
        if self._eh_memoria and self._conn_memoria is not None:
            return self._conn_memoria
        conn = sqlite3.connect(self._caminho_db)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def _transacao(self):
        conn = self._conectar()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            if not self._eh_memoria:
                conn.close()

    def _criar_tabelas(self) -> None:
        with self._transacao() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    username TEXT PRIMARY KEY,
                    senha_hash TEXT NOT NULL,
                    papel TEXT NOT NULL CHECK (papel IN ('cliente', 'admin')),
                    cpf_cliente TEXT,
                    ativo INTEGER NOT NULL DEFAULT 1,
                    FOREIGN KEY (cpf_cliente) REFERENCES clientes(cpf)
                );

                CREATE TABLE IF NOT EXISTS clientes (
                    cpf TEXT PRIMARY KEY,
                    nome TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS contas (
                    numero TEXT PRIMARY KEY,
                    agencia TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    saldo TEXT NOT NULL,
                    ativa INTEGER NOT NULL DEFAULT 1,
                    cpf_cliente TEXT,
                    FOREIGN KEY (cpf_cliente) REFERENCES clientes(cpf)
                );

                CREATE TABLE IF NOT EXISTS transacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tipo TEXT NOT NULL,
                    valor TEXT NOT NULL,
                    descricao TEXT NOT NULL,
                    data_iso TEXT NOT NULL,
                    conta_origem TEXT,
                    conta_destino TEXT
                );
                """
            )

    def _reidratar_conta(self, row: sqlite3.Row) -> Conta:
        conta = Conta(
            numero=row["numero"],
            agencia=row["agencia"],
            tipo=row["tipo"],
        )
        conta._saldo = Decimal(row["saldo"])
        conta._ativa = bool(row["ativa"])
        return conta

    # --- Usuários ---
    def salvar_usuario(self, usuario: Usuario) -> None:
        with self._transacao() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO usuarios (username, senha_hash, papel, cpf_cliente, ativo)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        usuario.username,
                        usuario.senha_hash,
                        usuario.papel,
                        usuario.cpf_cliente,
                        1 if usuario.ativo else 0,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    "Já existe um usuário com este username ou CPF de cliente inválido."
                ) from exc

    def buscar_usuario(self, username: str) -> Usuario | None:
        chave = username.strip().lower()
        with self._transacao() as conn:
            row = conn.execute(
                """
                SELECT username, senha_hash, papel, cpf_cliente, ativo
                FROM usuarios
                WHERE username = ?
                """,
                (chave,),
            ).fetchone()
            if row is None:
                return None

            usuario = Usuario(
                username=row["username"],
                senha="SenhaTemporariaValida123",
                papel=row["papel"],
                cpf_cliente=row["cpf_cliente"],
                senha_hash=row["senha_hash"],
                ativo=bool(row["ativo"]),
            )
            usuario._senha_hash = row["senha_hash"]
            return usuario

    def autenticar(self, username: str, senha: str) -> Usuario | None:
        usuario = self.buscar_usuario(username)
        if usuario and usuario.verificar_senha(senha):
            return usuario
        return None

    # --- Clientes ---
    def salvar_cliente(self, cliente: Cliente) -> None:
        with self._transacao() as conn:
            try:
                conn.execute(
                    "INSERT INTO clientes (cpf, nome) VALUES (?, ?)",
                    (cliente.cpf, cliente.nome),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("Já existe um cliente cadastrado com este CPF.") from exc

    def buscar_cliente_por_cpf(self, cpf: str) -> Cliente | None:
        with self._transacao() as conn:
            row = conn.execute(
                "SELECT cpf, nome FROM clientes WHERE cpf = ?",
                (cpf,),
            ).fetchone()
            if row is None:
                return None

            cliente = Cliente(nome=row["nome"], cpf=row["cpf"])
            contas_rows = conn.execute(
                """
                SELECT numero, agencia, tipo, saldo, ativa, cpf_cliente
                FROM contas
                WHERE cpf_cliente = ?
                """,
                (row["cpf"],),
            ).fetchall()
            for c_row in contas_rows:
                cliente.adicionar_conta(self._reidratar_conta(c_row))
            return cliente

    def listar_clientes(self) -> tuple[Cliente, ...]:
        with self._transacao() as conn:
            cli_rows = conn.execute("SELECT cpf, nome FROM clientes ORDER BY nome").fetchall()
            contas_rows = conn.execute(
                "SELECT numero, agencia, tipo, saldo, ativa, cpf_cliente FROM contas"
            ).fetchall()

        contas_por_cpf: dict[str, list[Conta]] = {}
        for c_row in contas_rows:
            cpf = c_row["cpf_cliente"]
            if cpf is not None:
                contas_por_cpf.setdefault(cpf, []).append(self._reidratar_conta(c_row))

        clientes: list[Cliente] = []
        for r in cli_rows:
            cli = Cliente(nome=r["nome"], cpf=r["cpf"])
            for conta in contas_por_cpf.get(r["cpf"], []):
                cli.adicionar_conta(conta)
            clientes.append(cli)

        return tuple(clientes)

    # --- Contas ---
    def salvar_conta(self, conta: Conta, cpf_cliente: str | None = None) -> None:
        with self._transacao() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO contas (numero, agencia, tipo, saldo, ativa, cpf_cliente)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        conta.numero,
                        conta.agencia,
                        conta.tipo,
                        str(conta.saldo),
                        1 if conta.ativa else 0,
                        cpf_cliente,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    "Não foi possível salvar a conta (número duplicado ou cliente inexistente)."
                ) from exc

        if cpf_cliente is not None:
            cliente = self.buscar_cliente_por_cpf(cpf_cliente)
            if cliente is not None:
                try:
                    cliente.adicionar_conta(conta)
                except ValueError:
                    pass

    def atualizar_conta(self, conta: Conta) -> None:
        with self._transacao() as conn:
            cursor = conn.execute(
                """
                UPDATE contas
                SET saldo = ?, ativa = ?
                WHERE numero = ?
                """,
                (
                    str(conta.saldo),
                    1 if conta.ativa else 0,
                    conta.numero,
                ),
            )
            if cursor.rowcount == 0:
                raise ValueError("Conta não encontrada para atualização.")

    def buscar_conta(self, numero: str) -> Conta | None:
        with self._transacao() as conn:
            row = conn.execute(
                """
                SELECT numero, agencia, tipo, saldo, ativa, cpf_cliente
                FROM contas
                WHERE numero = ?
                """,
                (numero,),
            ).fetchone()
            if row is None:
                return None
            return self._reidratar_conta(row)

    def obter_cpf_dono_conta(self, numero_conta: str) -> str | None:
        with self._transacao() as conn:
            row = conn.execute(
                "SELECT cpf_cliente FROM contas WHERE numero = ?",
                (numero_conta,),
            ).fetchone()
            return row["cpf_cliente"] if row is not None else None

    def listar_contas(self, cpf_cliente: str | None = None) -> tuple[Conta, ...]:
        with self._transacao() as conn:
            if cpf_cliente is None:
                rows = conn.execute(
                    "SELECT numero, agencia, tipo, saldo, ativa, cpf_cliente FROM contas"
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT numero, agencia, tipo, saldo, ativa, cpf_cliente
                    FROM contas
                    WHERE cpf_cliente = ?
                    """,
                    (cpf_cliente,),
                ).fetchall()
            return tuple(self._reidratar_conta(r) for r in rows)

    # --- Transações ---
    def registrar_transacao(
        self,
        transacao: Transacao,
        conta_origem: str | None = None,
        conta_destino: str | None = None,
    ) -> None:
        with self._transacao() as conn:
            conn.execute(
                """
                INSERT INTO transacoes (tipo, valor, descricao, data_iso, conta_origem, conta_destino)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    transacao.tipo,
                    str(transacao.valor),
                    transacao.descricao,
                    transacao.data.isoformat(),
                    conta_origem,
                    conta_destino,
                ),
            )

    def listar_transacoes(self, tipo: str | None = None) -> tuple[Transacao, ...]:
        with self._transacao() as conn:
            if tipo is None:
                rows = conn