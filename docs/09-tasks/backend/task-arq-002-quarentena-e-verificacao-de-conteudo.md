---
tipo: task
status: aprovado
identificador: TASK-ARQ-002
execucao: concluida
modulo: arquivos
area: backend
atualizado_em: 2026-12-04
aprovado_por: Henrique Gravi
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos

## Objetivo

Implementar a quarentena do arquivo enviado, a validação de conteúdo real, limites e dimensões, o reprocessamento da imagem e a varredura antimalware assíncrona, liberando o arquivo apenas após aprovação.

## Contexto

Módulo de Arquivos. O [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) fecha a lacuna que o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) tinha deixado: declarar o tipo no envio não prova o conteúdo, e o arquivo, uma vez dentro, circula por URL assinada.

Esta task altera o fluxo entregue pela [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md): entre gravar e servir passa a existir um estado intermediário.

A varredura antimalware depende da [TASK-INFRA-006](../infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md), que escolhe, contrata e disponibiliza o serviço e documenta a integração. O serviço de varredura é externo ao SURA, e o fornecedor e a forma de integração ainda não foram escolhidos. Por isso, a simulação segue a seção "Dependência externa sem integração definida" do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

Para que o fluxo de quarentena possa ser desenvolvido e verificado no [ambiente de desenvolvimento local](../../02-arquitetura/hld/hld-geral-sura.md#83-ambiente-de-desenvolvimento-local) antes da contratação, esta Task aplica essa seção: uma interface de varredura no Serviço de Arquivos, com uma implementação simulada para o ambiente local. A integração com o serviço real fica fora desta Task.

## Escopo

- Estado de quarentena: arquivo gravado, sem emissão de URL assinada de leitura;
- validação do conteúdo real pelos bytes, sem confiar em extensão nem em `Content-Type`;
- validação de tamanho e de dimensões da imagem;
- reprocessamento e conversão para o formato padronizado, descartando metadados, incluindo a conversão de HEIC para JPEG, que passou da [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) para esta Task por decisão de Eduardo Kipper na revisão técnica daquela Task;
- interface de varredura no Serviço de Arquivos, pela qual o fluxo de quarentena solicita a varredura e recebe o resultado, sem conhecer o serviço que a executa;
- implementação simulada da interface de varredura, para o ambiente de desenvolvimento local, configurável para aprovar, reprovar, não responder ou ficar indisponível;
- varredura antimalware assíncrona do arquivo resultante, por meio da interface de varredura;
- liberação após aprovação;
- remoção do que for reprovado, inválido ou sem resultado, com evento de segurança quando couber.

## Fora do escopo

- Envio em duas etapas e limpeza de órfãos, entregues na TASK-ARQ-001;
- exibição do estado "em verificação" na interface, tratada na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- escolha e contratação do serviço de varredura, que é decisão operacional e não de arquitetura, tratadas na TASK-INFRA-006;
- implementação da interface de varredura para o serviço real escolhido na TASK-INFRA-006 e verificação do fluxo contra ele;
- validação própria de tipos de arquivo que ainda não existem no SURA.

## Regras e referências

- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), quanto ao evento de segurança;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), seção "Dependência externa sem integração definida";
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.4, quanto aos limites de uso de simulações, e seção 8.3, quanto ao ambiente local.

## Dependências

Bloqueada por:

- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), cujo fluxo esta task altera;
- [TASK-DOC-033 — Elaborar o contrato OpenAPI do Serviço de Arquivos](../documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md), que registra os estados do arquivo e os limites de dimensões;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), onde a implementação simulada é executada.

A [TASK-INFRA-006 — Definir e contratar o serviço de varredura antimalware](../infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md) deixa de bloquear esta Task e passa a bloquear a implementação da interface de varredura para o serviço real, fora deste escopo.

## Requisitos técnicos

| Situação | Tratamento |
|---|---|
| Reprovado pela varredura | Removido e registrado como evento de segurança |
| Conteúdo inválido, fora dos limites ou não convertível | Removido, com erro devolvido ao consumidor (ver a decisão abaixo dos critérios de aceite) |
| Sem resultado da varredura em 15 minutos | Tratado como reprovado e removido |

- O modo é *fail closed*: ausência de resultado nunca libera o arquivo;
- o evento de segurança registra o fato, o usuário e o motivo, e nunca o arquivo;
- o estado de quarentena é distinguível de "enviado e não vinculado", para que a rotina de órfãos não o remova antes da hora;
- o reprocessamento descarta metadados EXIF, incluindo geolocalização;
- o HEIC original não é preservado;
- o fluxo de quarentena depende somente da interface de varredura, e a implementação usada é escolhida por variável de ambiente;
- a implementação simulada é exclusiva do ambiente de desenvolvimento local e não pode ser selecionada por configuração destinada a homologação ou produção;
- sem implementação de varredura configurada, nenhum arquivo é liberado.

## Critérios de aceite

