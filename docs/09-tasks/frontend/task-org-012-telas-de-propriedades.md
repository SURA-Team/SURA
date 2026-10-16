---
tipo: task
status: aprovado
identificador: TASK-ORG-012
execucao:
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-012 — Implementar as telas de propriedades

## Objetivo

Implementar no aplicativo as telas de lista com busca, cadastro, detalhe, edição e inativação de propriedades, com os setores da propriedade somente para leitura, conforme a FEAT-ORG-001, a FEAT-ORG-002 e a FEAT-ORG-007. A alteração dos setores do tipo de propriedade fica em Vínculos → Propriedades, na [TASK-ORG-018 — Implementar as telas de Vínculos](task-org-018-telas-de-vinculos.md).

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

As telas de Estrutura Organizacional existem no aplicativo React Native sobre um mock, e a [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md) as ajusta à foto em duas etapas, à presença, ao `ETag` e ao relatório. Esta Task completa as telas de propriedades para as operações da [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e da [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md), conforme a especificação da [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-012-telas-de-propriedades`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Lista de propriedades com busca por nome ou CNPJ, filtros de tipo, região e situação, e paginação;
- cadastro e edição de propriedade, com a foto enviada antes de salvar;
- no cadastro, exigir tipo, nome, CNPJ, situação, CEP, UF, cidade, logradouro e responsável, e deixar opcionais telefone, e-mail, observações e foto (`RN-ORG-198`);
- no cadastro, oferecer somente as situações Ativa e Em implantação (`RN-ORG-199`);
- não exibir o código interno da propriedade em nenhuma tela (`RN-ORG-02`);
- detalhe da propriedade, com situação, responsáveis, setores vinculados, somente para leitura, e quantidade de colaboradores;
- inativação com confirmação e mensagem de bloqueio quando há usuários vinculados;
- estados de carregando, vazio, nenhum resultado, erro, sem permissão e conflito de edição.

## O que não deve ser feito (fora do escopo)

- Ajustes de foto, presença, `ETag` e relatório, tratados na TASK-ORG-006;
- alteração dos setores do tipo de propriedade, feita em Vínculos → Propriedades e implementada na [TASK-ORG-018](task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md);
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

## Critérios de aceite

- [ ] A lista mostra as propriedades ativas e permite buscar por nome e por CNPJ.
- [ ] O filtro de situação inativa mostra as propriedades inativas.
- [ ] Uma propriedade cadastrada aparece na lista e no detalhe.
- [ ] O cadastro com CNPJ duplicado mostra a mensagem de duplicidade.
- [ ] O cadastro não é enviado sem algum dos campos obrigatórios, e o campo ausente é indicado.
- [ ] A situação do cadastro oferece somente Ativa e Em implantação.
- [ ] O código interno da propriedade não aparece em nenhuma tela.
- [ ] A inativação pede confirmação e, quando bloqueada, mostra a quantidade de usuários vinculados.
- [ ] Os setores da propriedade aparecem no detalhe somente para leitura, sem opção de alterá-los nas telas de propriedade.
- [ ] Cada estado especificado na TASK-UX-011 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base do aplicativo.
