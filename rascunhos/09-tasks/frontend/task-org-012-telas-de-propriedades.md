---
tipo: task
status: rascunho
identificador: TASK-ORG-012
execucao:
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-20
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-012 — Implementar as telas de propriedades

## Objetivo

Implementar no aplicativo as telas de lista com busca, cadastro, detalhe, edição e inativação de propriedades, e o vínculo de setores, conforme a FEAT-ORG-001, a FEAT-ORG-002 e a FEAT-ORG-007.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

As telas de Estrutura Organizacional existem no aplicativo React Native sobre um mock, e a [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md) as ajusta à foto em duas etapas, à presença, ao `ETag` e ao relatório. Esta Task completa as telas de propriedades para as operações da [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e da [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md), conforme a especificação da [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md).

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-012-telas-de-propriedades`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Lista de propriedades com busca por nome ou CNPJ, filtros de tipo, região e situação, e paginação;
- cadastro e edição de propriedade, com a foto enviada antes de salvar;
- no cadastro, exigir tipo, nome, CNPJ, situação, CEP, UF, cidade, logradouro e responsável, e deixar opcionais telefone, e-mail, observações e foto (`RN-ORG-198`);
- no cadastro, oferecer somente as situações Ativa e Em implantação (`RN-ORG-199`);
- não exibir o código interno da propriedade em nenhuma tela (`RN-ORG-02`);
- detalhe da propriedade, com situação, responsáveis, setores vinculados e quantidade de colaboradores;
- inativação com confirmação e mensagem de bloqueio quando há usuários vinculados;
- edição dos setores vinculados, enviando a lista completa;
- estados de carregando, vazio, nenhum resultado, erro, sem permissão e conflito de edição.

## O que não deve ser feito (fora do escopo)

- Ajustes de foto, presença, `ETag` e relatório, tratados na TASK-ORG-006;
- histórico e transferência ou inativação de usuários pela propriedade, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md) e [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- especificação de UX/UI produzida pela TASK-UX-011;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-02`, `RN-ORG-198` e `RN-ORG-199` (status: em revisão), com as decisões registradas na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Requisitos técnicos

- A propriedade sem foto ou com o Serviço de Arquivos indisponível é exibida sem erro;
- a quantidade de colaboradores ausente, por indisponibilidade do Serviço de Usuários, não impede a tela;
- ao receber HTTP 412, o aplicativo recarrega a propriedade antes de nova tentativa, conforme a TASK-ORG-006.

## Dependências

Bloqueada por: [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md), [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), [TASK-ORG-014](../backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md), [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md) e [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md).

## Estado da entrega

O código está no [sura-app#32](https://github.com/SURA-Team/sura-app/pull/32), contra a `dev`. Este rascunho **registra uma conclusão parcial**: três critérios estão cumpridos e marcados, e os demais ficam desmarcados pelos motivos indicados em cada um. Por isso a Task não recebe `execucao: concluida`.

O aplicativo consome o contrato pelo serviço real e, para o desenvolvimento sem backend, por um mock de cliente ([ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md)). Os critérios cujo resultado depende da resposta do `org-api` foram verificados só contra esse mock e, pelo limite 3 do ADR-021, ficam desmarcados até a conferência contra o backend. As evidências estão na descrição do sura-app#32.

Em 2026-10-19, o aplicativo foi testado num aparelho físico contra o ambiente local, pelo gateway da [TASK-INFRA-015](../infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md). O login e as permissões funcionaram. O cadastro e a edição pararam porque o `org-api` não implementa `getPropertyFormOptions` nem `listPropertyManagers` (ver [Pendências](#pendências)).

## Critérios de aceite

- [ ] A lista mostra as propriedades ativas e permite buscar por nome e por CNPJ. *Verificado só contra o mock de cliente; falta a conferência contra o `org-api`.*
- [ ] O filtro de situação inativa mostra as propriedades inativas. *Verificado só contra o mock de cliente; falta a conferência contra o `org-api`.*
- [ ] Uma propriedade cadastrada aparece na lista e no detalhe. *Verificado só contra o mock de cliente; contra o `org-api`, o cadastro depende da TASK-ORG-020.*
- [ ] O cadastro com CNPJ duplicado mostra a mensagem de duplicidade. *Verificado só contra o mock de cliente; contra o `org-api`, o cadastro depende da TASK-ORG-020.*
- [x] O cadastro não é enviado sem algum dos campos obrigatórios, e o campo ausente é indicado.
- [x] A situação do cadastro oferece somente Ativa e Em implantação.
- [x] O código interno da propriedade não aparece em nenhuma tela.
- [ ] A inativação pede confirmação e, quando bloqueada, mostra a quantidade de usuários vinculados. *A confirmação e o texto do bloqueio estão implementados e testados; o bloqueio foi verificado só contra o mock de cliente, e o 409 real depende do Serviço de Usuários ([TASK-ORG-005](../backend/task-org-005-consulta-de-vinculos-e-contagens.md)).*
- [ ] A edição dos setores vinculados envia a lista completa. *Não implementado: ver a pendência dos setores vinculados.*
- [ ] Cada estado especificado na TASK-UX-011 aparece na situação correspondente. *Os estados estão implementados; falta a conferência manual.*

## Pendências

> **PENDENTE:** opções do formulário e busca de responsáveis no backend. O cadastro e a edição dependem de `getPropertyFormOptions` (`GET /properties/form-options`) e `listPropertyManagers` (`GET /properties/managers`), que o contrato marca como `APROVADO_NAO_IMPLEMENTADO`. No `org-api`, as duas rotas caem em `/properties/{id}` e respondem 404 `PROPERTY_NOT_FOUND`.
> - **O que destrava:** a aprovação e a entrega da TASK-ORG-020 e da TASK-USER-011, propostas no [docs-sura#122](https://github.com/SURA-Team/docs-sura/pull/122).
> - **O que muda quando destravar:** o cadastro e a edição passam a funcionar contra o `org-api`, e os critérios de cadastro podem ser conferidos. O aplicativo não precisa mudar.

> **PENDENTE:** dependência da TASK-ORG-006. Esta Task está bloqueada pela [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md), que não foi concluída. O sura-app#32 já entrega os critérios da ORG-006 sobre propriedades: foto enviada antes de salvar com `photoFileId`, foto exibida a partir de `photoUrl`, propriedade sem foto exibida sem erro, `ETag` em `If-Match` e recarga no HTTP 412. Os demais critérios da ORG-006 são das telas de setores e cargos.
> - **O que destrava:** decisão de Eduardo Kipper entre ajustar a dependência e registrar a conclusão parcial da TASK-ORG-006.

> **PENDENTE:** edição dos setores vinculados. Esta Task pede "edição dos setores vinculados, enviando a lista completa", mas o contrato diz que `PUT /properties/{id}` não altera setores, que são os do tipo e mudam por `PUT /property-types/{type}/sectors` (ADR-017). O aplicativo mostra os setores no detalhe só para leitura.
> - **O que destrava:** o merge do [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92) (TASK-DOC-043), que tira o item desta Task e o leva para a TASK-ORG-018 (Vínculos → Propriedades).
> - **O que muda quando destravar:** o critério passa a ser "os setores da propriedade aparecem no detalhe somente para leitura", que o sura-app#32 já atende.

> **PENDENTE:** setor dentro da propriedade. Os frames PROP 05, 05.1 e 05.2 desenham o detalhe, o responsável e o histórico do setor na propriedade, além da inativação do setor numa única propriedade, sem operações no contrato. No aplicativo, essas telas funcionam só com o mock de cliente e não abrem no modo API.
> - **O que destrava:** decisão de produto sobre essas telas, já que a inativação do setor numa única propriedade contraria o ADR-017.

> **PENDENTE:** envio da foto contra o ambiente local. No gateway local, `POST /api/v1/files` responde 404 até o Serviço de Arquivos entrar na composição.
> - **O que destrava:** a [TASK-INFRA-016](https://github.com/SURA-Team/docs-sura/pull/84).
