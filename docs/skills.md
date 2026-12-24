# Skills de agentes de IA no SURA

Este guia explica quais skills de agentes de IA o repositório traz, quando cada
uma entra em ação e como usá-las sem contrariar as regras do projeto.

Uma *skill* é um pacote de instruções que o agente (por exemplo, o Claude Code)
carrega quando a tarefa combina com a descrição dela. As skills deste
repositório ficam em [`.claude/skills/`](../.claude/skills/) e as versões estão
registradas em [`skills-lock.json`](../skills-lock.json).

## O que vale mais: skill, `AGENTS.md` ou `docs/`

As skills são **referência técnica genérica**: ensinam *como* escrever código
FastAPI, testes, logs, workflows e Compose. Elas não conhecem o SURA.

Em caso de conflito, vale esta ordem:

1. ADRs, contratos e regras de [`docs/`](README.md);
2. [`AGENTS.md`](../AGENTS.md) e a [constituição](../.specify/memory/constitution.md);
3. o padrão já usado no código do serviço;
4. a skill.

Exemplos de conflitos conhecidos:

| Skill sugere | No SURA |
| --- | --- |
| Retornar o modelo direto na rota (`-> Item`) | As respostas usam o envelope do `sura-common` e seguem o contrato OpenAPI |
| SQLModel no lugar de SQLAlchemy | Os serviços usam SQLAlchemy; trocar exige ADR |
| `uv`, `ty` e OpenTelemetry nativo | Só com decisão registrada em ADR |
| Pastas `test_unit/`, `test_e2e/` | `tests/unit`, `tests/contract` e `tests/integration` |
| Nomes de teste e docstrings em inglês | Português do Brasil, citando o identificador (`RN-AUTH-12`) |
| Prefixos de versão como `/v2` | `/api/v1`, conforme o ADR-012 |

Quando a sugestão de uma skill parecer boa mas mudar a estrutura do projeto,
leve ao Tech Lead como proposta; ela não entra de carona em outra entrega.

## Skills disponíveis

| Skill | Quando usar no SURA | Origem |
| --- | --- | --- |
| `fastapi` | Rotas, schemas Pydantic e dependências em `services/*/src/*/api/` | `fastapi/fastapi` (oficial) |
| `python-testing-patterns` | Testes com pytest: fixtures, parametrização, mocks, `monkeypatch`, freezegun | `wshobson/agents` |
| `python-observability` | Logs estruturados em JSON e propagação do identificador de correlação | `wshobson/agents` |
| `openapi-spec-generation` | Comparar o OpenAPI gerado pelo FastAPI com o contrato de `docs/04-contratos/`; lint de spec | `wshobson/agents` |
| `github-actions-templates` | Alterações em `.github/workflows/` | `wshobson/agents` |
| `docker-patterns` | Alterações em `infra/compose/` e Dockerfiles | `affaan-m/ecc` |

Observações:

- **`fastapi`:** o código já segue boa parte dela, como as dependências com
  `Annotated` (`ServiceDep = Annotated[...]`) e as rotas síncronas com `def`.
  Use-a principalmente para prefixo, tags e dependências no `APIRouter`, para
  schemas Pydantic sem `...` e para HTTPX nos clientes entre serviços.
- **`openapi-spec-generation`:** no SURA o contrato é escrito primeiro, em
  `docs/04-contratos/`. Use a skill para **conferir** o código contra o contrato, nunca
  para gerar um contrato novo a partir do código.
- **`docker-patterns`:** a seção "Hardened CLI Installer Harnesses" trata do
  repositório de origem da skill (comandos `ecc`, `codex login`, arquivos em
  `docker/plugin-setup/`) e não se aplica ao SURA. Ignore-a.

### Skills do Spec Kit

As skills `speckit-*` (`speckit-specify`, `speckit-clarify`, `speckit-plan`,
`speckit-tasks`, `speckit-analyze`, `speckit-checklist`, `speckit-implement`,
`speckit-converge` e `speckit-constitution`) foram instaladas pelo Spec Kit e
conduzem as partes de uma spec, conforme a seção "Spec-Driven Development" do
[`AGENTS.md`](../AGENTS.md). Elas não estão no `skills-lock.json`: são
atualizadas pelo próprio Spec Kit, e não por `npx skills update`.

A versão instalada está em
[`.specify/init-options.json`](../.specify/init-options.json). Para atualizar,
rode num PR próprio:

```bash
uvx --from git+https://github.com/github/spec-kit.git@<versão> specify init --here --force --non-interactive --integration claude --script py --ignore-agent-tools
```

Depois, confira no diff que `.specify/templates/overrides/`,
`.specify/memory/constitution.md`, `.specify/extensions.yml` e
`.claude/skills/sura-*/` foram preservados. A extensão de Git do Spec Kit
fica desligada: ela cria branches numeradas, faz `git add .` e não protege
`main` nem `dev`.

### Skills do SURA

