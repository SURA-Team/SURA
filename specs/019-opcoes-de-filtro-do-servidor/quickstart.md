# Guia de validação: Opções de filtro e situação "Todas" vindas do servidor

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos**: [contracts/casos-de-teste-das-opcoes.md](contracts/casos-de-teste-das-opcoes.md)

## Pré-requisitos

- Ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md): dependências no Docker Compose (`infra/`), serviços na máquina, como no `README.md` da raiz.
- Seed local do `org-api` e do `users-api` com propriedades, setores e cargos ativos e inativos e com pessoas de escopo `property` e `sector` (a massa dos casos de teste serve de roteiro).
- Aplicativo em `apps/mobile`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md), no modo real (API) e no modo simulado.

## 1. Verificações automáticas

```bash
python -m ruff check services/org-api/src services/org-api/tests services/users-api/src services/users-api/tests
python -m pytest services/org-api
python -m pytest services/users-api
python -m pytest packages/python/sura-common
npm --prefix apps/mobile run lint
npm --prefix apps/mobile test
npx --yes @redocly/cli@latest lint
```

Esperado: tudo verde; os testes de contrato conferem as respostas novas contra os contratos oficiais.

## 2. Lista de Propriedades com "Todas" (história 1)

1. Com um token de quem tem `structures.properties.read` sem escopo, chamar `GET /api/v1/properties?status=all&pageSize=2`, depois `status=active`, `status=inactive` e sem `status`.
2. Conferir os itens, `pagination.totalItems` e `pagination.totalPages` contra a quantidade real no banco (casos L1 a L5).
3. Chamar com `status=active&status=inactive` e com `status=implementation`: 400 `VALIDATION_ERROR`, sem o valor ecoado (L6).
4. No aplicativo, abrir Propriedades: a opção "Todas" vem escolhida, e a requisição leva `status=all` (PROP 19.01).

## 3. Opções do convite (história 2)

1. Entrar com uma pessoa de escopo `property` e abrir "Convidar colaborador": propriedade travada, setores do tipo dela e só cargos inferiores (I1; USR 15.19).
2. Repetir com escopo `sector`: propriedade e setor travados, só o cargo livre (I2).
3. Repetir sem escopo: nada travado, todas as propriedades ativas (I3).
4. Trocar a propriedade (sem escopo): setor e cargo são limpos.
5. Parar o `org-api` e abrir o convite: alerta "Opções indisponíveis", campos "Indisponível", envio desabilitado, e-mail e data mantidos (USR 19.06). Subir o `org-api` e tocar em "Tentar novamente".

## 4. Opções do filtro de usuários (história 3)

1. Abrir a lista de usuários e o painel "Filtrar usuários" com o monitor de rede do Expo aberto: uma só requisição, a `/users/filter-options`, e nenhuma a `/properties`, `/sectors` ou `/job-titles` (USR 19.01 e 19.02).
2. Com escopo `property`: só a propriedade do vínculo (F2).
3. Com o `org-api` parado: estado de erro com "Tentar novamente" e filtros de situação e data funcionando (USR 19.03).
4. Sem conexão no aparelho: aviso de sem internet (USR 19.04).

## 5. Opções da transferência (história 4)

1. Abrir "Transferir usuário" de um colaborador abaixo de quem transfere: "Hoje: <cargo> · <setor> · <propriedade>" e destino vazio (USR 19.08); enquanto carrega, "Carregando os destinos…" com os campos desabilitados (USR 19.09).
2. Com escopo `property`: propriedade travada e só cargos inferiores (USR 19.11). Com escopo `sector`: propriedade e setor travados (estado sem frame, DEC-070 q2).
3. Com o `org-api` parado: USR 19.17. Sem conexão: USR 19.19. Sem `users.users.transfer`: USR 19.18.

## 6. Modo simulado (história 5)

Repetir os passos 3 a 5 no modo simulado: as mesmas telas, com os dados do mock no formato do contrato, e nenhuma chamada de rede (`no-network-in-mock-mode.test.js`).

## 7. Tempo de resposta (SC-005, valor proposto)

Com o seed local, medir 100 chamadas de cada operação de opções (por exemplo, com um laço de `curl -w "%{time_total}"`) e registrar o p95 na descrição do PR. Alvo proposto: abaixo de 2 s, com folga para a rede móvel. Se passar do alvo, abrir a proposta de cache do [research D9](research.md#d9-indisponibilidade-de-estrutura-organizacional-e-cache) ao Tech Lead.

## 8. Gateway

`GET /api/v1/structure-tree` pelo gateway responde 404; `GET /api/v1/users/filter-options`, `/users/invitation-options` e `/users/{id}/transfer-options` passam ao `users-api`.
