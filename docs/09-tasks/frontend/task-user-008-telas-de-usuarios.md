---
tipo: task
status: aprovado
identificador: TASK-USER-008
execucao:
modulo: usuarios
area: frontend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-008 — Implementar as telas de usuários

## Objetivo

Implementar as telas de cadastro, lista com busca, detalhe e inativação de usuários, conforme as Feature Specs de Usuários do MVP.

## Contexto

Categoria: frontend. Módulo: Usuários.

Fazem parte do recorte do MVP: a [FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md); a listagem e o detalhe da [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md); a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md); e a busca de usuários da [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md). As telas seguem a especificação da [TASK-UX-012](../ux-ui/task-ux-012-especificar-telas-de-usuarios.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-008-telas-de-usuarios`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Cadastro de usuário com dados cadastrais, vínculo oficial e envio de documentos pelo Serviço de Arquivos;
- lista de usuários com busca, filtros de situação, propriedade, setor, cargo e data de cadastro, e paginação;
- detalhe do usuário com situação, vínculo oficial, gestor derivado e documentos;
- inativação com motivo e confirmação;
- estados especificados na TASK-UX-012.

## O que não deve ser feito (fora do escopo)

- Pré-cadastro, link de acesso, edição, transferência, histórico e perfis, cujo recorte é `posterior`.

## Regras e referências

- Feature Specs listadas no contexto;
- especificação de UX/UI produzida pela TASK-UX-012;
- contrato do Serviço de Usuários, completado pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

## Requisitos técnicos

- O cadastro não envia gestor nem senha;
- propriedades, setores e cargos inativos não aparecem para seleção;
- a inativação só é mostrada como concluída depois da resposta de sucesso; em indisponibilidade, o aplicativo informa que ela não foi concluída e permite repetir.

## Dependências

Bloqueada por: [TASK-UX-012](../ux-ui/task-ux-012-especificar-telas-de-usuarios.md), [TASK-USER-005](../backend/task-user-005-implementar-cadastro-de-usuario.md), [TASK-USER-006](../backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md), [TASK-USER-007](../backend/task-user-007-registrar-motivo-na-inativacao.md) e [TASK-ARQ-005](task-arq-005-telas-de-arquivos.md), para o componente de envio de arquivo.

## Critérios de aceite

- [ ] Um usuário cadastrado com vínculo completo aparece na lista e no detalhe.
- [ ] O cadastro sem propriedade, setor ou cargo não é enviado, e o campo é indicado.
- [ ] A busca por nome e os filtros restringem a lista.
- [ ] Usuários inativos só aparecem com o filtro de situação.
- [ ] A inativação exige motivo e confirmação.
- [ ] Em indisponibilidade, a inativação aparece como não concluída.
- [ ] Cada estado especificado na TASK-UX-012 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base, e se as telas de Usuários ficam no aplicativo React Native, no frontend React ou em ambos.
