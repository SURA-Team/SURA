---
tipo: task
status: aprovado
identificador: TASK-ORG-012
execucao: concluida
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-20
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
  - execucao/concluida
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

O código está no [sura-app#32](https://github.com/SURA-Team/sura-app/pull/32), contra a `dev`, e no [sura-app#35](https://github.com/SURA-Team/sura-app/pull/35), da [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md), empilhado sobre ele. O #35 entrega a tela dos setores do tipo de propriedade que cumpre o critério dos setores vinculados. As evidências estão na descrição dos dois PRs.

O aplicativo consome o contrato pelo serviço real e, para o desenvolvimento sem backend, por um mock de cliente ([ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md)). Os critérios sobre o comportamento do aplicativo foram verificados contra esse mock e por testes (ver o registro em [Pendências](#pendências)).

Em 2026-10-19, o aplicativo foi testado num aparelho físico contra o ambiente local, pelo gateway da [TASK-INFRA-015](../infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md). O login e as permissões funcionaram. O cadastro e a edição pararam porque o `org-api` não implementa `getPropertyFormOptions` nem `listPropertyManagers` (ver [Pendências](#pendências)).

## Critérios de aceite

- [x] A lista mostra as propriedades ativas e permite buscar por nome e por CNPJ.
- [x] O filtro de situação inativa mostra as propriedades inativas.
- [x] Uma propriedade cadastrada aparece na lista e no detalhe.
- [x] O cadastro com CNPJ duplicado mostra a mensagem de duplicidade.
- [x] O cadastro não é enviado sem algum dos campos obrigatórios, e o campo ausente é indicado.
- [x] A situação do cadastro oferece somente Ativa e Em implantação.
- [x] O código interno da propriedade não aparece em nenhuma tela.
- [x] A inativação pede confirmação e, quando bloqueada, mostra a quantidade de usuários vinculados.
- [x] A edição dos setores vinculados envia a lista completa.
- [x] Cada estado especificado na TASK-UX-011 aparece na situação correspondente.

## Pendências

- **Registro — entrega.** Evidências dos critérios marcados, detalhadas nas descrições do sura-app#32 e do sura-app#35:
  - critérios 1 e 2: a busca por nome e por CNPJ, com e sem máscara, e o filtro de situação, que sem `status` deixa as inativas de fora (testes `properties-service.mock.test.js`, `properties-service.api.test.js` e `property-list-filters.test.js`);
  - critérios 3 e 4: o cadastro devolve a propriedade, que aparece na lista e no detalhe, e o CNPJ de outra propriedade volta como 409 `PROPERTY_ALREADY_EXISTS` com a mensagem de duplicidade na etapa 1 (testes `properties-service.mock.test.js` e `property-form-model.test.js`);
  - critérios 5 a 7: campos obrigatórios de `RN-ORG-198`, situações de `RN-ORG-199` e código interno fora das telas (`property-form-model.test.js` e #32);
  - critério 8: a confirmação e o bloqueio com a soma de usuários e convites (`property-list-filters.test.js`, "bloqueio da inativação (PROP 03.2)", e `properties-service.mock.test.js`);
  - critério 9: a tela dos setores do tipo de propriedade (`src/app/properties/types/[type]/sectors.jsx`, no #35) envia a lista completa de `sectorIds` com `If-Match` em `PUT /property-types/{type}/sectors`, conforme o [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md). Verificado por Eduardo Kipper em 2026-10-20, no modo mock: salvar com o aviso de alcance, o bloqueio da retirada, a seleção vazia e o conflito;
  - critério 10: os estados da lista (carregando, preenchido, vazio, nenhum resultado, erro de carregamento e sem permissão, seção 4.1 da especificação) são cobertos por `property-list-states.test.js`, e o "Sem permissão para esta ação" do cadastro e da edição (PROP 07.1 e 07.2), por `property-routes-without-permission.test.js`, os dois no sura-app#35. Os estados de formulário e de ação (seção 4.2: validação de campo, enviando, cadastro concluído, alteração salva, conflito, descartar alterações, confirmação e bloqueio da inativação, e as ações escondidas para o perfil `manager`) foram verificados por Eduardo Kipper em 2026-10-20, no modo mock.

> **Registro — critérios verificados contra o mock de cliente.** Por decisão de Eduardo Kipper em 2026-10-20, um critério sobre o comportamento do aplicativo é marcado quando verificado contra o mock de cliente e por testes. O limite 3 do ADR-021, "o mock não satisfaz critério de aceite sozinho", trata do mock de dependência, e não do mock de cliente. A mesma regra vale para a TASK-ORG-006.

> **Registro — setores vinculados.** Esta Task pede "edição dos setores vinculados, enviando a lista completa", mas o ADR-017 vincula os setores ao tipo de propriedade, e não a cada propriedade: `PUT /properties/{id}` não altera setores, e o detalhe da propriedade os mostra só para leitura. Por decisão de Eduardo Kipper em 2026-10-20, o critério é cumprido pela tela dos setores do tipo, aberta por "Alterar setores do tipo" no detalhe da propriedade. Esse ponto de entrada é provisório: a [Especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), na seção 5.6, ainda não define o lugar da tela e a leva ao menu Vínculos, tratado na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md) (docs-sura#92, ainda sem merge), que também tira este item da Task e o leva para a TASK-ORG-018.

> **Registro — dependência da TASK-ORG-006.** Esta Task está bloqueada pela TASK-ORG-006, cuja conclusão viaja no PR irmão do sura-app#35. O sura-app#32 deve receber merge antes do #35, que está empilhado sobre ele.

> **PENDENTE:** opções do formulário e busca de responsáveis no backend. O cadastro e a edição dependem de `getPropertyFormOptions` (`GET /properties/form-options`) e `listPropertyManagers` (`GET /properties/managers`), que o contrato marca como `APROVADO_NAO_IMPLEMENTADO`. No `org-api`, as duas rotas caem em `/properties/{id}` e respondem 404 `PROPERTY_NOT_FOUND`.
> - **O que destrava:** a entrega da [TASK-ORG-020](../backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md) e da [TASK-USER-011](../backend/task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md), aprovadas no docs-sura#122 e ainda não implementadas.
> - **O que muda quando destravar:** o cadastro e a edição passam a funcionar contra o `org-api`. O aplicativo não precisa mudar.

> **PENDENTE:** setor dentro da propriedade. Os frames PROP 05, 05.1 e 05.2 desenham o detalhe, o responsável e o histórico do setor na propriedade, além da inativação do setor numa única propriedade, sem operações no contrato. No aplicativo, essas telas funcionam só com o mock de cliente e não abrem no modo API.
> - **O que destrava:** decisão de produto sobre essas telas, já que a inativação do setor numa única propriedade contraria o ADR-017.

> **PENDENTE:** envio da foto contra o ambiente local. No gateway local, `POST /api/v1/files` responde 404 até o Serviço de Arquivos entrar na composição.
> - **O que destrava:** a [TASK-INFRA-016](https://github.com/SURA-Team/docs-sura/pull/84).
