---
tipo: task
status: rascunho
identificador: TASK-AUTH-019
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-019 — Identificador de dispositivo e desbloqueio local no aplicativo

## Objetivo

Fazer o aplicativo gerar e guardar um identificador de dispositivo e exigir desbloqueio por biometria ou PIN do aparelho antes de usar o refresh token para retomar o acesso.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) amplia o refresh token para 7 dias e permite retomar o acesso sem digitar a senha.

O ponto crítico desta task: **o backend não verifica o desbloqueio local e não tem como verificá-lo** — ele apenas recebe um refresh token válido. A proteção da janela de 7 dias depende inteiramente do aplicativo. Um cliente que não implemente esta task reduz a segurança sem que o servidor perceba.

## Escopo

- Gerar um identificador aleatório de dispositivo no primeiro uso do aplicativo;
- guardar esse identificador no armazenamento seguro do aparelho;
- enviar o identificador no login;
- exigir desbloqueio por biometria ou PIN do aparelho antes de usar o refresh token para criar nova sessão;
- tratar a indisponibilidade ou a recusa do desbloqueio, levando o usuário ao login por e-mail e senha.

## Fora do escopo

- Persistência e revogação do dispositivo no backend, tratadas na [TASK-AUTH-016](../../../docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md);
- tela de sessões ativas, ainda não especificada em nenhuma Feature Spec;
- desenho das telas e mensagens, tratado na [TASK-UX-009](../ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md).

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Refresh token e dispositivo" e "Retorno sem digitar a senha";
- [FEAT-AUTH-001 — Login por e-mail e senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md);
- [FEAT-AUTH-002 — Renovação do acesso](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md);
- [TASK-DOC-017](../../../docs/09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md), que registra o campo no contrato.

## Requisitos técnicos

- O identificador é aleatório, gerado por fonte criptograficamente segura, e não deriva de identificador do sistema operacional nem de características do aparelho;
- é guardado em armazenamento seguro da plataforma, não em armazenamento comum do aplicativo;
- o mesmo identificador é reutilizado em todos os logins seguintes no mesmo aparelho;
- o desbloqueio local é exigido apenas ao retomar o acesso com refresh token, não a cada requisição;
- renovações simultâneas com o mesmo refresh token devem ser evitadas, sob risco de disparar a detecção de reutilização descrita no ADR-005.

## Critérios de aceite

- [ ] No primeiro uso, o aplicativo gera um identificador de dispositivo e o guarda em armazenamento seguro.
- [ ] O identificador enviado no segundo login do mesmo aparelho é igual ao do primeiro.
- [ ] Reinstalar o aplicativo gera um identificador novo, e o acesso exige login por e-mail e senha.
- [ ] Encerrada a sessão, retomar o acesso exige desbloqueio por biometria ou PIN antes de qualquer chamada de renovação.
- [ ] Recusado ou cancelado o desbloqueio, o refresh token não é enviado e o aplicativo apresenta o login por e-mail e senha.
- [ ] Em aparelho sem biometria nem PIN configurados, o aplicativo apresenta o login por e-mail e senha.
- [ ] O identificador de dispositivo não é gravado em log nem enviado a qualquer destino além da Auth API.
- [ ] Duas telas que expirem ao mesmo tempo não disparam duas renovações concorrentes com o mesmo refresh token.

## Pendências

Nenhuma.

---

**Área:** [Frontend](../../../docs/00-governanca/areas/area-frontend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
