---
tipo: task
status: rascunho
identificador: TASK-ORG-003
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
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
- retenção do evento, tratada pelo [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) e pela [TASK-INFRA-001](../../../docs/09-tasks/infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md).

## Regras e referências

- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `exportSectorsReport`.

## Dependências

Bloqueada por:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), porque a verificação de `structures.sectors.read` depende da resolução de permissões pela Auth API, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

## Estado da entrega

O código está na branch `backend/task-org-003-exportacao-csv-localizada`, empilhada sobre a da [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md). PR de código: [SURA#61](https://github.com/SURA-Team/SURA/pull/61). Este rascunho **prepara a conclusão, mas não a registra**: ficam desmarcados o critério do Excel (conferência manual) e o das datas e decimais (sem coluna que os use).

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

- [x] A resposta de sucesso tem `Content-Type: text/csv; charset=utf-8` e `Content-Disposition` com nome de arquivo.
- [x] Os três primeiros bytes do corpo são a marca de ordem de byte de UTF-8.
- [ ] O arquivo baixado abre no Excel em português com colunas separadas e acentos corretos. *Não verificado: precisa de conferência manual no Excel.*
- [x] Um valor contendo ponto e vírgula é entregue entre aspas duplas, sem quebrar a coluna.
- [x] Um valor contendo aspas duplas tem as aspas duplicadas.
- [ ] As datas aparecem em `dd/MM/aaaa` e os decimais com vírgula. *Não cumprido: o relatório de setores não tem coluna de data nem decimal; o formato existe em `csv_report.py`, coberto por teste unitário, e nenhuma coluna o usa.*
- [x] Uma requisição sem `structures.sectors.read` retorna HTTP 403 com `FORBIDDEN` e corpo JSON.
- [x] Um parâmetro de consulta inválido retorna HTTP 400 com `VALIDATION_ERROR` e corpo JSON, e não CSV.
- [x] Toda exportação bem-sucedida gera evento de auditoria com usuário, instante, filtros e número de linhas.

## Pendências

As pendências abaixo foram encontradas na implementação. Para cada uma, a coluna da direita diz se a entrega de outra Task a resolve.

| Pendência | O que a destrava | Resolvida por outra Task? |
|---|---|---|
| Coluna **Colaboradores** sai vazia: a contagem de colaboradores por setor não existe no contrato de Usuários | Contagem por setor no contrato de Usuários, decisão de Eduardo Kipper, e entrega na [TASK-USER-003](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md); o consumo fica na [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) | **Não só pelas Tasks atuais:** a TASK-ORG-005 consome a contagem por propriedade e a TASK-USER-003 a entrega por propriedade; a contagem **por setor** é a mesma pendência da TASK-ORG-005 e continua sem Task que a inclua. |
| Coluna **Propriedades** sai vazia: o contrato não diz como derivar a quantidade de propriedades de um setor a partir dos vínculos por tipo de propriedade | Decisão sobre o significado de `propertiesCount` no contrato (quantas propriedades dos tipos onde o setor está vinculado) | **Não:** os vínculos por tipo vieram da [TASK-ORG-002](../../../docs/09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md), mas nenhuma Task define o cálculo; precisa de decisão e de Task própria. |
| **Autenticação do download** acionado direto pelo navegador, sem `Authorization` (`x-sura-pendencia` do contrato) | Decisão no contrato `exportSectorsReport` | **Não:** nenhuma Task existente a trata; a [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) depende dela para o cliente. |
| **Codificação para abrir direto no Excel** (`x-sura-pendencia`) | Confirmação do Eduardo de que UTF-8 com BOM e `;` bastam | **Não:** é confirmação no contrato, não entrega de Task. |
| **Neutralização de fórmulas** (apóstrofo antes de `=`, `+`, `-`, `@`): escolha da implementação, sem fonte aprovada | Revisão do Eduardo; se aprovada, vira requisito do [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | **Não:** pede decisão, possivelmente ajuste do ADR-018. |
| Permissão `structures.sectors.read` verificada contra resolução real | [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) | **Sim:** a TASK-AUTH-018 é a dependência declarada; o 403 foi testado contra resolvedor simulado. |
