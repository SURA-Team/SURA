# Guia de validação: Cargos — lista, cadastro, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03

Este guia mostra como conferir que a funcionalidade está pronta. As regras e os casos de teste do aplicativo estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); o que muda no `org-api` e no estado das telas, no [modelo de dados](data-model.md).

## Pré-requisitos

- Ambiente local do [README.md](../../README.md), com o Python 3.12 do `.venv` e as dependências dos serviços instaladas (ADR-022).
- Dependências do aplicativo instaladas em `apps/mobile/`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md).
- Para os cenários marcados com dependência, o merge da spec indicada na `dev` e um novo merge da `dev` nesta branch.

## 1. Testes automatizados

Na raiz do repositório:

```bash
python -m ruff check services/org-api/src services/org-api/tests
python -m pytest services/org-api
```

Em `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

Resultado esperado: tudo verde, incluindo:

- no `org-api`, os testes de D1 e D2 da [pesquisa](research.md): `status=all` na lista, com `totalItems` dos ativos e dos inativos; `status` fora de `StatusFilter` recusado com 400; lista sem `status` só com ativos; `updatedAt` em todas as respostas com `JobTitle`, igual ao cadastro e atualizado na edição, na troca do cargo superior e na inativação; e os dois no PostgreSQL;
- no aplicativo, uma linha de teste para cada linha das tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), inclusive o teste de Vínculos → Cargos sem mudança de requisição.

## 2. Conferência do `org-api` no ambiente local

Suba o ambiente com o Docker Compose do [README.md](../../README.md) e use um token com `structures.jobTitles.read`. Cadastre antes um cargo inativo.

| Ação | Resultado esperado |
| --- | --- |
| `GET /api/v1/job-titles` | Só ativos (RN-ORG-170), cada um com `updatedAt` |
| `GET /api/v1/job-titles?status=all` | Ativos e inativos; `totalItems` conta os dois |
| `GET /api/v1/job-titles?status=todos` | HTTP 400, `VALIDATION_ERROR`, `details.field: "status"` |
| `PUT /api/v1/job-titles/{id}` e depois `GET /api/v1/job-titles/{id}` | `updatedAt` posterior ao do cadastro |
| `GET /api/v1/job-titles?status=all&sectorType=operational&search=ger` | Os filtros se somam, como antes |

## 3. Conferência no aplicativo

Em modo mock e em modo API, com um usuário Administrador e outro só com `structures.jobTitles.read`. Registre cada estado como "visto" ou "não visto" na descrição do PR (princípio VI da constituição e SC-005).

### Lista (história 1)

- CARG 01: cards em ordem A–Z, sem setor, código nem quantidade de colaboradores; "Mostrando X de Y cargos"; barra fixa **Adicionar cargo** que continua visível ao rolar.
- CARG 01.1, 01.7, 01.8 e 01.9: painel só com "Situação", "Ver N cargos" mudando a cada escolha, chip e **Limpar filtros**.
- "Mostrar mais" até o fim da lista.
- CARG 01.2 (sem resultados), 01.3 (vazio), 01.4 (erro, com **Tentar novamente**), 01.5 (carregando) e 01.6 (sem permissão).
- Sem conexão (modo avião): estado offline com **Tentar novamente** e a busca mantida.

### Cadastro (história 2)

- CARG 02.1 e 02.2: "Etapa 1 de 2 · cerca de 1 min" e "Etapa 2 de 2 · última etapa", perfis sem o `admin`, revisão com o card do nome, do perfil e de "Ativo" e o card "Descrição e responsabilidades".
- CARG 02.5 (validação), 02.6 (enviando), 02.7 (nome duplicado) e 02.8 (três ações).
- Perfis não gravados: no modo mock, falha simulada em `replaceJobTitleRoles`.
- CARG 07.1: usuário sem as permissões do cadastro.
- Cadastro aberto por Vínculos → Cargos e por Vínculos → Setores: o mesmo formulário (cenário 8).
- Com a SPEC-014: "Rascunho salvo", "Continuar de onde parou?" e **Cancelar** sem pop-up (cenário 6).

### Detalhe (história 3)

- CARG 03: nome, situação, "Sobre o cargo" com a data da última atualização, bloco de ações no fim; cargo sem descrição; cargo inativo.
- CARG 07: usuário só com a leitura, sem o bloco de ações.
- Cargo inexistente (abrir `/job-titles/inexistente`).
- Com a SPEC-012: "Histórico recente".

### Inativação (história 4)

- CARG 03.1: **Sim, inativar** e **Manter ativo**.
- CARG 03.2: cargo com ocupantes; complementos de convites e de cargos inferiores, com e sem cargo superior; **Ver colaboradores** abre a lista de usuários filtrada pelo cargo.
- Sucesso: "Cargo inativado." e o cargo deixa de aparecer em Vínculos → Cargos e no convite.
- 503 com o Serviço de Usuários fora do ar (mock) e sem conexão.
- Com a SPEC-010, no modo API: convites cancelados e cargos de baixo religados (cenários 3 e 4).

### Acessibilidade (FR-022)

- Com o TalkBack ou o VoiceOver: o badge é lido com o texto da situação; cada mensagem de validação do cadastro é lida com o campo dela; o foco entra no pop-up ao abrir e volta ao botão que o abriu ao fechar.
- Com a fonte do sistema no maior tamanho, a lista, o cadastro e o detalhe não quebram o layout.
