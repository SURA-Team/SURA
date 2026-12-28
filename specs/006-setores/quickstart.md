# Guia de validação: Setores — lista, cadastro, detalhe, edição e relatório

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

- no `org-api`, os testes de D1 e D3 da [pesquisa](research.md): `status=all` na lista e no relatório, as linhas do CSV iguais às da lista em todas as páginas para `presence`, `type`, `status`, `search` e combinações, a coluna Colaboradores vazia com o Serviço de Usuários fora do ar, e `presence` e `status=all` no PostgreSQL;
- no aplicativo, uma linha de teste para cada linha das tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), inclusive o teste novo da tela de lista e o teste de filtros de propriedades ajustado para "Todas".

## 2. Conferência do `org-api` no ambiente local

Suba o ambiente com o Docker Compose do [README.md](../../README.md) e use um token com `structures.sectors.read`. Cadastre antes um setor inativo e setores em Hotel, em Sede e sem tipo.

| Ação | Resultado esperado |
| --- | --- |
| `GET /api/v1/sectors` | Só ativos (RN-ORG-170) |
| `GET /api/v1/sectors?status=all` | Ativos e inativos; `totalItems` conta os dois |
| `GET /api/v1/sectors?status=todos` | HTTP 400, `VALIDATION_ERROR`, `details.field: "status"` |
| `GET /api/v1/sectors?presence=hotels&status=all&pageSize=100` e `GET /api/v1/sectors/report?presence=hotels&status=all` | As mesmas linhas, sem paginação no CSV; nenhum setor sem tipo |
| `GET /api/v1/sectors/report?status=all&sortBy=name` | HTTP 400, `VALIDATION_ERROR` (D2) |
| `GET /api/v1/sectors/report?status=all` | CSV com BOM, `;`, colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status; uma linha de log de auditoria `SectorsReportExported` com `filters.status: "all"` e `rowCount` |
| O mesmo, com o `users-api` parado | HTTP 200; coluna Colaboradores vazia |

## 3. Conferência no aplicativo

Em modo mock e em modo API, com um usuário Administrador e outro só com `structures.sectors.read`. Registre cada estado como "visto" ou "não visto" na descrição do PR (princípio VI da constituição e SC-003).

### Lista (história 1)

- SET 01: painel com Propriedades e Colaboradores, "Maior alcance", cards em ordem A–Z, total, "Ordenar", barra fixa **Adicionar setor** que continua visível ao rolar.
- SET 01.1, 01.7, 01.8 e 01.9: "Tipo de propriedade", "Tipo de setor" e "Situação", com "Ver N setores" mudando a cada escolha e "Limpar".
- "Mostrar mais" até o fim da lista e "Mostrando X de Y setores".
- SET 01.2 (sem resultados), 01.3 (vazio), 01.4 (erro, com "Tentar novamente"), 01.5 (carregando) e 01.6 (sem permissão).
- Sem conexão (modo avião): estado offline com "Tentar novamente".
- Modo mock com o Serviço de Usuários fora do ar: métrica Colaboradores sem números nem destaque, cards sem o indicador de colaboradores.

### Cadastro (história 2)

- SET 02.1 e 02.3 com "Etapa X de 2 · cerca de 2 min" e barra fixa; sem etapa de cargos.
- SET 02.5 (nome ou tipo ausente), 02.6 (enviando), 02.7 ("recepção" com um setor "Recepção" já cadastrado) e 02.8 (as três ações, cada uma no destino certo).
- SET 07.1 com um usuário sem `structures.sectors.create`.
- **Cancelar** com nome e tipo preenchidos: sai sem pop-up, e o cadastro reabre vazio, sem "Rascunho salvo" nem "Continuar de onde parou?" (FR-008; DEC-099; D13).

### Detalhe e inativação (história 3)

- SET 03 (com cargos), "Setor sem cargos" e SET 03.3 (sigla, nome, **Ver**); bloco de ações no fim da tela; nenhum "Responsáveis por hotel"; nenhum `SET-`.
- SET 03.1 com a quantidade de cargos; SET 03.2 num setor em Hotel, com **Ver colaboradores** abrindo Usuários filtrada pelo setor; SET 07 com um usuário sem `structures.sectors.update`.
- Setor inativo: **Reativar** no lugar de **Inativar setor**.
- Modo API, **depois da SPEC-010** (D4): inativação de setor sem tipo com cargos e convites pendentes (os cargos saem da lista, os convites são cancelados); 503 com o `users-api` parado. A notificação a quem convidou depende também da SPEC-028 e da TASK-DOC-086.

### Edição (história 4)

- SET 04.1 sem seção de cargos e sem "Seção da edição".
- Troca de nome: SET 04; troca só de tipo: salva direto; SET 04.5 depois de salvar.
- SET 04.6: editar o setor em dois aparelhos e salvar no segundo; "Ver alterações" com valor anterior e novo, e as duas escolhas.
- SET 04.7 ao sair com alterações; SET 07.2 sem `structures.sectors.update`; nome repetido recusado.
- Troca de nome no histórico do setor: **depende da SPEC-012** (D5).

### Relatório (história 5)

- Com Hotel e "Todas" aplicados, **Exportar relatório**: botão "Gerando relatório…" bloqueado, arquivo com as mesmas linhas da lista, aberto no Excel em português do Brasil com as colunas certas.
- Falha (modo mock com erro, ou `org-api` parado): mensagem com "Tentar novamente".
