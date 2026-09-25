---
tipo: task
status: rascunho
identificador: TASK-UX-009
modulo: autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-09-24
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/autenticacao-e-acessos
---

# TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade

## Objetivo

Especificar o fluxo e os estados da retomada de acesso por biometria ou PIN, e retirar da documentação de UX/UI o fluxo de confirmação de atividade da sessão.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) substitui a confirmação de atividade pela sessão deslizante e introduz a retomada sem digitar a senha, condicionada ao desbloqueio local do aparelho.

Duas consequências pesam sobre UX: o backend deixa de emitir qualquer aviso de expiração, de modo que um aviso passa a ser decisão local do aplicativo; e a segurança da janela de 7 dias do refresh token depende do desbloqueio local, que é um controle exclusivamente do cliente.

## Escopo

- Fluxo de retomada de acesso após o encerramento da sessão, com desbloqueio por biometria ou PIN;
- caminhos alternativos: desbloqueio recusado, desbloqueio cancelado, aparelho sem biometria nem PIN configurados, e falha do refresh token;
- decisão sobre existir ou não aviso local de inatividade iminente, e seu comportamento caso exista;
- mensagens e conteúdo dos estados envolvidos;
- mensagem para entrada de senha superior a 72 bytes em UTF-8, aplicável ao login, cadastro, alteração e redefinição, sem reproduzir o valor digitado;
- remoção do fluxo de confirmação de atividade da documentação de UX/UI e da pendência registrada na [Área — UX/UI](../../../docs/00-governanca/areas/area-ux-ui.md).

## Fora do escopo

- Implementação no aplicativo, tratada na [TASK-AUTH-019](../frontend/task-auth-019-dispositivo-e-desbloqueio-local.md) e na [TASK-AUTH-020](../frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md);
- propriedades visuais mantidas no Figma e no Design System, que devem ser referenciadas e não reproduzidas;
- tela de sessões ativas, viabilizada pela revogação por dispositivo mas ainda sem Feature Spec.

## Dependências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), aprovado;
- revisão proposta do [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), para as mensagens da política de senha;
- [FEAT-AUTH-002 — Renovação do acesso](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md);
- [Fluxos principais do usuário de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md), como referência de formato.

## Entregáveis

- Fluxo de usuário da retomada de acesso, em `rascunhos/05-experiencia-do-usuario/userflows/`;
- especificação de UX/UI dos estados correspondentes, em `rascunhos/05-experiencia-do-usuario/`;
- mensagens registradas na categoria de conteúdo.

## Critérios de aceite

- [ ] O fluxo cobre o caminho principal da retomada com desbloqueio bem-sucedido.
- [ ] O fluxo cobre desbloqueio recusado, desbloqueio cancelado e aparelho sem biometria nem PIN, e em todos eles termina no login por e-mail e senha.
- [ ] A especificação registra o que acontece quando o refresh token já expirou ou foi revogado.
- [ ] A decisão sobre o aviso local de inatividade está registrada de forma afirmativa, e não como pendência.
- [ ] As mensagens não revelam se o e-mail existe, coerente com o ADR-014.
- [ ] As mensagens da política de senha indicam a classe ausente sem repetir o valor digitado.
- [ ] A mensagem de tamanho excedido comunica o limite aplicável sem truncar nem repetir a senha e está prevista no login, cadastro, alteração e redefinição.
- [ ] Nenhum documento de UX/UI descreve confirmação de atividade da sessão.
- [ ] As referências ao Figma e ao Design System são feitas por link e por nome de componente, sem reprodução de propriedades visuais.

## Pendências

> **PENDENTE:** o repositório ainda não possui arquivo do Figma nem Design System registrados para o módulo. Enquanto não existirem, as referências visuais ficam sem destino, e essa dependência é externa a esta task.

---

**Área:** [UX/UI](../../../docs/00-governanca/areas/area-ux-ui.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
