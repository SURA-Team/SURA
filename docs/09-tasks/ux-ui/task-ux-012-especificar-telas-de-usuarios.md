---
tipo: task
status: aprovado
identificador: TASK-UX-012
execucao:
modulo: usuarios
area: ux-ui
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/usuarios
---

# TASK-UX-012 — Especificar as telas de Usuários do MVP

## Objetivo

Produzir a especificação de UX/UI das telas de cadastro, lista, detalhe, busca e inativação de usuários do MVP, para orientar a Task de frontend.

## Contexto

Categoria: UX/UI. Módulo: Usuários.

Fazem parte do recorte do MVP: a [FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md); a listagem e o detalhe da [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md); a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md); e a busca de usuários da [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-012-telas-de-usuarios`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Especificar o cadastro de usuário, com dados cadastrais, vínculo oficial, gestor exibido como derivado e envio de documentos;
- especificar a lista com busca e filtros e o detalhe do usuário;
- especificar a inativação com motivo e confirmação;
- registrar, por tela, os estados aplicáveis: carregando, vazio, nenhum resultado, erro, sem permissão, confirmação, documento em verificação, indisponibilidade de serviço e alteração salva;
- referenciar cada frame do Figma por link e os componentes do Design System pelo nome.

## O que não deve ser feito (fora do escopo)

- Pré-cadastro, link de acesso, edição, transferência, histórico e perfis, cujo recorte é `posterior`;
- reproduzir propriedades visuais do Figma ou do Design System;
- decidir regras de negócio em aberto nas Feature Specs.

## Regras e referências

- Feature Specs listadas no contexto;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 16 e 17 (status: em revisão);
- [TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes](task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md);
- [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md), [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Dependências

- Feature Specs do MVP aprovadas;
- frames das telas de Usuários desenhados no Figma, que ainda não existem;

## Entregáveis

Especificação de UX/UI em `rascunhos/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md`, com destino em `docs/05-experiencia-do-usuario/especificacoes/`.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Cada tela do escopo tem fluxo, estados, validações e mensagens especificados.
- [ ] Cada tela cita o link do frame correspondente no Figma.
- [ ] O cadastro não tem campo de gestor; o gestor aparece como informação derivada.
- [ ] A inativação exige motivo e confirmação antes de concluir.
- [ ] O estado de inativação não concluída por indisponibilidade tem mensagem especificada.
- [ ] Os componentes são citados pelo nome do Design System, sem valores visuais copiados.

## Pendências

> **PENDENTE:** o [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) não tem frames de Usuários. As telas do escopo precisam ser desenhadas no Figma antes da especificação, e falta definir quem desenha e quando.

> **PENDENTE:** os dados cadastrais, a lista de documentos e o catálogo de motivos de inativação ainda não foram definidos e afetam as telas.
