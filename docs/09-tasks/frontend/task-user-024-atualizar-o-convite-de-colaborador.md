---
tipo: task
status: obsoleto
identificador: TASK-USER-024
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-024 — Atualizar o convite de colaborador conforme a revisão de telas

Substituída pela spec specs/015-usuarios-lista-convite-e-detalhe/ (ADR-039).

## Objetivo

Atualizar no aplicativo o formulário de convite de colaborador, com as validações, os casos de e-mail e o resultado do envio, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo, e a [TASK-USER-019](../../../docs/09-tasks/frontend/task-user-019-tratar-cargo-sem-perfil-no-convite.md) tratou o cargo sem perfil no convite. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 02.1 · Convidar — Dados do convite](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19141)
- [USR 02.2 · Convidar — E-mail já cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19206)
- [USR 02.3 · Convidar — Convite enviado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19276)
- [USR 02.4 · Convidar — Confirmar data de admissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19770)
- [USR 02.5 · Convidar — Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19942)
- [USR 02.7 · Convidar — Campos travados pelo escopo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20182)
- [USR 02.8 · Convidar — Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20253)
- [USR 02.9 · Convidar — E-mail com convite pendente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20338)
- [USR 02.10 · Convidar — E-mail de usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20409)
- [USR 02.11 · Convidar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20480)
- [USR 02.12 · Convidar — Propriedade não escolhida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22002)
- [USR 02.13 · Convidar — Data de admissão fora do intervalo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22092)
- [USR 02.14 · Convidar — Setor não ativo na propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22177)
- [USR 02.15 · Convidar — Cargo de outro setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22262)
- [USR 02.16 · Convidar — Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22769)
- [USR 07.1 · Sem permissão — Convidar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19756)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-024-atualizar-o-convite-de-colaborador`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Formulário "Dados do convite" em etapa única, com "Rascunho salvo", e-mail, propriedade, setor, cargo e data de admissão;
- campos travados pelo escopo da permissão, com o aviso "Alguns campos estão travados";
- mensagens de validação de cada campo, propriedade não escolhida, data de admissão fora do intervalo, setor não ativo na propriedade e cargo de outro setor;
- confirmação da data de admissão com ano diferente do atual;
- e-mail já cadastrado, com convite pendente (com o link para os convites pendentes) e de usuário inativo;
- envio em andamento ("Enviando convite…"), falha no envio, com **Tentar novamente** e os dados mantidos, e convite enviado, com o resumo e **Convidar outro colaborador** e **Voltar para usuários**;
- confirmação de descartar alterações e aviso de sem permissão para convidar.

## O que não deve ser feito (fora do escopo)

- Convites pendentes, tratados na TASK-USER-025;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md), [FEAT-USER-006](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), [FEAT-USER-008](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md), [FEAT-USER-012](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) e [FEAT-USER-013](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [Regras de negócio](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), seção `RN-USER`;
- [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-026](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md);
- a ação só aparece como concluída depois da resposta de sucesso; em falha, o aplicativo informa que ela não foi concluída e permite repetir;
- a mensagem de falta de permissão não mostra o nome técnico da permissão;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O formulário segue o frame USR 02.1, e os campos travados pelo escopo aparecem preenchidos e sem edição, como no frame USR 02.7.
- [ ] O convite sem algum campo, com e-mail inválido, data fora de 01/01/2000 até hoje, setor não ativo na propriedade ou cargo de outro setor não é enviado e mostra o erro dos frames USR 02.8 e 02.12 a 02.15.
- [ ] Uma data de admissão com ano diferente do atual só é aceita depois da confirmação do frame USR 02.4.
- [ ] E-mail já cadastrado, com convite pendente ou de usuário inativo mostra a mensagem dos frames USR 02.2, 02.9 e 02.10, e o convite não é enviado.
- [ ] Durante o envio, o botão mostra "Enviando convite…"; em falha, a tela mostra o frame USR 02.5 e mantém os dados; com sucesso, mostra o frame USR 02.3.
- [ ] Sair com alterações não salvas pede a confirmação do frame USR 02.16.
- [ ] Quem não pode convidar vê o aviso do frame USR 07.1.

## Pendências

> **PENDENTE:** **Reativação do usuário.** O frame USR 02.10 orienta a "reativar o usuário em vez de convidar de novo". A reativação de usuário ainda não tem Feature Spec nem operação no contrato: a [TASK-USER-002](../../../docs/09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md) e a [TASK-USER-007](../../../docs/09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md) a deixam fora do escopo, com recorte `posterior`. Falta decidir se o texto promete a reativação; até lá, a tela não deve oferecer ação de reativar.
