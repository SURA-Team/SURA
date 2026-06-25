# Scripts

## `create_admin_user.py`

Cria o primeiro usuário administrador diretamente no banco, sem depender de rota HTTP, token ou sessão.

O script carrega automaticamente as variáveis do arquivo `infra/compose/.env`.

### Variáveis utilizadas

| Variável                  | Obrigatória | Descrição                                                    |
|---------------------------|-------------|--------------------------------------------------------------|
| `DATABASE_URL`            | Sim         | Conexão com o banco onde o usuário será criado               |
| `AUTH_DEV_USER_EMAIL`     | Sim         | E-mail do administrador                                      |
| `AUTH_DEV_USER_PASSWORD`  | Sim         | Senha em texto puro (convertida pelo `PasswordService`)      |
| `AUTH_DEV_USER_ID`        | Não         | ID do usuário; padrão atual: `dev-user-local`                |
| `AUTH_DEV_USER_ROLES`     | Não         | Roles adicionais; o script sempre garante a role `admin`     |
| `AUTH_DEV_USER_STATUS`    | Não         | `ACTIVE`, `INACTIVE` ou `BLOCKED`; padrão: `ACTIVE`         |

### Comportamento

- Se o e-mail ainda não existir, cria exatamente um usuário administrador no banco.
- Se o e-mail já existir, não duplica o registro e informa isso claramente na saída.
- O script **não** depende de rota HTTP, token, sessão ou permissão prévia.

### Execução

**Linux/macOS:**

```bash
python scripts/create_admin_user.py
```

**Windows (caminho sem acento no usuário):**

```powershell
python scripts/create_admin_user.py
```

**Windows com caminho de usuário contendo acento (ex.: `C:\Users\Usuário`):**

O Python pode não encontrar os módulos internos do projeto quando o caminho contém caracteres especiais. Nesse caso, defina o `PYTHONPATH` manualmente antes de executar:

```powershell
$env:PYTHONPATH = "C:\Users\Usuário\Desktop\SURA\services\auth-api\src;C:\Users\Usuário\Desktop\SURA\packages\python\sura-common\src"
python scripts/create_admin_user.py
```

Ajuste os caminhos conforme a localização real do repositório na sua máquina.

### Pré-requisito

O banco de dados precisa estar acessível e com as migrations aplicadas. Em ambiente local com Docker Compose:

```bash
cd infra/compose
docker compose up -d postgres
docker compose exec auth-api sh -lc "cd /app/services/auth-api && python -m alembic upgrade head"
```

Consulte o `README.md` principal para o fluxo completo de configuração do ambiente local.
