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

## Partes das specs

Cada spec anda em partes, listadas na tabela `## Partes` do `tasks.md`. As regras estão na seção "Spec-Driven Development" do [`AGENTS.md`](../AGENTS.md).

| Script | O que faz | Quem chama |
| --- | --- | --- |
| `partes.py` | Lê a tabela. Diz de que cada parte depende e se já entrou na `dev` | Os outros dois e a CI |
| `speckit_conferir.py` | Avisa, antes de cada etapa, sobre número, dependência, branch ou pasta errados | A skill `sura-conferir`, pelos ganchos `before_*` |
| `sura_proximo.py` | Mostra o próximo passo de cada função | A skill `sura-proximo` |
| `telas.py` | Desenha a página que mostra, em cada frame, de que spec é cada peça | A skill `sura-telas` |

```bash
python3 scripts/partes.py --validar
python3 scripts/speckit_conferir.py before_implement SPEC-042-4
python3 scripts/sura_proximo.py dev
```

A CI recusa um `tasks.md` com a tabela errada e diz o que corrigir. A chave do PR, no título e na branch, só gera aviso.

A parte está começada quando tem um PR aberto ou uma branch `feat/SPEC-NNN-N-…` no GitHub, mesmo sem PR. Quem está com ela vem do `gh`; sem o `gh auth login`, os scripts avisam e usam só o que está no Git.

## Commit por etapa do Spec Kit

`speckit_commit.py` commita o resultado de uma etapa do Spec Kit na branch da spec. Quem o chama é a skill `sura-commit`, pelo gancho `sura.commit` de `.specify/extensions.yml`. As regras estão na seção "Ferramenta" do [`AGENTS.md`](../AGENTS.md).

```bash
python3 scripts/speckit_commit.py after_plan --simular
python3 scripts/speckit_commit.py after_plan --corpo-arquivo corpo.txt --co-autor "Nome <email>"
```

- O primeiro argumento é o evento do gancho: `after_specify`, `after_clarify`, `after_plan`, `after_tasks`, `after_analyze`, `after_checklist`, `after_converge` ou `after_implement`.
- `--simular` mostra os arquivos e a mensagem sem commitar.
- A pasta da spec vem de `.specify/feature.json`, e a chave da parte, da branch.
- Sai com código 2, sem commitar, em `main`, em `dev`, com HEAD destacado, sem `.specify/feature.json` ou quando a pasta é de uma spec e a branch, de outra.

Os testes ficam em `scripts/tests/` e criam repositórios Git temporários:

```bash
python -m pytest scripts/tests
```

## Scripts do acervo de documentação

Vieram do antigo repositório `docs-sura` com o monorepo (ADR-038).

- `gerar-visualizacao.ps1` e `gerar-visualizacao.sh`: geram localmente a visualização HTML dos contratos OpenAPI em `docs/04-contratos/visualizacao/`, que não é versionada. Consulte as [Convenções dos contratos OpenAPI](../docs/04-contratos/openapi/README.md).

## Sincronização com o Suricato

Quem roda estes scripts é o workflow `.github/workflows/suricato-sync.yml`, sempre com o código da `dev`.

- `suricato-sync.mjs`: importa da `dev` as Tasks de `docs/09-tasks/`, as specs da 042 em diante e as partes da tabela `## Partes` de cada `tasks.md`.
- `suricato-pr.mjs`: avisa sobre um pull request, pelas chaves do título e da branch. O PR da parte 1 ou 2 de uma spec nova cria a spec; o merge de uma spec importa a `dev` antes de avisar.
- `suricato-comum.mjs`: as chaves e o envio, usados pelos dois.

Para conferir sem enviar nada, com `evento.json` no formato do evento `pull_request` do GitHub:

```bash
npm install --no-save --no-package-lock marked@14.1.4
node --test scripts/tests/suricato.test.mjs
DRY_RUN=1 node scripts/suricato-sync.mjs
DRY_RUN=1 GITHUB_EVENT_PATH=evento.json node scripts/suricato-pr.mjs
```