São do próprio repositório e também ficam fora do `skills-lock.json`:

| Skill | O que faz | Quando roda |
| --- | --- | --- |
| `sura-proximo` | Diz o próximo passo da sua função e, com o seu ok, começa a parte | Quando você digita `/sura-proximo dev`, ou `techlead`, `po`, `designer` ou `qa` |
| `sura-mapa` | Escreve o mapa de um grupo: que spec cuida de quê, a ordem e as dúvidas | Quando o Tech Lead digita `/sura-mapa chat`, antes dos planos do grupo |
| `sura-telas` | Compara as telas com o Figma, peça por peça | Antes e depois de programar uma parte do app: `/sura-telas SPEC-042-5` |
| `sura-homologar` | Monta o roteiro do QA e fecha a homologação | Quando o grupo termina: `/sura-homologar chat` |
| `sura-conferir` | Avisa se falta algo para começar a etapa | Sozinha, antes de `/speckit-specify`, `/speckit-plan`, `/speckit-tasks` e `/speckit-implement` |
| `sura-commit` | Commita o resultado da etapa | Sozinha, ao fim de cada etapa |

A `sura-conferir` e a `sura-commit` são acionadas pelos ganchos de
[`.specify/extensions.yml`](../.specify/extensions.yml). Os scripts que elas usam
estão no [README de `scripts/`](../scripts/README.md).

## Como usar

### O agente escolhe sozinho

Na maioria dos casos, não é preciso fazer nada: o agente carrega a skill quando
a tarefa combina com a descrição dela. Mexer em uma rota carrega a `fastapi`;
escrever testes carrega a `python-testing-patterns`.

### Pedindo explicitamente

Para garantir que uma skill seja usada, cite-a no pedido:

> Implemente a parte 4 da SPEC-042 no org-api. Use as skills fastapi e
> python-testing-patterns e, nos logs, a python-observability.

No Claude Code também é possível chamar uma skill pelo nome, como
`/python-testing-patterns`.

### Fluxo recomendado em uma parte de spec

1. O agente lê o `spec.md`, o `plan.md` e a parte no `tasks.md` e segue os links
   para regras, ADRs e contrato.
2. Implementa no padrão `api/application/domain/infrastructure` do serviço,
   usando as skills para os detalhes técnicos.
3. Escreve os testes na pasta certa (`unit`, `contract` ou `integration`).
4. Roda as verificações da seção "Código" do [`AGENTS.md`](../AGENTS.md).

## Exercícios para aprender

Os pedidos abaixo só produzem relatórios e não alteram arquivos. São um bom
jeito de ver o que cada skill sabe e onde ela não se aplica ao SURA.

| Skill | Pedido |
| --- | --- |
| `github-actions-templates` | "Use a skill github-actions-templates para revisar `.github/workflows/ci.yml` e `cd.yml`: cache, versões fixas das actions, permissões e segredos. Só o relatório." |
| `docker-patterns` | "Use a skill docker-patterns para revisar o `infra/compose/docker-compose.yml`. Liste o que melhoraria, sem alterar nada, e aponte o que conflita com o ADR-022." |
| `python-observability` | "Use a skill python-observability para revisar os logs do org-api. O identificador de correlação chega às chamadas ao auth-api e ao files-api? Algum log expõe token ou segredo?" |
| `openapi-spec-generation` | "Use a skill openapi-spec-generation para comparar o OpenAPI gerado pelo org-api com o contrato de `docs/04-contratos/`. Liste as divergências." |
| `fastapi` e `python-testing-patterns` | "Revise as rotas e os testes de `services/org-api` com as skills fastapi e python-testing-patterns. O que está bom e o que faria diferente?" |

Ao ler o relatório, separe as sugestões em três grupos:

- **Já fazemos:** confirma que o padrão do SURA está certo.
- **Vale adotar:** vira uma proposta ao Tech Lead.
- **Conflita com ADR ou com o `AGENTS.md`:** a skill perde.

Na dúvida, pergunte ao agente: "isso conflita com algum ADR?".

## Manutenção

As skills vêm de repositórios externos. Atualize-as em uma branch própria e
revise o diff antes do pull request, porque o conteúdo novo passa a valer como
instrução para todos os agentes da equipe.

Restaurar as skills a partir do `skills-lock.json`:

```bash
npx skills experimental_install
```

Atualizar as skills do projeto:

```bash
npx skills update -p
```

Adicionar uma nova skill ao projeto (copiando os arquivos, porque links
simbólicos costumam falhar no Windows):

```bash
npx skills add <dono/repositorio> --skill <nome> -a claude-code --copy
```

Antes de propor uma skill nova, confira na [skills.sh](https://skills.sh/) o
número de instalações, quem publica e o resultado das auditorias de segurança,
e leia o `SKILL.md` inteiro.

Só adicione skills cuja licença permita a cópia. O pull request que adicionar
ou remover uma skill também atualiza a tabela deste guia e o aviso de licença
da origem em [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).
