# Sistema Bancário — CLI, Flask, FastAPI & SQLite

Projeto de estudos e portfólio desenvolvido em **Python**, com evolução incremental e arquitetura em camadas.

A aplicação demonstra como um mesmo núcleo de domínio, regras de negócio e persistência em **SQLite**, com operações atômicas, pode atender simultaneamente a três interfaces independentes:

- **CLI:** execução local pelo terminal.
- **Flask:** aplicação Web tradicional com autenticação por sessão.
- **FastAPI:** API REST com autenticação Bearer Token e painel Web dedicado.

O principal objetivo é demonstrar conceitos de orientação a objetos, separação de responsabilidades, reutilização de código, persistência de dados, segurança, desenvolvimento de APIs e testes automatizados.

---

## 📌 Visão Geral

| Componente | Tecnologia | Acesso |
|:---|:---|:---|
| Interface CLI | Python | Terminal |
| Aplicação Web | Flask | `http://127.0.0.1:5000` |
| API REST | FastAPI | `http://127.0.0.1:8000` |
| Documentação API | Swagger / OpenAPI | `/docs` |
| Painel da API | HTML + JavaScript | `/painel` |
| Banco de dados | SQLite | `banco_estudos.db` |
| Segurança | PBKDF2 + RBAC | Autenticação e autorização |
| Testes | Pytest + TestClient | `tests/` |

## 🏗️ Arquitetura do Projeto

A arquitetura foi organizada para separar as responsabilidades e permitir que diferentes interfaces utilizem as mesmas regras de negócio e a mesma camada de persistência.

```text
                  ┌──────────────────────┐
                  │    Núcleo Bancário   │
                  │                      │
                  │    BancoServico     │
                  └──────────┬───────────┘
                             │
             ┌───────────────┼───────────────┐
             │               │               │
        ┌────▼────┐     ┌────▼────┐     ┌────▼────┐
        │   CLI   │     │  Flask  │     │ FastAPI │
        │         │     │         │     │         │
        │ main.py │     │ app.py  │     │ api.py  │
        └─────────┘     └─────────┘     └────┬────┘
                                             │
                                       ┌─────▼─────┐
                                       │  Painel   │
                                       │   Web     │
                                       └───────────┘

                             │
                      ┌──────▼──────┐
                      │ Repositório │
                      │   SQLite    │
                      └──────┬──────┘
                             │
                      ┌──────▼──────┐
                      │ banco_estudos.db │
                      └─────────────┘
```

### Estrutura de Diretórios

```text
sistema-bancario-cli-flask-fastapi/
│
├── entidades/             # Entidades de domínio
│   ├── cliente.py
│   ├── conta.py
│   ├── usuario.py
│   └── transacao.py
│
├── operacoes/              # Autenticação e regras de acesso
│
├── repositorios/           # Persistência SQLite
│
├── schemas/                # Schemas Pydantic
│
├── servicos/               # Regras de negócio compartilhadas
│   └── banco_servico.py
│
├── templates/
│   ├── index.html           # Interface Flask
│   └── api_painel.html      # Painel da API
│
├── tests/
│   └── test_api.py          # Testes automatizados
│
├── api.py                  # Servidor FastAPI
├── app.py                  # Servidor Flask
├── main.py                 # Interface CLI
├── utils.py                # Validações e utilitários
│
├── banco_estudos.db        # Banco SQLite local
└── README.md
```

---

## ⚙️ Tecnologias e Recursos

| Tecnologia | Aplicação |
|:---|:---|
| Python | Linguagem principal |
| SQLite | Persistência de dados |
| Flask | Aplicação Web |
| FastAPI | Desenvolvimento da API REST |
| Pydantic | Validação e estruturação de dados |
| PBKDF2 | Hash seguro de senhas |
| RBAC | Controle de acesso baseado em papéis |
| Pytest | Testes automatizados |
| TestClient | Testes dos endpoints FastAPI |
| HTML, CSS e JavaScript | Interfaces Web |

---

## 🚀 Como Executar Localmente

### 1. Pré-requisitos

- Python instalado.
- Ambiente virtual recomendado.
- Dependências do projeto instaladas.

Clone o repositório:

```bash
git clone https://github.com/SEU-USUARIO/sistema-bancario-cli-flask-fastapi.git
```

Entre no diretório:

```bash
cd sistema-bancario-cli-flask-fastapi
```

Instale as dependências:

```bash
pip install flask fastapi uvicorn pytest httpx
```

### 2. Interface CLI

Execute pelo terminal:

```bash
python main.py
```

### 3. Aplicação Web — Flask

Inicie o servidor:

```bash
python app.py
```

Acesse:

`http://127.0.0.1:5000`

