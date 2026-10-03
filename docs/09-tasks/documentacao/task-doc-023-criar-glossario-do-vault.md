---
tipo: task
status: aprovado
identificador: TASK-DOC-023
area: documentacao
atualizado_em: 2026-10-03
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
---

# TASK-DOC-023 — Criar o glossário do vault

## Objetivo

Criar `docs/00-governanca/glossario.md` e registrar nele os termos cuja confusão já produziu decisão arquitetural.

## Contexto

Área de Governança. O glossário é citado por ADRs aprovados e não existe. O caso que o tornou necessário está no [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md): o termo `role` designava ao mesmo tempo o cargo organizacional e o papel de autorização, e desfazer essa colisão exigiu renomear quatro elementos do contrato público.

Com o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), papel e cargo passaram a ter o **mesmo dono**, Estrutura Organizacional. Dois conceitos vizinhos no mesmo módulo são justamente os que voltam a se confundir.

## Escopo

Termos a registrar, cada um com definição, termo em inglês usado nos contratos e o documento que o define:

| Termo | Origem |
|---|---|
| Papel de autorização (`role`) | [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Cargo (`jobTitle`) | [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) |
| Permissão e escopo (`permission`, `scope`) | [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |
| Sessão, access token e refresh token | [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Propriedade, setor e presença | [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) |
| Mock de cliente e mock de dependência | [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) |

O glossário registra **apenas** termos já definidos por documento aprovado, apontando para a fonte. Ele não cria definição nova nem substitui a fonte.

## Fora do escopo

- Termos de negócio ainda não definidos por documento aprovado;
- vocabulário de identificadores e taxonomia de módulos, que o HLD geral registra como decisão pendente;
- tradução de termos da interface, que pertence ao guia de conteúdo de UX.

## Regras e referências

- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), quanto a propriedades, tags e links;
- [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md), seção 10;
- ADRs citados no escopo.

## Entregáveis

`rascunhos/00-governanca/glossario.md`, com bloco de propriedades completo e rodapé para o mapa de Governança, além do registro do documento no [Mapa das áreas](../../00-governanca/areas/README.md).

## Critérios de aceite

- [x] O glossário existe em `rascunhos/00-governanca/glossario.md`, com `tipo: governanca` e as tags correspondentes.
- [x] Cada termo traz definição, o termo usado nos contratos e o link para o documento que o define.
- [x] `role` e `jobTitle` aparecem lado a lado, com a distinção explícita e a menção de que têm o mesmo dono.
- [x] Nenhum termo é definido pelo próprio glossário sem fonte aprovada.
- [x] Termos cuja fonte ainda está em elaboração são identificados como tal.
- [ ] O glossário é citado no [Mapa das áreas](../../00-governanca/areas/README.md).
- [x] Os links relativos resolvem a partir de `docs/00-governanca/`.

## Pendências

> **PENDENTE:** o critério "O glossário é citado no Mapa das áreas" e o rodapé para o mapa de Governança, pedido em Entregáveis, contrariam a [seção 5.2 das Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md#52-navegação-por-área-e-por-módulo), que descontinuou os mapas de área e de módulo e proíbe criar ou restaurar esses links. O critério permanece desmarcado e a Task não recebe `execucao: concluida` até a decisão de quem aprovou a Task, Eduardo Kipper: revisar a Task para retirar o critério ou mantê-lo.

> **PENDENTE:** o primeiro critério exige o glossário em `rascunhos/00-governanca/glossario.md`, enquanto a [seção 11 do Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md#11-tasks-aprovadas-antes-deste-guia) prevê a promoção para `docs/` antes do pull request. Por decisão do responsável, Guilherme Fischer, em 2026-10-03, o glossário foi elaborado em `rascunhos/` e a promoção para `docs/00-governanca/glossario.md` fica a cargo dele, após a aprovação.

> **PENDENTE:** propriedade, setor e a definição complementar de cargo usam como fonte as Regras de negócio de Estrutura Organizacional, em revisão, e estão marcados no glossário como fonte em revisão, conforme o critério sobre fontes em elaboração.

---

**Área:** [Governança](../../00-governanca/areas/area-governanca.md)
