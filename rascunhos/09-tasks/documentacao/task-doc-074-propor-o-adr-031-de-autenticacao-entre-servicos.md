---
tipo: task
status: rascunho
identificador: TASK-DOC-074
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
---

# TASK-DOC-074 — Propor o ADR-031 de autenticação entre serviços e rotas internas

## Objetivo

Criar em `rascunhos/` o ADR-031, com status `Proposto`, que define o mecanismo de autenticação entre serviços e a política de exposição das rotas internas por ambiente, e apontar para ele as pendências dos contratos.

## Contexto

Categoria: documentação. Sem módulo específico: afeta todos os serviços. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `SURA` (`origin/dev`).

- A autenticação entre serviços está PENDENTE em todos os contratos e no [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão), seção "Responsabilidades entre serviços", que diz que ela "depende de ADR próprio".
- As rotas internas do `users-api` não exigem principal (`services/users-api/src/users_api/api/routes.py:356-487`).
- As rotas internas do `files-api` respondem 404 fora de `local` e `test` (`services/files-api/src/files_api/api/routes/files.py:96-111`). Isso **impede o vínculo da foto da propriedade e da foto de perfil em homologação e produção**.
- A [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md) trata da comunicação entre serviços.

O próximo identificador livre de ADR é ADR-031.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-074-adr-031-autenticacao-entre-servicos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levantar as lacunas da decisão e levá-las ao Tech Lead como perguntas objetivas, com opções e recomendação, **antes** de escrever o ADR;
- criar `rascunhos/02-arquitetura/adrs/ADR-031-<slug>.md` no modelo da seção 8.7 do [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md), com status `Proposto`, contexto, decisão proposta, consequências e alternativas consideradas;
- definir no ADR o mecanismo de autenticação serviço a serviço e a política de exposição das rotas internas em `local`, `test`, homologação e produção;
- nos contratos afetados e no README dos contratos OpenAPI, substituir a pendência de autenticação entre serviços por referência ao ADR-031, em nova versão em `rascunhos/` quando o documento estiver `aprovado`.

## Fora do escopo

- Aceitar o ADR: a mudança para `Aceito` depende de aprovação humana;
- a implementação, na TASK-USER-034;
- as demais pendências do README dos contratos OpenAPI, tratadas na TASK-DOC-053.

## Regras e referências

- [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão), seção "Responsabilidades entre serviços";
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seção 5.4;
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) e [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml).

## Dependências

- Tech Lead, para responder às perguntas e aprovar o ADR;
- destrava a TASK-USER-034 depois que o ADR-031 for aceito;
- a TASK-DOC-053 usa o ADR-031 para resolver a pendência de autenticação do README dos contratos OpenAPI.

## Critérios de aceite

- [ ] Existe `rascunhos/02-arquitetura/adrs/ADR-031-<slug>.md` com status `Proposto`, bloco de propriedades conforme as Convenções do vault e `aprovado_por` e `aprovado_em` vazios.
- [ ] O ADR descreve o mecanismo de autenticação serviço a serviço e ao menos uma alternativa considerada, com o motivo da escolha.
- [ ] O ADR define a política de exposição das rotas internas em cada ambiente (`local`, `test`, homologação e produção), incluindo as rotas do `users-api` e do `files-api` citadas no contexto.
- [ ] O ADR não traz `PENDENTE` além da própria aprovação: as lacunas foram respondidas pelo Tech Lead antes da escrita.
- [ ] Os contratos afetados e o README dos contratos OpenAPI citam o ADR-031 no lugar da pendência de autenticação entre serviços.

## Pendências

> **PENDENTE:** respostas do Tech Lead às perguntas sobre o mecanismo e a exposição das rotas internas, a registrar no ADR-031.
