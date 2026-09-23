---
tipo: task
status: rascunho
identificador: TASK-DOC-023
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
---

# TASK-DOC-023 — Criar o glossário do vault

## Objetivo

Criar `docs/00-governanca/glossario.md` e registrar nele os termos cuja confusão já produziu decisão arquitetural.

## Contexto

Área de Governança. O glossário é citado por ADRs aprovados e não existe. O caso que o tornou necessário está no [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md): o termo `role` designava ao mesmo tempo o cargo organizacional e o papel de autorização, e desfazer essa colisão exigiu renomear quatro elementos do contrato público.

Com o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), papel e cargo passaram a ter o **mesmo dono**, Estrutura Organizacional. Dois conceitos vizinhos no mesmo módulo são justamente os que voltam a se confundir.

## Escopo

Termos a registrar, cada um com definição, termo em inglês usado nos contratos e o documento que o define:

| Termo | Origem |
|---|---|
| Papel de autorização (`role`) | [ADR-013](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Cargo (`jobTitle`) | [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) |
| Permissão e escopo (`permission`, `scope`) | [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |
| Sessão, access token e refresh token | [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Propriedade, setor e presença | [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) |
| Mock de cliente e mock de dependência | [ADR-021](../../../rascunhos/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), ainda em elaboração |

O glossário registra **apenas** termos já definidos por documento aprovado, apontando para a fonte. Ele não cria definição nova nem substitui a fonte.

## Fora do escopo

- Termos de negócio ainda não definidos por documento aprovado;
- vocabulário de identificadores e taxonomia de módulos, que o HLD geral registra como decisão pendente;
- tradução de termos da interface, que pertence ao guia de conteúdo de UX.

## Regras e referências

- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), quanto a propriedades, tags e links;
- [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md), seção 10;
- ADRs citados no escopo.

## Entregáveis

`rascunhos/00-governanca/glossario.md`, com bloco de propriedades completo e rodapé para o mapa de Governança, além do registro do documento no [Mapa das áreas](../../../docs/00-governanca/areas/README.md).

## Critérios de aceite

- [ ] O glossário existe em `rascunhos/00-governanca/glossario.md`, com `tipo: governanca` e as tags correspondentes.
- [ ] Cada termo traz definição, o termo usado nos contratos e o link para o documento que o define.
- [ ] `role` e `jobTitle` aparecem lado a lado, com a distinção explícita e a menção de que têm o mesmo dono.
- [ ] Nenhum termo é definido pelo próprio glossário sem fonte aprovada.
- [ ] Termos cuja fonte ainda está em elaboração são identificados como tal.
- [ ] O glossário é citado no [Mapa das áreas](../../../docs/00-governanca/areas/README.md).
- [ ] Os links relativos resolvem a partir de `docs/00-governanca/`.

## Pendências

Nenhuma.

---

**Área:** [Governança](../../../docs/00-governanca/areas/area-governanca.md)
