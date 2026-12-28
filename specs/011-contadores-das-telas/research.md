# Pesquisa: Contadores e dados agregados das telas

**Data**: 2026-12-18 | **Plano**: [plan.md](plan.md)

Cada item é uma decisão do Tech Lead, em modo direto, para veto. Não há `[NEEDS CLARIFICATION]` em aberto.

## D1 — Uma operação de contagem por cargo em Usuários

- **Decisão:** `countJobTitleUserLinks` (`GET /users/job-title-link-counts`): até 100 `jobTitleId`, `sectorId` opcional. Devolve, por cargo, `linkedUsersCount` e `propertiesCount`.
- **Motivo:** quem ocupa o cargo é dado de Usuários (ADR-016, DEC-068 q2), e Estrutura não lê o banco dele (ADR-001). A mesma operação serve o card da lista, o "Resumo do cargo", o indicador e "Cargos do setor" (com `sectorId`).
- **Alternativas:** uma operação por tela (4 rotas, mais contrato); contar pelos `listUsers` (consulta por cargo, N+1).
- **Como desfazer:** remover a rota e os campos. Nada é gravado.

## D2 — O indicador "Colaboradores" é uma soma

- **Decisão:** a soma dos `linkedUsersCount` dos cargos do resultado da busca e dos filtros. Os ids saem do banco de Estrutura (sem paginação) e a consulta vai em lotes de 100, em paralelo.
- **Motivo:** o vínculo oficial é um só por pessoa (`getUserOfficialLink`), então a pessoa conta uma vez. O "uma vez por propriedade" da spec vale para a contagem da propriedade, não para o cargo. FR-011.
- **Alternativas:** operação que devolve o total distinto (mais rota para o mesmo número).
- **Como desfazer:** acrescentar a operação do total; o campo do contrato não muda.

## D3 — `null` é indisponível; omitido é fora do alcance

- **Decisão:**
  - Usuários fora do ar, lento ou com circuit breaker aberto: o campo vem `null` (nunca 0).
  - Usuários recusa com `FORBIDDEN` porque `users.links.read` vale só com o escopo `property`: o `org-api` **omite** o campo.
  - O restante da resposta segue normal.
- **Motivo:** FR-004 e FR-009. O aplicativo precisa distinguir "tente de novo" de "esta pessoa não vê esse número" (DEC-067 q3), e os campos de contagem que já existem usam `null` para indisponível (`Sector.collaboratorsCount`).
- **Alternativas:** um campo `scope` por número (mais campos, sem ganho).
- **Como desfazer:** trocar a omissão por um campo.

## D4 — Corrigir o contrato de `Property.collaboratorsCount`

- **Decisão:** o campo passa a `nullable`; nenhuma linha de código muda, porque `property_service.py` já devolve `None` quando Usuários não responde.
- **Motivo:** FR-010. O contrato dizia inteiro, e o código divergia dele; "quando o código divergir do contrato, a divergência é trabalho" (AGENTS.md). Só o contrato é ajustado: o app não deixa de receber o campo, que já podia ser `null`.
- **Como desfazer:** reverter a linha do contrato.
- **Teste de mão única:** não altera dado salvo nem remove campo; o valor `null` já era devolvido. Sem ADR.

## D5 — Avatares do card da propriedade

- **Decisão:** `listPropertyUserPreviews` (Usuários, `users.users.read`, até 100 propriedades, `limit` 3, em ordem alfabética do nome). O `org-api` a chama uma vez por página de `listProperties`, com o token de quem consulta, e devolve `collaboratorPreviews`.
- **Motivo:** FR-016, FR-017 e FR-002 (uma consulta por página). O escopo é avaliado por Usuários, que é quem conhece a matriz dele. O item traz só `id` e `name`.
- **Casos:** sem `users.users.read` → `FORBIDDEN` → campo omitido; Usuários fora → campo omitido, e `collaboratorsCount` `null` dá o "Colaboradores indisponíveis"; propriedade fora do alcance → sem item → campo omitido; sem colaboradores → `collaboratorsCount` 0 e campo omitido ("Nenhum colaborador").
- **Alternativas:** `listUsers` por propriedade (N+1); `listPropertyLinkedUsers` por propriedade (N+1).
- **Como desfazer:** remover o campo; o card mostra só o número.

