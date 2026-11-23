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

## Scripts do acervo de documentação

Vieram do antigo repositório `docs-sura` com o monorepo (ADR-038).

- `gerar-visualizacao.ps1` e `gerar-visualizacao.sh`: geram localmente a visualização HTML dos contratos OpenAPI em `docs/04-contratos/visualizacao/`, que não é versionada. Consulte as [Convenções dos contratos OpenAPI](../docs/04-contratos/openapi/README.md).
- `suricato-sync.mjs`: envia as Tasks de `docs/09-tasks/` da `dev` para o Suricato. Roda pelo workflow manual `.github/workflows/suricato-sync.yml`, reserva do webhook do Suricato.
- `suricato-pr.mjs`: vincula um pull request à Task citada no título, na branch ou nos arquivos alterados.
