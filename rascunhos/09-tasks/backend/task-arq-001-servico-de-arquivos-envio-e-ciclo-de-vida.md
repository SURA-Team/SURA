---
tipo: task
status: rascunho
identificador: TASK-ARQ-001
modulo: arquivos
area: backend
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos

## Objetivo

Implementar no Serviço de Arquivos o envio em duas etapas, a conversão de HEIC na entrada, a emissão de URLs assinadas de leitura e a limpeza de arquivos órfãos.

## Contexto

Módulo de Arquivos. O [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) define o fluxo que Estrutura Organizacional passa a consumir, e o [ADR-003](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) já havia fixado buckets privados e URLs assinadas.

Esta é a primeira task do módulo de Arquivos, que ainda não possui documentação própria.

O desenvolvimento pode seguir no ambiente local do [ADR-022](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md). A implantação nos ambientes AWS depende da [TASK-INFRA-005](../infraestrutura/task-infra-005-contratar-a-aws-e-configurar-as-contas.md), que cria as contas onde ficam os buckets.

## Escopo

- Criar o registro do arquivo e devolver URL assinada de escrita e `fileId`;
- validar tipo e tamanho na criação do registro;
- converter HEIC para JPEG na entrada, armazenando apenas o convertido;
- emitir URL assinada de leitura com validade de 15 minutos;
- rotina diária que remove arquivos sem vínculo há mais de 24 horas;
- manter metadados, vínculos e autorização no banco do serviço.

## Fora do escopo

- Consumo pelo módulo de Estrutura Organizacional, tratado na [TASK-ORG-001](task-org-001-foto-da-propriedade-por-filed.md);
- quarentena, verificação de conteúdo e antimalware, decididas pelo [ADR-023](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) e tratadas na [TASK-ARQ-002](task-arq-002-quarentena-e-verificacao-de-conteudo.md);
- envio pelo aplicativo, tratado na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md).

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA, seção 6.2](../../../docs/02-arquitetura/hld/hld-geral-sura.md#62-arquivos).

## Requisitos técnicos

| Item | Valor |
|---|---|
| Tipos aceitos | JPEG, PNG, WebP e HEIC |
| Tamanho máximo | 10 MB |
| URL de leitura | 15 minutos |
| Janela do órfão | 24 horas |

- O binário não trafega pelos contêineres do serviço: vai direto ao S3 pela URL assinada;
- o HEIC original não é preservado;
- a autorização do acesso ao arquivo é do Serviço de Arquivos, e não do consumidor.

## Critérios de aceite

- [ ] A criação do registro devolve `fileId` e uma URL assinada de escrita.
- [ ] Um envio de arquivo acima de 10 MB é recusado.
- [ ] Um envio de tipo não aceito é recusado com HTTP 400 e `VALIDATION_ERROR`.
- [ ] Um HEIC enviado é armazenado como JPEG, e o original não permanece no bucket.
- [ ] A URL assinada de leitura deixa de funcionar após 15 minutos.
- [ ] O bucket não permite acesso público, verificado por requisição sem assinatura.
- [ ] Um arquivo sem vínculo há mais de 24 horas é removido pela rotina, e um vinculado não é.
- [ ] Um arquivo criado há menos de 24 horas e ainda sem vínculo permanece.

## Pendências

> **PENDENTE:** o módulo de Arquivos não possui Overview, HLD nem contrato OpenAPI em `docs/`. O escopo acima decorre inteiramente do ADR-015 e do ADR-003; as rotas concretas precisam de um contrato que ainda não existe.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Arquivos](../../../docs/00-governanca/areas/modulo-arquivos.md)
