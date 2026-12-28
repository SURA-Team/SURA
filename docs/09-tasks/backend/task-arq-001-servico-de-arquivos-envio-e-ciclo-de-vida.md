---
tipo: task
status: aprovado
identificador: TASK-ARQ-001
modulo: arquivos
area: backend
atualizado_em: 2026-12-04
aprovado_por: Henrique Gravi
aprovado_em: 2026-10-13
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/arquivos
  - execucao/concluida
execucao: concluida
---

# TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos

## Objetivo

Implementar no Serviço de Arquivos o envio em duas etapas, a emissão de URLs assinadas de leitura e a limpeza de arquivos órfãos.

## Contexto

Módulo de Arquivos. O [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) define o fluxo que Estrutura Organizacional passa a consumir, e o [ADR-003](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) já havia fixado buckets privados e URLs assinadas.

Esta é a primeira task do módulo de Arquivos, que ainda não possui documentação própria.

O desenvolvimento pode seguir no ambiente local do [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md). A implantação nos ambientes na nuvem depende da [TASK-INFRA-005](../infraestrutura/task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), que cria as contas onde ficam os buckets.

## Escopo

- Criar o registro do arquivo e devolver URL assinada de escrita e `fileId`;
- validar tipo e tamanho na criação do registro;
- emitir URL assinada de leitura com validade de 15 minutos;
- rotina diária que remove arquivos sem vínculo há mais de 24 horas;
- manter metadados, vínculos e autorização no banco do serviço.

## Fora do escopo

- Consumo pelo módulo de Estrutura Organizacional, tratado na [TASK-ORG-001](task-org-001-foto-da-propriedade-por-filed.md);
- quarentena, verificação de conteúdo e antimalware, decididas pelo [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) e tratadas na [TASK-ARQ-002](task-arq-002-quarentena-e-verificacao-de-conteudo.md);
- conversão de HEIC para JPEG, que pelo [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) faz parte da verificação da quarentena e passou para a [TASK-ARQ-002](task-arq-002-quarentena-e-verificacao-de-conteudo.md) por decisão de Eduardo Kipper na revisão técnica desta Task;
- envio pelo aplicativo, tratado na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md).

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA, seção 6.2](../../02-arquitetura/hld/hld-geral-sura.md#62-arquivos).

## Dependências

Bloqueada por:

- [TASK-DOC-033 — Elaborar o contrato OpenAPI do Serviço de Arquivos](../documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md), que define as rotas;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o armazenamento compatível com S3 na máquina local;
- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](../infraestrutura/task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md) e [TASK-INFRA-010 — Provisionar os buckets de arquivos por ambiente](../infraestrutura/task-infra-010-provisionar-buckets-de-arquivos.md), para a implantação nos ambientes na nuvem.

Desbloqueia:

- [TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos](task-arq-002-quarentena-e-verificacao-de-conteudo.md), que altera o fluxo entregue aqui;
- [TASK-ORG-001 — Vincular a foto da propriedade por `photoFileId`](task-org-001-foto-da-propriedade-por-filed.md), que consome o serviço.

## Requisitos técnicos

| Item | Valor |
|---|---|
| Tipos aceitos | JPEG, PNG, WebP e HEIC |
| Tamanho máximo | 10 MB |
| URL de leitura | 15 minutos |
| Janela do órfão | 24 horas |

- O binário não trafega pelos contêineres do serviço: vai direto ao armazenamento de objetos pela URL assinada;
- a autorização do acesso ao arquivo é do Serviço de Arquivos, e não do consumidor.

## Critérios de aceite

- [x] A criação do registro devolve `fileId` e uma URL assinada de escrita.
- [x] Um envio de arquivo acima de 10 MB é recusado.
- [x] Um envio de tipo não aceito é recusado com HTTP 400 e `VALIDATION_ERROR`.
- [x] A URL assinada de leitura deixa de funcionar após 15 minutos.
- [x] O bucket não permite acesso público, verificado por requisição sem assinatura.
- [x] Um arquivo sem vínculo há mais de 24 horas é removido pela rotina, e um vinculado não é.
- [x] Um arquivo criado há menos de 24 horas e ainda sem vínculo permanece.

## Pendências

> **PENDENTE:** o módulo de Arquivos ainda não possui HLD próprio. O escopo acima decorre do ADR-015 e do ADR-003, e as rotas estão no [contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), elaborado na [TASK-DOC-033](../documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md). O módulo já tem o [Overview de Arquivos](../../03-modulos/arquivos/README.md).
