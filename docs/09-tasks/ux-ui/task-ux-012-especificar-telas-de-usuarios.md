---
tipo: task
status: aprovado
identificador: TASK-UX-012
execucao:
modulo: usuarios
area: ux-ui
atualizado_em: 2026-10-08
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-08
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/usuarios
---

# TASK-UX-012 — Especificar as telas de Usuários do MVP

## Objetivo

Produzir a especificação de UX/UI das telas de convite de funcionário, autocadastro, lista, detalhe, busca e inativação de usuários do MVP, para orientar as Tasks de frontend.

## Contexto

Categoria: UX/UI. Módulo: Usuários.

Em 2026-10-06, Eduardo Kipper substituiu o cadastro feito pelo RH pelo cadastro por convite, conforme a [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Quem tem a permissão de convite envia o convite pelo aplicativo. O novo funcionário troca a senha temporária no primeiro acesso e completa os próprios dados no autocadastro; o aplicativo bloqueia o uso até que os campos obrigatórios estejam preenchidos.

Fazem parte do recorte do MVP: a FEAT-USER-012 — Convite de funcionário e a FEAT-USER-013 — Autocadastro no primeiro acesso, aprovadas pelo autor no PR #43; a listagem e o detalhe da [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md); a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md); e a busca de usuários da [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md). O caminho completo está no Fluxo do Usuário — Convite e Primeiro Acesso, elaborado na subtask 041.7 da TASK-DOC-041.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-012-telas-de-usuarios`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Especificar o formulário de convite, com e-mail, propriedade, setor, cargo e data de admissão, os campos travados pelo escopo da permissão, a confirmação da data de admissão quando o ano é diferente do ano atual e as mensagens de e-mail já usado;
- especificar a lista de convites pendentes do próprio colaborador, nas situações convidado e convite expirado, com as ações de reenviar e cancelar permitidas em cada situação;
- especificar o autocadastro, com nome, sobrenome, CPF, telefone e CEP obrigatórios, logradouro, bairro, cidade e UF obrigatórios e preenchidos pelo CEP ou manualmente, número, complemento e foto de perfil opcionais e o bloqueio do aplicativo até a conclusão;
- indicar a passagem do login com a senha temporária para a troca obrigatória de senha, reutilizando o layout, os textos e o painel da política de senha da tela de nova senha da [TASK-AUTH-020](../frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) e da [TASK-AUTH-033](../frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md);
- especificar a lista com busca e filtros e o detalhe do usuário, com o gestor exibido como derivado e CPF e endereço exibidos só para quem tem `users.personalData.read`;
- especificar a inativação com motivo em texto livre e confirmação;
- registrar, por tela, os estados aplicáveis: carregando, vazio, nenhum resultado, erro, sem permissão, confirmação, falha no envio do convite, CEP não encontrado, foto em verificação, foto recusada, indisponibilidade de serviço e alteração salva;
- referenciar cada frame do Figma por link e os componentes do Design System pelo nome.

## O que não deve ser feito (fora do escopo)

- Redesenhar a tela de nova senha, que é reutilizada;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- conteúdo dos e-mails do convite e mensagens do primeiro acesso, tratados em `conteudo-e-mensagens/` pela subtask 041.7 da TASK-DOC-041;
- edição, transferência, histórico e perfis, cujo recorte é `posterior`;
- reproduzir propriedades visuais do Figma ou do Design System;
- decidir regras de negócio em aberto nas Feature Specs.

## Regras e referências

- Feature Specs listadas no contexto;
- contrato de Usuários (`usuarios.openapi.yaml`), no PR #39, quanto aos campos, às situações e aos códigos de erro;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 14, 16 e 17 (status: em revisão);
- [TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes](task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md);
- [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md), [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Dependências

- Merge das Feature Specs do MVP, inclusive a FEAT-USER-012 e a FEAT-USER-013 (PR #43);
- merge do ADR-027 — Consulta de endereço por CEP com ViaCEP (PR #42), para o comportamento do CEP em falha;
- frames das telas de Usuários desenhados no Figma, disponíveis na seção USUÁRIOS / Mobile do Inventário de wireframes (USR 01 a USR 06 e EMAIL 01), atualizado na branch `docs/frames-de-usuarios-e-arquivos`.

## Entregáveis

Especificação de UX/UI em `rascunhos/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md`, com destino em `docs/05-experiencia-do-usuario/especificacoes/`.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Cada tela do escopo tem fluxo, estados, validações e mensagens especificados.
- [ ] Cada tela cita o link do frame correspondente no Figma.
- [ ] O formulário de convite tem somente e-mail, propriedade, setor, cargo e data de admissão, sem campo de gestor.
- [ ] Os campos travados pelo escopo da permissão de convite estão especificados como preenchidos e sem edição.
- [ ] A confirmação da data de admissão com ano diferente do ano atual está especificada.
- [ ] As mensagens de e-mail de usuário existente, de convite pendente e de usuário inativo estão especificadas.
- [ ] A lista de convites pendentes mostra só as situações convidado e convite expirado, e o cancelamento não aparece no convite expirado.
- [ ] O autocadastro lista nome, sobrenome, CPF, telefone, CEP, logradouro, bairro, cidade e UF como obrigatórios, número, complemento e foto como opcionais, e especifica o bloqueio do aplicativo até a conclusão.
- [ ] O preenchimento manual do endereço está especificado para CEP não encontrado e para falha na consulta.
- [ ] O detalhe do usuário mostra o gestor como informação derivada e só mostra CPF e endereço a quem tem `users.personalData.read`.
- [ ] A inativação exige motivo e confirmação antes de concluir.
- [ ] O estado de inativação não concluída por indisponibilidade tem mensagem especificada.
- [ ] Os componentes são citados pelo nome do Design System, sem valores visuais copiados.

## Pendências

> **PENDENTE:** o [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) tem frames de Usuários para a lista e os estados dela, o convite, o autocadastro com CEP não encontrado, o detalhe, a edição, a inativação e o e-mail de primeiro acesso (USR 01 a USR 06 e EMAIL 01). Identificar as telas e os estados do escopo que não têm frame próprio, como a lista de convites pendentes, a confirmação da data de admissão, a foto de perfil em verificação ou recusada, sem permissão e a falha no envio do convite, e registrá-los para desenho antes da aprovação desta especificação.

> **PENDENTE:** definir se há outro dado obrigatório no autocadastro (P-03 da TASK-DOC-041) e a validação do telefone.

> **PENDENTE:** definir se o primeiro acesso exige ciência ou aceite de termo de uso e privacidade, conforme a LGPD (P-05 da TASK-DOC-041). Uma etapa de aceite mudaria o autocadastro.

> **PENDENTE:** a FEAT-USER-012 e o contrato de Usuários permitem reenviar o convite expirado, mas o ADR-026 aceita o reenvio só na situação convidado. A ação de reenviar no convite expirado depende do alinhamento das fontes.

> **PENDENTE:** definir o que a ação **Voltar** da tela de nova senha faz no primeiro acesso, já que a sessão está restrita (PR #46).

> **PENDENTE:** a tela de nova senha do primeiro acesso usa a alteração de senha autenticada, e não a redefinição da TASK-AUTH-033, e ainda não tem Task de frontend.