A aplicação utiliza autenticação baseada em sessão por cookie.

### 4. API REST — FastAPI

Inicie o servidor:

```bash
python api.py
```

Acesse os recursos:

| Recurso | Endereço |
|:---|:---|
| Documentação Swagger | `http://127.0.0.1:8000/docs` |
| Documentação ReDoc | `http://127.0.0.1:8000/redoc` |
| Painel Web da API | `http://127.0.0.1:8000/painel` |

A API utiliza autenticação por Bearer Token.

### 5. Testes Automatizados

Execute:

```bash
python -m pytest -v
```

Os testes utilizam um banco SQLite temporário por meio do `tmp_path`, preservando os dados do banco local `banco_estudos.db`.

---

## 📈 Evolução do Projeto

O desenvolvimento foi dividido em sete fases, permitindo implementar e validar cada camada progressivamente.

### Fase 1 — Núcleo de Domínio e CLI

- Modelagem das entidades Cliente, Conta, Usuario e Transacao.
- Validações de CPF e dados cadastrais.
- Implementação das operações bancárias.
- Interface interativa pelo terminal.

### Fase 2 — Persistência e Segurança

- Implementação do RepositorioSQLite.
- Persistência utilizando SQLite.
- Operações com transações atômicas.
- Armazenamento de senhas com hash PBKDF2.
- Controle de acesso RBAC com perfis cliente e admin.

### Fase 3 — Aplicação Web com Flask

- Desenvolvimento do servidor `app.py`.
- Criação da interface `templates/index.html`.
- Autenticação baseada em sessão por cookie.
- Controle contextual de funcionalidades conforme usuário, papel e status da conta.

### Fase 4 — Serviços e API REST com FastAPI

- Centralização das regras de negócio em `BancoServico`.
- Reutilização dos serviços entre CLI, Flask e FastAPI.
- Implementação de schemas com Pydantic.
- Autenticação stateless via Bearer Token.
- Tratamento semântico de respostas HTTP: 400, 401, 403 e 404.
- Execução simultânea dos servidores Flask e FastAPI sobre o mesmo banco SQLite.

### Fase 5 — Painel Web da API

- Desenvolvimento de `templates/api_painel.html`.
- Consumo dos endpoints REST utilizando Bearer Token.
- Integração na mesma origem do servidor FastAPI.
- Revogação de sessão no logout.
- Atualização do status das contas refletida no painel.

### Fase 6 — Validação Manual

Testes realizados com `curl.exe` e PowerShell (`Invoke-RestMethod`).

Cenários verificados:

- Bloqueio de rotas protegidas sem token (401).
- Alteração do status de contas por usuário administrador (200).
- Bloqueio de operações administrativas para clientes (403).
- Consistência dos dados entre Flask e FastAPI.

### Fase 7 — Testes Automatizados

Implementação de testes com Pytest e TestClient.

O teste `test_fluxo_auth_permissoes_e_status_conta` valida:

1. Acesso sem token (401).
2. Login de administrador.
3. Login de cliente.
4. Bloqueio de alteração de status pelo cliente (403).
5. Desativação de conta pelo administrador (200).
6. Revogação do token após logout (401).

O isolamento dos testes é realizado com banco SQLite temporário, evitando alterações no banco principal.

---

## 🧪 Próximas Evoluções

O projeto continua em desenvolvimento.

- [ ] Expandir os testes automatizados para depósitos, saques e transferências.
- [ ] Testar cenários de saldo insuficiente.
- [ ] Validar isolamento de titularidade das contas.
- [ ] Adicionar `tests/conftest.py`.
- [ ] Configurar filtros para `DeprecationWarning` do TestClient.
- [ ] Avaliar expiração de tokens (TTL) ou persistência de tokens da API.
- [ ] Padronizar dependências com `requirements.txt` ou `pyproject.toml`.
- [ ] Organizar a evolução do projeto por commits incrementais.

---

## 🎯 Objetivos de Aprendizado

Este projeto permite explorar e consolidar conhecimentos em:

- Programação Orientada a Objetos (POO).
- Arquitetura em camadas e separação de responsabilidades.
- Princípios de reutilização de código.
- Persistência relacional com SQLite.
- Transações atômicas e consistência dos dados.
- Autenticação, autorização e segurança.
- Desenvolvimento de aplicações Web.

Construção e consumo de APIs REST.

Validação de dados com Pydantic.

Testes automatizados e isolamento de ambiente.

Integração entre diferentes interfaces de uma mesma aplicação.

📄 Licença

Projeto desenvolvido para fins de estudo, portfólio e compartilhamento de conhecimento.

Desenvolvido com Python, organização, aprendizado incremental e foco em boas práticas de desenvolvimento.
