---
tipo: task
status: rascunho
identificador: TASK-ORG-003
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-003 — Exportação CSV localizada com auditoria

## Objetivo

Fazer `GET /sectors/report` devolver diretamente um CSV que abra no Excel em português do Brasil, sob permissão e com registro de auditoria.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) troca o CSV embrulhado em JSON por um download HTTP convencional, e fixa o formato exato que o Excel brasileiro lê sem etapa de importação.

Exportação é saída de dado organizacional em massa, e por isso gera evento de auditoria.

## Escopo

- Responder `text/csv; charset=utf-8` com `Content-Disposition`;
- aplicar o formato localizado;
- exigir a permissão `structures.sectors.read`;
- emitir evento de auditoria com usuário, instante, filtros aplicados e número de linhas;
- manter o envelope JSON nas respostas de erro.

## Fora do escopo

- Recebimento e gravação do arquivo no cliente, tratados na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- geração assíncrona com URL temporária, adiada pelo ADR-018;
- retenção do evento, tratada pelo [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) e pela [TASK-INFRA-001](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md).

## Regras e referências

- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `exportSectorsReport`.

## Requisitos técnicos

| Item | Valor |
|---|---|
| Separador de coluna | Ponto e vírgula |
| Codificação | UTF-8 com marca de ordem de byte |
| Aspas | Duplas, com duplicação interna |
| Data | `dd/MM/aaaa` |
| Separador decimal | Vírgula |
| Cabeçalhos e valores | Português do Brasil |

O evento de auditoria entra na categoria de segurança do ADR-008 e é retido por cinco anos.

## Critérios de aceite

- [ ] A resposta de sucesso tem `Content-Type: text/csv; charset=utf-8` e `Content-Disposition` com nome de arquivo.
- [ ] Os três primeiros bytes do corpo são a marca de ordem de byte de UTF-8.
- [ ] O arquivo baixado abre no Excel em português com colunas separadas e acentos corretos.
- [ ] Um valor contendo ponto e vírgula é entregue entre aspas duplas, sem quebrar a coluna.
- [ ] Um valor contendo aspas duplas tem as aspas duplicadas.
- [ ] As datas aparecem em `dd/MM/aaaa` e os decimais com vírgula.
- [ ] Uma requisição sem `structures.sectors.read` retorna HTTP 403 com `FORBIDDEN` e corpo JSON.
- [ ] Um parâmetro de consulta inválido retorna HTTP 400 com `VALIDATION_ERROR` e corpo JSON, e não CSV.
- [ ] Toda exportação bem-sucedida gera evento de auditoria com usuário, instante, filtros e número de linhas.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
