# SCRIPTS

## Script de bootstrap do admin

O script operacional para criar o primeiro administrador fica em `scripts/create_admin_user.py` e carrega automaticamente o arquivo `infra/compose/.env`.

Variaveis usadas:

- `DATABASE_URL`: conexao com o banco onde o usuario sera criado.
- `AUTH_DEV_USER_EMAIL`: e-mail do administrador.
- `AUTH_DEV_USER_PASSWORD`: senha em texto puro que sera convertida usando o `PasswordService` do Auth-api.
- `AUTH_DEV_USER_ID`: opcional, identificador do usuario. Se vazio, o padrao atual do servico e `dev-user`.
- `AUTH_DEV_USER_ROLES`: opcional. O script sempre garante a role `admin`; roles adicionais sao preservadas.
- `AUTH_DEV_USER_STATUS`: opcional. Aceita `ACTIVE`, `INACTIVE` ou `BLOCKED`.

Execucao:

```bash
python scripts/create_admin_user.py
```

Comportamento:

- Se o e-mail ainda nao existir, cria exatamente um usuario administrador diretamente no banco.
- Se o e-mail ja existir, nao duplica o registro e informa isso claramente na saida.
- O script nao depende de rota HTTP, token, sessao ou permissao previa.
