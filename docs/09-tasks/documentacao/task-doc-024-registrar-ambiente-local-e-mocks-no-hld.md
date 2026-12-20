---
tipo: task
status: aprovado
identificador: TASK-DOC-024
execucao: concluida
area: documentacao
atualizado_em: 2026-12-04
aprovado_por: Henrique Gravi
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
---

# TASK-DOC-024 — Registrar o ambiente local e os mocks no HLD geral

## Objetivo

Incorporar ao HLD geral do SURA o ambiente de desenvolvimento local e a política de mocks de dependência, hoje ausentes do documento.

## Contexto

Áreas de Arquitetura e Documentação. A [seção 8 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação) descreve apenas os ambientes hospedados na nuvem. O ambiente local não aparece em lugar nenhum do acervo — nem sequer na lista de pendências do próprio HLD.

O [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) e o [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) preencheram essa lacuna, e o HLD precisa refleti-la.

## Escopo

No [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md):

- seção 8: acrescentar o ambiente de desenvolvimento local, com suas dependências em contêiner e as diferenças conhecidas em relação aos ambientes na nuvem;
- seção 5.4: registrar a política de mocks de dependência como parte da comunicação entre serviços;
- seção 11: acrescentar ADR-021 e ADR-022 à tabela, com situação `Aceito`;
- seção 2: incluir o ambiente local no escopo, que hoje cita apenas desenvolvimento, homologação e produção como ambientes hospedados.

Nos mapas de área:

- ~~registrar ADR-021 e ADR-022 no mapa Área — Arquitetura;~~
- ~~referenciar o ADR-022 no mapa Área — Infraestrutura.~~

> **Retirado:** os mapas de área foram descontinuados pela [seção 5.2 das Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md#52-navegação-por-área-e-por-módulo); retirado por decisão do responsável em 2026-10-03, sujeita à confirmação na revisão do pull request.

## Fora do escopo

- Correções decorrentes dos demais ADRs, tratadas nas `TASK-DOC-019`, `TASK-DOC-020` e `TASK-DOC-021`;
- composição de contêineres em si, tratada na [TASK-INFRA-003](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md);
- glossário, tratado na [TASK-DOC-023](task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [Guia para agentes de IA, seção 4](../../00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

HLD geral atualizado, em `rascunhos/`, espelhando o caminho de destino. Os mapas de área foram retirados do escopo, conforme a seção Escopo.

## Critérios de aceite

- [x] A seção 8 do HLD geral descreve o ambiente de desenvolvimento local e suas dependências em contêiner.
- [x] A seção 8 registra explicitamente o que o ambiente local não reproduz: retenção imutável, rotação de segredos, política de rede e escala do cache.
- [x] A seção 5.4 registra a política de mocks de dependência e a distinção entre mock de cliente e mock de dependência.
- [x] A seção 2 inclui o ambiente local no escopo.
- [x] A tabela da seção 11 lista ADR-021 e ADR-022 como `Aceito`.
- [x] ~~O mapa Área — Arquitetura lista os dois ADRs.~~ **Retirado:** os mapas de área foram descontinuados pela [seção 5.2 das Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md#52-navegação-por-área-e-por-módulo); retirado por decisão do responsável em 2026-10-03, sujeita à confirmação na revisão do pull request.
- [x] ~~O mapa Área — Infraestrutura referencia o ADR-022.~~ **Retirado** pelo mesmo motivo.
- [x] Nenhum documento do acervo afirma que os únicos ambientes do SURA são os hospedados na nuvem.

## Registro de conclusão

Concluída em 2026-10-03 por Henrique Gravi, na branch `docs/task-doc-024-ambiente-local-mocks`, no [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md):

- seção 2: o escopo inclui o ambiente de desenvolvimento local, ao lado dos ambientes hospedados na nuvem;
- seção 5.4: nova subseção "Mocks de dependência", com a distinção entre mock de cliente e mock de dependência, o uso de Prism e Toxiproxy e os limites de uso do ADR-021;
- seção 8.3: nova seção "Ambiente de desenvolvimento local", com as dependências em contêiner e o que não é reproduzido localmente, conforme o ADR-022;
- seção 11: ADR-021 e ADR-022 incluídos como `Aceito`.

Os critérios dos mapas de área foram retirados porque os mapas foram descontinuados. Nenhum documento do acervo afirma que os únicos ambientes do SURA são os hospedados na nuvem.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md)