## D6 — "Colaboradores vinculados" no detalhe do cargo

- **Decisão:** `getJobTitle` traz `linkedUsers` com até 3 pessoas e `totalCount`, de `listJobTitleUserPreviews` (operação interna nova de Usuários), chamada com o token de quem consulta. Estrutura troca o `propertyId` pelo nome da propriedade.
- **Motivo:** FR-006, FR-015 e FR-017. `listUsers` não serve: o convite já grava o vínculo em `user_official_links`, e a lista traz os convidados (achado da análise de 2026-12-18). Usuários é quem conhece o escopo de `users.users.read`, então é ele que omite o total.
- **Casos:** sem `users.users.read` → campo omitido (a seção não aparece); só escopo `property` → pessoas no alcance, sem `totalCount`; Usuários fora → `linkedUsers` `null` (CARG 11.04, **Tentar novamente** repete `getJobTitle`).
- **Limite conhecido:** **Ver todos (N)** abre `listUsers`, que também mostra convidados. Pendência da PO no `plan.md`.
- **Alternativas:** `listUsers` com três filtros de situação (três chamadas e sem total confiável); o app montar a prévia (teria de saber o escopo).
- **Como desfazer:** remover o campo e a rota.

## D7 — "Gestão por unidade"

- **Decisão:** `listSectorPropertyManagement` (`GET /sectors/{id}/property-management`). Passos:
  1. propriedades dos tipos de `presence` do setor, filtradas por situação (`all` por padrão), região e escopo;
  2. principal do setor em cada uma, da tabela própria de responsáveis (SPEC-009 e SPEC-013);
  3. nomes por `lookupUsersByIds`, em lotes;
  4. busca em memória pelo nome da propriedade ou do principal; ordem pelo nome da propriedade; página;
  5. `teamCount` só da página, por `countSectorUserLinks` (até 100 propriedades).
- **Motivo:** FR-012 e FR-013. A busca cruza o nome da propriedade (Estrutura) e o do responsável (Usuários), e por isso não cabe em SQL. A lista de hotéis de um setor é de dezenas.
- **Casos:** Usuários fora → nomes omitidos, busca só pelo nome da propriedade, `teamCount` `null` (aviso do SET 11.02); sem principal → `primaryManager` omitido; propriedade sem colaboradores → `teamCount` 0.
- **Como desfazer:** busca só pelo nome da propriedade; o resto não muda.

## D8 — Reaproveitar o cliente de Usuários

- **Decisão:** as novas chamadas entram em `users_api_collaborator_counter`, com o timeout, a retentativa só em leitura, o circuit breaker e a leitura do 403 que ele já tem.
- **Motivo:** o HLD (seção 5.4) e a constituição (IX). Não há cliente novo.

## D9 — Sem banco novo

- **Decisão:** nenhuma migração e nenhum cache. O número é calculado na consulta.
- **Motivo:** a premissa da spec e o estado "Preenchido" (valor da hora da consulta). O cache de contagens que o cliente já usa continua como está.
- **Como desfazer:** acrescentar um cache curto, se a medida de desempenho pedir.

## D10 — Aplicativo

- **Decisão:** componentes dentro das telas atuais (`properties`, `job-titles`, `sectors` e `links`), mostrando o que o servidor devolve. Iniciais de avatar a partir do nome; "—" ou o texto do frame para `null`; campo omitido não reserva espaço (FR-007).
- **Motivo:** VIII.

## D11 — Quantidade de propriedades por tipo

- **Decisão:** `propertiesCount` em `getPropertyTypeSectors`, contado no banco de Estrutura em todas as situações (DEC-067 q1), sem Usuários. Só a história 3 usa; ela espera o merge da SPEC-008.
- **Motivo:** a tela é da SPEC-008 (PR #143), cujo plano não altera contrato; empilhar duplicaria arquivos para 3 frames de P2. O campo é aditivo e não conflita.
- **Como desfazer:** implementar sobre a branch da SPEC-008, em rascunho, com o merge dela por `git merge`.
