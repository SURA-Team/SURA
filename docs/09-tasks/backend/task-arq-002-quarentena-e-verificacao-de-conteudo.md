---
tipo: task
status: aprovado
identificador: TASK-ARQ-002
modulo: arquivos
area: backend
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos

## Objetivo

Implementar a quarentena do arquivo enviado, a validação de conteúdo real, limites e dimensões, o reprocessamento da imagem e a varredura antimalware assíncrona, liberando o arquivo apenas após aprovação.

## Contexto

Módulo de Arquivos. O [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) fecha a lacuna que o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) tinha deixado: declarar o tipo no envio não prova o conteúdo, e o arquivo, uma vez dentro, circula por URL assinada.

Esta task altera o fluxo entregue pela [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md): entre gravar e servir passa a existir um estado intermediário.

A varredura antimalware depende da [TASK-INFRA-006](../infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md), que escolhe, contrata e disponibiliza o serviço e documenta a integração.

## Escopo

- Estado de quarentena: arquivo gravado, sem emissão de URL assinada de leitura;
- validação do conteúdo real pelos bytes, sem confiar em extensão nem em `Content-Type`;
- validação de tamanho e de dimensões da imagem;
- reprocessamento e conversão para o formato padronizado, descartando metadados;
- varredura antimalware assíncrona do arquivo resultante;
- liberação após aprovação;
- remoção do que for reprovado, inválido ou sem resultado, com evento de segurança quando couber.

## Fora do escopo

- Envio em duas etapas e limpeza de órfãos, entregues na TASK-ARQ-001;
- exibição do estado "em verificação" na interface, tratada na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- escolha e contratação do serviço de varredura, que é decisão operacional e não de arquitetura, tratadas na TASK-INFRA-006;
- validação própria de tipos de arquivo que ainda não existem no SURA.

## Regras e referências

- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), quanto ao evento de segurança;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por:

- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), cujo fluxo esta task altera;
- [TASK-DOC-029 — Elaborar o contrato OpenAPI do Serviço de Arquivos](../documentacao/task-doc-029-elaborar-contrato-openapi-de-arquivos.md), que registra os estados do arquivo e os limites de dimensões;
- [TASK-INFRA-006 — Definir e contratar o serviço de varredura antimalware](../infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md), que disponibiliza a varredura.

## Requisitos técnicos

| Situação | Tratamento |
|---|---|
| Reprovado pela varredura | Removido e registrado como evento de segurança |
| Conteúdo inválido, fora dos limites ou não convertível | Removido, com erro devolvido ao consumidor |
| Sem resultado da varredura em 15 minutos | Tratado como reprovado e removido |

- O modo é *fail closed*: ausência de resultado nunca libera o arquivo;
- o evento de segurança registra o fato, o usuário e o motivo, e nunca o arquivo;
- o estado de quarentena é distinguível de "enviado e não vinculado", para que a rotina de órfãos não o remova antes da hora;
- o reprocessamento descarta metadados EXIF, incluindo geolocalização.

## Critérios de aceite

- [ ] Um arquivo recém-enviado não recebe URL assinada de leitura enquanto estiver em quarentena.
- [ ] Um arquivo renomeado para `.jpg` mas cujo conteúdo não é imagem é recusado com HTTP 400 e `VALIDATION_ERROR`.
- [ ] Uma imagem com dimensões acima do limite é recusada.
- [ ] Um HEIC válido é convertido para JPEG, e o arquivo servido não contém metadados EXIF do original.
- [ ] Um arquivo aprovado pela varredura passa a receber URL assinada de leitura.
- [ ] Um arquivo reprovado é removido e gera evento de segurança com usuário e motivo.
- [ ] Um arquivo sem resultado de varredura após 15 minutos é removido.
- [ ] Nenhum evento de auditoria contém o conteúdo do arquivo.
- [ ] A rotina de limpeza de órfãos não remove arquivo que esteja em quarentena há menos de 24 horas.
- [ ] Com o serviço de varredura indisponível, nenhum arquivo é liberado.

## Pendências

> **PENDENTE:** definir no contrato do Serviço de Arquivos os limites de dimensões aceitos para imagens. O ADR-023 exige a validação, mas não fixa os valores numéricos; esta task não deve escolhê-los silenciosamente. O registro é tratado na [TASK-DOC-029](../documentacao/task-doc-029-elaborar-contrato-openapi-de-arquivos.md).
