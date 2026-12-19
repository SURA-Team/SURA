# Guia de validação: Cargos — lista, cadastro, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03 | **Atualizado em**: 2026-12-09 (frames CARG 07.xx e DEC-055)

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

Os frames são os da página [SPEC 007 — CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4592) do Figma. Onde um frame diverge de uma regra, vale a tabela de divergências da spec.

### Lista (história 1)

- CARG 07.01 e 07.02: "N cargos", "Ordenar: Nome" ou "Ordenar: Data", com a seta de direção (seção 4.4), cards sem setor, código nem quantidade de colaboradores; "Mostrando X de Y cargos" com "Mostrar mais", de fundo transparente; barra fixa **Cadastrar cargo**, sem ícone, que continua visível ao rolar.
- CARG 07.04 e 07.05: painel só com "Situação", "Ver N cargos" mudando a cada escolha, "Filtros (1)", chip e **Limpar filtros**.
- CARG 07.06 (só leitura, sem a barra fixa), 07.07 (carregando), 07.08 (vazio), 07.09 (sem resultados), 07.10 (erro), 07.11 (erro em "Mostrar mais") e 07.12 (sem permissão).
- CARG 07.13: com a lista carregada, modo avião e uma nova busca: faixa "Sem internet. Sua busca continua aqui." com **Tentar novamente**, busca e lista mantidas, **Cadastrar cargo** desabilitado (DEC-096 q3).
- CARG 07.26: na revisão do cadastro, modo avião e **Cadastrar cargo**: faixa "Sem internet. Você pode cadastrar quando a internet voltar.", sem a frase "O rascunho continua salvo" do frame, sem botão, e **Cadastrar cargo** desabilitado; ao desligar o modo avião, a faixa sai sozinha em poucos segundos e o botão volta.

### Cadastro (história 2)

- CARG 07.14 a 07.17: "Etapa 1 de 2 · cerca de 1 min", folha "Perfis do cargo" sem o Administrador e com **Confirmar (N)**, chips no campo, revisão com nome e perfis no mesmo card.
- CARG 07.19 (campos obrigatórios, com os textos do frame, D18), 07.20 (enviando, **Voltar** desabilitado), 07.21 (nome já usado), 07.22 (falha ao salvar, na revisão) e 07.18 (cadastrado, com o resumo e as três ações).
- CARG 07.23: no modo mock, falha simulada em `replaceJobTitleRoles` (cargo com o nome "falha nos perfis"): "Cargo criado sem perfis" com **Concluir em Vínculos → Cargos** e **Ver cargo**.
- CARG 07.25: resposta 403 no cadastro. CARG 07.26: modo avião na revisão, faixa de sem conexão e **Cadastrar cargo** desabilitado.
- Cadastro aberto por Vínculos → Cargos e por Vínculos → Setores: o mesmo formulário (cenário 8; VINC 07.3 e 07.4 da página REVIEW TELAS).
- **Cancelar** com campos preenchidos: sai sem pop-up, e o cadastro reabre vazio, sem "Rascunho salvo" nem "Continuar de onde parou?" (DEC-099; D10).

### Detalhe (história 3)

- CARG 07.27: topo com nome, situação e "Atualizado em", "Sobre o cargo", "Perfis do cargo" em chips, card "Inativar cargo" e **Editar cargo** na barra fixa.
- CARG 07.28: cargo sem descrição, com "Nenhuma descrição informada.".
- CARG 07.29: cargo inativo, com "Perfis do cargo", só o card "Reativar cargo" e sem **Editar cargo**.
- CARG 07.30: usuário só com `structures.jobTitles.read` e `users.roles.read`, sem o card de ações e sem a barra fixa. Repetir sem `users.roles.read`: o detalhe abre sem o card "Perfis do cargo" (cenário 5).
- CARG 07.43: no modo mock, com o interruptor do Serviço de Usuários fora do ar; no modo API, com o `users-api` parado: o detalhe abre e o card mostra "Perfis indisponíveis no momento." (cenário 6).
- Cargo sem perfil (falha simulada no cadastro): card "Cargo criado sem perfis" na página e, no detalhe, "Nenhum perfil definido." com **Concluir em Vínculos → Cargos** para quem pode editar (CARG 07.44) ou só o aviso (CARG 07.45).
- CARG 07.31 (carregando), 07.32 (abrir `/job-titles/inexistente`), 07.33 (erro), 07.34 (modo avião e voltar à tela com o cargo carregado) e 07.35 (resposta 403 numa ação).
- Com a SPEC-012: "Histórico recente".

### Inativação (história 4)

- CARG 07.36 a 07.38: **Sim, inativar** e **Manter ativo**, "Inativando…" e o cargo inativado, com "Cargo inativado.", o card "Reativar cargo" e sem **Editar cargo**.
- CARG 07.39: cargo com ocupantes; complementos de convites e de cargos inferiores, com e sem cargo superior; **Ver colaboradores** abre a lista de usuários filtrada pelo cargo.
- CARG 07.40 (503 com o Serviço de Usuários fora do ar), 07.41 (cargo inativado por outra pessoa, com **Ver situação atual**) e 07.42 (sem conexão, o cargo continua ativo).
- Sucesso: o cargo deixa de aparecer em Vínculos → Cargos e no convite.
- Com a SPEC-010, no modo API: convites cancelados e cargos de baixo religados (cenários 3 e 4).

### Acessibilidade (FR-022)

- Com o TalkBack ou o VoiceOver: o badge é lido com o texto da situação; cada mensagem de validação do cadastro é lida com o campo dela; o foco entra no pop-up ao abrir e volta ao botão que o abriu ao fechar.
- Com a fonte do sistema no maior tamanho, a lista, o cadastro e o detalhe não quebram o layout.
