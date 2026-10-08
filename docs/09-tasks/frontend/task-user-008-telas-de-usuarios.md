---
tipo: task
status: aprovado
identificador: TASK-USER-008
execucao:
modulo: usuarios
area: frontend
atualizado_em: 2026-10-08
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-08
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-008 — Implementar as telas de usuários

## Objetivo

Implementar as telas de convite de funcionário, lista de convites pendentes, lista com busca, detalhe e inativação de usuários, conforme as Feature Specs de Usuários do MVP.

## Contexto

Categoria: frontend. Módulo: Usuários.

Em 2026-10-06, Eduardo Kipper substituiu o cadastro feito pelo RH pelo cadastro por convite, conforme a [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Quem tem a permissão `users.invitations.create` envia o convite pelo aplicativo, informando somente e-mail, propriedade, setor, cargo e data de admissão.

A FEAT-USER-012 — Convite de funcionário foi aprovada pelo autor no PR #43, e as operações de convite estão no contrato de Usuários do PR #39. As duas fontes só valem como decisão depois do merge.

Fazem parte do recorte do MVP: a FEAT-USER-012; a listagem e o detalhe da [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md); a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md); e a busca de usuários da [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md). As telas seguem a especificação da [TASK-UX-012](../ux-ui/task-ux-012-especificar-telas-de-usuarios.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-008-telas-de-usuarios`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Formulário de convite com e-mail, propriedade, setor, cargo e data de admissão, com os campos travados pelo escopo da permissão de convite já preenchidos e sem edição;
- confirmação da data de admissão quando o ano informado é diferente do ano atual;
- mensagens de e-mail já usado, conforme os códigos do contrato de Usuários;
- lista de convites pendentes do próprio colaborador, nas situações convidado e convite expirado, com as ações permitidas em cada situação;
- lista de usuários com busca, filtros de situação, propriedade, setor, cargo e data de cadastro, e paginação;
- detalhe do usuário com situação, vínculo oficial e gestor derivado, mostrando CPF e endereço só para quem tem `users.personalData.read`;
- inativação com motivo em texto livre e confirmação;
- estados especificados na TASK-UX-012.

## O que não deve ser feito (fora do escopo)

- Primeiro acesso, troca obrigatória de senha e autocadastro (FEAT-AUTH-009 e FEAT-USER-013), que terão Tasks próprias;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- edição, transferência, histórico e perfis, cujo recorte é `posterior`.

## Regras e referências

- Feature Specs listadas no contexto;
- especificação de UX/UI produzida pela TASK-UX-012;
- contrato do Serviço de Usuários, completado pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md), com as operações de convite (PR #39);
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 7 e 14 (status: em revisão).

## Requisitos técnicos

- O convite não envia gestor nem senha;
- propriedades, setores e cargos inativos não aparecem para seleção;
- a data de admissão só é aceita de 01/01/2000 até a data atual;
- o reenvio aparece no convite na situação convidado, e o cancelamento só nessa situação;
- o convite só é mostrado como enviado depois da resposta de sucesso; em falha da Auth API ou do envio de e-mail, o aplicativo informa que ele não foi enviado e permite repetir;
- a inativação só é mostrada como concluída depois da resposta de sucesso; em indisponibilidade, o aplicativo informa que ela não foi concluída e permite repetir.

## Dependências

Bloqueada por: [TASK-UX-012](../ux-ui/task-ux-012-especificar-telas-de-usuarios.md), [TASK-USER-005](../backend/task-user-005-implementar-cadastro-de-usuario.md), [TASK-USER-006](../backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) e [TASK-USER-007](../backend/task-user-007-registrar-motivo-na-inativacao.md).

## Critérios de aceite

- [ ] Um convite enviado com os cinco campos válidos aparece na lista de convites pendentes.
- [ ] O convite sem e-mail, propriedade, setor, cargo ou data de admissão não é enviado, e o campo é indicado.
- [ ] Os campos travados pelo escopo da permissão aparecem preenchidos e não podem ser alterados.
- [ ] Uma data de admissão anterior a 01/01/2000 ou posterior à data atual não é aceita.
- [ ] Uma data de admissão com ano diferente do ano atual só é aceita depois da confirmação.
- [ ] Um e-mail de usuário existente, de convite pendente ou de usuário inativo mostra a mensagem correspondente a cada caso, e o convite não é enviado.
- [ ] Em falha no envio, o convite não aparece como enviado e pode ser enviado de novo.
- [ ] A lista de convites pendentes mostra só as situações convidado e convite expirado, com as ações de reenviar e cancelar nas duas.
- [ ] A ação de cancelar não aparece em convite expirado.
- [ ] Um convite cancelado deixa de aparecer na lista de convites pendentes.
- [ ] A busca por nome e os filtros restringem a lista de usuários.
- [ ] Usuários inativos só aparecem com o filtro de situação.
- [ ] Sem `users.personalData.read`, o detalhe de outro usuário não mostra CPF nem endereço.
- [ ] A inativação exige motivo e confirmação.
- [ ] Em indisponibilidade, a inativação aparece como não concluída.
- [ ] Cada estado especificado na TASK-UX-012 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O convite é enviado pelo aplicativo, conforme a decisão de 2026-10-06; falta definir se as demais telas de Usuários ficam no aplicativo React Native, no frontend React ou em ambos.

> **PENDENTE:** a FEAT-USER-012 e o contrato de Usuários permitem reenviar o convite expirado, mas o ADR-026 aceita o reenvio só na situação convidado. A ação de reenviar no convite expirado depende do alinhamento das fontes.

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite.

> **PENDENTE:** definir se a busca de usuários encontra os usuários na situação convidado, que ainda não têm nome (FEAT-USER-008, PR #49).