- [x] Um arquivo recém-enviado não recebe URL assinada de leitura enquanto estiver em quarentena.
- [x] Um arquivo renomeado para `.jpg` cujo conteúdo não é imagem é removido na quarentena, passa à situação `removed`, nunca recebe URL assinada de leitura e tem o motivo registrado no log técnico.
- [x] Uma imagem com dimensões acima do limite é recusada.
- [x] Um HEIC válido é convertido para JPEG, e o arquivo servido não contém metadados EXIF do original.
- [x] Um HEIC enviado é armazenado como JPEG, e o original não permanece no bucket.
- [x] Com a varredura simulada aprovando, o arquivo passa a receber URL assinada de leitura.
- [x] Com a varredura simulada reprovando, o arquivo é removido e gera evento de segurança com usuário e motivo.
- [x] Com a varredura simulada sem responder, o arquivo é removido após 15 minutos.
- [x] Com a varredura simulada indisponível, nenhum arquivo é liberado.
- [x] Nenhum evento de auditoria contém o conteúdo do arquivo.
- [x] A rotina de limpeza de órfãos não remove arquivo que esteja em quarentena há menos de 24 horas.
- [x] Trocar a implementação de varredura altera apenas a variável de ambiente, sem mudança no fluxo de quarentena.
- [x] Nenhum arquivo de configuração de homologação ou produção seleciona a implementação simulada.

> **Decisão de execução (Henrique Gravi, 2026-10-18):** o critério original, "recusado com HTTP 400 e `VALIDATION_ERROR`", foi reescrito conforme a proposta de Eduardo Kipper na revisão do PR irmão. A recusa por conteúdo acontece na quarentena, depois do envio direto ao armazenamento ([ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)), quando já não há requisição HTTP do consumidor a responder. O critério reescrito cobre o desfecho "removido imediatamente" do [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md). A parte "com erro devolvido ao consumidor" da tabela de requisitos técnicos fica coberta pela pendência já registrada no contrato de Arquivos (`x-sura-pendencias`): definir como o motivo da remoção é informado ao consumidor, já que a reprovação é assíncrona. O critério de informar o consumidor entra na Task que alterar o contrato.

## Pendências

> **RESOLVIDA NO CONTRATO:** o contrato de Arquivos aprovado em 2026-10-13 já fixa largura e altura de no máximo 8000 px, sem mínimo, por decisão de Eduardo Kipper de 2026-10-06. Texto original da pendência: definir no contrato do Serviço de Arquivos os limites de dimensões aceitos para imagens. O ADR-023 exige a validação, mas não fixa os valores numéricos; esta task não deve escolhê-los silenciosamente. O registro é tratado na [TASK-DOC-033](../documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md).

> **PENDENTE:** criar a Task que implementa a interface de varredura para o serviço escolhido na TASK-INFRA-006 e verifica contra ele os critérios de aprovação, reprovação, ausência de resultado e indisponibilidade. Eduardo Kipper cria essa Task depois da entrega de 23/10/2026. Pela seção 5.4 do HLD geral e pelo limite de uso 3 do ADR-021, o resultado obtido contra a simulação não satisfaz sozinho um critério que dependa do serviço real, e o arquivo não pode ser liberado fora do ambiente local antes dessa verificação.

> **PENDENTE:** definir como o Serviço de Arquivos sabe que o envio terminou, o gatilho que inicia a verificação da quarentena. O binário vai direto ao armazenamento pela URL assinada ([ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)), e nenhum documento aprovado define esse gatilho. Como mecanismo provisório, a rotina `verify_quarantine` procura os envios concluídos a cada execução (polling); ela continua necessária para o prazo de 15 minutos. A conversão de HEIC, antes isolada, foi absorvida pelo reprocessamento da quarentena, que vale para toda imagem. Alternativas a decidir: notificação de evento do bucket; operação síncrona de "envio concluído" chamada pelo cliente, que muda o contrato e também permitiria devolver ao consumidor o motivo da recusa (ver a decisão sobre o critério do HTTP 400); ou manter a rotina.

> **PENDENTE (resolvida em parte):** definir como a URL assinada de escrita deixa de valer depois do envio. O ponto foi levantado na revisão de código da TASK-ARQ-001. Com os buckets separados implementados no PR de código, a URL de escrita só alcança a chave do envio no bucket de quarentena, e o reenvio durante a validade não altera o conteúdo reprocessado, o varrido nem o liberado. Essa resolução depende do registro dos buckets separados (pendência abaixo). Continua pendente definir se um reenvio depois da verificação deve disparar uma nova verificação ou ser ignorado, e se a URL deve ser invalidada após o primeiro envio.

> **PENDENTE (levantada na execução):** a separação do conteúdo em dois buckets, um de quarentena e outro de liberados, foi implementada no PR de código, mas não está registrada em documento aprovado. O ADR-023 define a quarentena como situação do arquivo, sem dizer onde o conteúdo fica. Avaliar registro em ADR, junto com a política de ciclo de vida do bucket de quarentena no provedor de nuvem.

> **PENDENTE (levantada na execução):** o "formato padronizado" do reprocessamento não está definido para PNG e WebP. O PR de código reprocessa toda imagem para JPEG, o que descarta a transparência do PNG.
