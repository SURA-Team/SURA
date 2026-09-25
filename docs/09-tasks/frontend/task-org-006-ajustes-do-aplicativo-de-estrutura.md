---
tipo: task
status: rascunho
identificador: TASK-ORG-006
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional

## Objetivo

Adequar as telas de Estrutura Organizacional ao envio de foto em duas etapas, à presença multivalorada, ao controle otimista por `ETag`, ao download do relatório e à renomeação de cargos.

## Contexto

Módulo de Estrutura Organizacional, aplicativo React Native. Quatro decisões aprovadas em 2026-09-23 incidem sobre as mesmas telas, e por isso os ajustes ficam em uma única entrega.

As telas foram construídas sobre um mock que divergia do backend pretendido em todos esses pontos: a foto era uma URI local, a presença era valor único, não havia controle de concorrência e o CSV vinha dentro de JSON.

## Escopo

| Origem | Ajuste |
|---|---|
| [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Enviar a foto em duas etapas e passar `photoFileId` no cadastro; exibir a partir de `photoUrl` |
| [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | Exibir `presence` como lista; enviar a lista completa de `sectorIds`; guardar o `ETag` e tratar o HTTP 412 |
| [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | Baixar o relatório com o cabeçalho `Authorization` e entregar o arquivo a partir da resposta |
| [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | Consumir `/job-titles` e renomear `role` para `jobTitle` nas telas |

## Fora do escopo

- Implementação no backend, tratada nas tasks `TASK-ORG-001` a `TASK-ORG-005`;
- migração para `camelCase` e `/api/v1`, tratada na [TASK-AUTH-024](task-auth-024-acompanhar-migracao-no-aplicativo.md);
- desenho das telas, que não é alterado por estas decisões.

## Regras e referências

- Os quatro ADRs citados no escopo, todos com `status: aprovado`;
- [Fluxos principais do usuário de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), atualizado pela [TASK-DOC-022](../documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Requisitos técnicos

- A URL de leitura da foto vale 15 minutos e não deve ser cacheada além disso;
- ao receber HTTP 412, o aplicativo recarrega a propriedade e apresenta ao usuário o que mudou, antes de tentar de novo;
- a substituição de setores envia sempre o conjunto completo, e não a diferença;
- o download do relatório não usa navegação direta do navegador.

## Critérios de aceite

- [ ] O cadastro de propriedade envia a foto ao Serviço de Arquivos antes de salvar e passa `photoFileId`.
- [ ] A foto exibida vem de `photoUrl`, e não de URI local.
- [ ] Uma propriedade sem foto é exibida sem erro.
- [ ] A presença do setor é exibida como lista, e um setor sem vínculo aparece com lista vazia.
- [ ] A edição de setores envia a lista completa de `sectorIds`.
- [ ] O aplicativo guarda o `ETag` da leitura e o envia em `If-Match`.
- [ ] Ao receber HTTP 412, o aplicativo recarrega a propriedade e não sobrescreve a alteração de outra pessoa.
- [ ] O relatório é baixado com o cabeçalho `Authorization` e salvo a partir da resposta, sem token em URL.
- [ ] O arquivo salvo abre no Excel em português com colunas e acentos corretos.
- [ ] As telas consomem `/job-titles` e nenhuma referência a `role` permanece no contexto de cargo.

## Pendências

Nenhuma.

---

**Área:** [Frontend](../../../docs/00-governanca/areas/area-frontend.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
