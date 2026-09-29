---
tipo: referencia
status: rascunho
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-09-29
aprovado_por:
aprovado_em:
tags:
  - tipo/referencia
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/documentacao
---

# TASK-DOC-026 — Inventário de referências a RB-GCA

Este é um registro de trabalho da TASK-DOC-026, ainda sem validação humana. Ele identifica onde o padrão antigo aparece antes da conversão dos IDs.

## Método

- Base: branch `docs/task-doc-026-taxonomia-identificadores`, commit `ae29b1c9772583a0cb826955aa683840f6dbd006`.
- Busca literal por `RB-GCA` em todos os 121 arquivos de conteúdo da árvore Git. Os 44 arquivos `.gitkeep` foram ignorados por serem placeholders vazios. A árvore não estava truncada e nenhum arquivo de conteúdo falhou na leitura.
- Contagem de regras feita pelos títulos Markdown iniciados por `### RB-GCA-`, incluindo sufixos simples, letras duplas e sufixos encadeados.

## Resultados

| Arquivo em `docs/` | Ocorrências de `RB-GCA` | Detalhe |
| --- | ---: | --- |
| `03-modulos/estrutura-organizacional/regras-de-negocio.md` | 305 | 304 títulos de regras e 1 pendência textual na linha 1625. |
| `04-contratos/openapi/estrutura-organizacional.openapi.yaml` | 2 | Menções genéricas ao padrão antigo nas linhas 14 e 67. |
| `02-arquitetura/hld/hld-geral-sura.md` | 1 | Divergência registrada na seção 12, linha 327. |
| `09-tasks/documentacao/task-doc-026-unificar-taxonomia-de-identificadores.md` | 6 | A própria task aprovada usa o prefixo antigo nas linhas 21, 25, 33, 35, 60 e 63. |

Total: **314 ocorrências em 4 arquivos**. A matriz de permissões e os casos de uso de Estrutura Organizacional foram lidos na mesma base e não contêm `RB-GCA`.

## Regras a converter

- **304 IDs únicos**, sem títulos duplicados: 41 IDs sem sufixo, 255 com uma letra, 6 com duas letras (`RB-GCA-103-AA` a `RB-GCA-103-AF`) e 2 com sufixo encadeado (`RB-GCA-095-D-A` e `RB-GCA-095-D-B`).
- Números-base de 070 a 115; 080 a 084 não aparecem como títulos de regras.
- A contagem preliminar de 296 regras, registrada em 28/09, não capturava os oito IDs de formato especial acima. **A tabela de correspondência deverá ter 304 linhas**, uma por regra.

## Consequências para a próxima etapa

1. Classificar cada uma das 304 regras pelo módulo dono do dado, seguindo o ADR-001. Definir explicitamente como os sufixos serão representados no novo padrão antes de atribuir qualquer ID.
2. Preparar rascunhos espelhados dos documentos afetados. O contrato e o HLD precisam de atualização. A pendência textual na linha 1625 do documento de regras também precisa ser revista.
3. A busca final exigida pela task — `RB-GCA` apenas na tabela de correspondência — também alcança as seis menções do próprio documento aprovado da task. Preparar a atualização dele em `rascunhos/` ou registrar com Eduardo uma exceção histórica ao critério. Não editar diretamente o documento aprovado em `docs/`.
4. Comparar o texto funcional de todas as regras antes e depois da conversão e verificar que nenhuma referência aponta para ID inexistente.

## Pendência documental

O Overview e os mapas de área/módulo descritos no README não estão presentes na árvore examinada. Eles não foram usados como fonte. Antes de promover este registro, acrescentar o rodapé e os links desses mapas quando existirem.
