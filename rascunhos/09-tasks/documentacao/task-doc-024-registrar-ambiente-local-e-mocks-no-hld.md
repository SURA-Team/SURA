---
tipo: task
status: rascunho
identificador: TASK-DOC-024
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
---

# TASK-DOC-024 — Registrar o ambiente local e os mocks no HLD geral

## Objetivo

Incorporar ao HLD geral do SURA o ambiente de desenvolvimento local e a política de mocks de dependência, hoje ausentes do documento.

## Contexto

Áreas de Arquitetura e Documentação. A [seção 8 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação) descreve apenas os ambientes hospedados na AWS. O ambiente local não aparece em lugar nenhum do acervo — nem sequer na lista de pendências do próprio HLD.

O [ADR-022](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) e o [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) preencheram essa lacuna, e o HLD precisa refleti-la.

## Escopo

No [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md):

- seção 8: acrescentar o ambiente de desenvolvimento local, com suas dependências em contêiner e as diferenças conhecidas em relação à AWS;
- seção 5.4: registrar a política de mocks de dependência como parte da comunicação entre serviços;
- seção 11: acrescentar ADR-021 e ADR-022 à tabela, com situação `Aceito`;
- seção 2: incluir o ambiente local no escopo, que hoje cita apenas desenvolvimento, homologação e produção como ambientes hospedados.

Nos mapas de área:

- registrar ADR-021 e ADR-022 no [mapa Área — Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md);
- referenciar o ADR-022 no [mapa Área — Infraestrutura](../../../docs/00-governanca/areas/area-infraestrutura.md).

## Fora do escopo

- Correções decorrentes dos demais ADRs, tratadas nas `TASK-DOC-019`, `TASK-DOC-020` e `TASK-DOC-021`;
- composição de contêineres em si, tratada na [TASK-INFRA-003](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md);
- glossário, tratado na [TASK-DOC-023](task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [Guia para agentes de IA, seção 4](../../../docs/00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

HLD geral atualizado e mapas de área ajustados, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] A seção 8 do HLD geral descreve o ambiente de desenvolvimento local e suas dependências em contêiner.
- [ ] A seção 8 registra explicitamente o que o ambiente local não reproduz: Object Lock, rotação de segredos, política de rede e escala do cache.
- [ ] A seção 5.4 registra a política de mocks de dependência e a distinção entre mock de cliente e mock de dependência.
- [ ] A seção 2 inclui o ambiente local no escopo.
- [ ] A tabela da seção 11 lista ADR-021 e ADR-022 como `Aceito`.
- [ ] O mapa Área — Arquitetura lista os dois ADRs.
- [ ] O mapa Área — Infraestrutura referencia o ADR-022.
- [ ] Nenhum documento do acervo afirma que os únicos ambientes do SURA são os hospedados na AWS.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md)
