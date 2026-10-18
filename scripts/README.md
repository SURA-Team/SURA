# SCRIPTS

## Script de bootstrap do admin

O script operacional para criar o primeiro administrador fica em `scripts/create_admin_user.py` e carrega automaticamente o arquivo `infra/compose/.env`.

O script grava somente a credencial (hash da senha e roles) no banco da Auth API. O e-mail e a situacao ficam no Servico de Usuarios, onde o usuario com o mesmo identificador precisa existir (ADR-025, TASK-AUTH-030).

Variaveis usadas:

- `DATABASE_URL`: conexao com o banco onde a credencial sera criada.
- `AUTH_DEV_USER_PASSWORD`: senha em texto puro que sera convertida usando o `PasswordService` do Auth-api.
- `AUTH_DEV_USER_ID`: opcional, identificador do usuario no Servico de Usuarios. Se vazio, o padrao do servico e `user-1`, o dos exemplos do contrato.
- `AUTH_DEV_USER_ROLES`: opcional. O script sempre garante a role `admin`; roles adicionais sao preservadas.

Execucao:

```bash
python scripts/create_admin_user.py
```

Comportamento:

- Se a credencial do identificador ainda nao existir, cria exatamente uma diretamente no banco.
- Se ela ja existir, nao duplica o registro e informa isso claramente na saida.
- O script nao depende de rota HTTP, token, sessao ou permissao previa.
