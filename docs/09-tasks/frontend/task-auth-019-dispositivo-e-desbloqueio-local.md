---
tipo: task
status: aprovado
identificador: TASK-AUTH-019
modulo: autenticacao-e-acessos
area: frontend
execucao: concluida
atualizado_em: 2026-10-01
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-01
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-019 — Identificador de dispositivo e desbloqueio local no aplicativo

## Objetivo

Fazer o aplicativo gerar e guardar um identificador de dispositivo e exigir desbloqueio por biometria ou PIN do aparelho antes de usar o refresh token para retomar o acesso.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) amplia o refresh token para 7 dias e permite retomar o acesso sem digitar a senha.

O ponto crítico desta task: **o backend não verifica o desbloqueio local e não tem como verificá-lo** — ele apenas recebe um refresh token válido. A proteção da janela de 7 dias depende inteiramente do aplicativo. Um cliente que não implemente esta task reduz a segurança sem que o servidor perceba.

## Escopo

- Gerar um identificador aleatório de dispositivo no primeiro uso do aplicativo;
- guardar esse identificador no armazenamento seguro do aparelho;
- enviar o identificador no login;
- exigir desbloqueio por biometria ou PIN do aparelho antes de usar o refresh token para criar nova sessão;
- tratar a indisponibilidade ou a recusa do desbloqueio, levando o usuário ao login por e-mail e senha.

## Fora do escopo

- Persistência e revogação do dispositivo no backend, tratadas na [TASK-AUTH-016](../backend/task-auth-016-refresh-token-por-dispositivo.md);
- tela de sessões ativas, ainda não especificada em nenhuma Feature Spec;
- desenho das telas e mensagens, tratado na [TASK-UX-009](../ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md).

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Refresh token e dispositivo" e "Retorno sem digitar a senha";
- [FEAT-AUTH-001 — Login por e-mail e senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md);
- [FEAT-AUTH-002 — Renovação do acesso](../../03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md);
- [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md), que registra o campo no contrato.

## Requisitos técnicos

- O identificador é aleatório, gerado por fonte criptograficamente segura, e não deriva de identificador do sistema operacional nem de características do aparelho;
- é guardado em armazenamento seguro da plataforma, não em armazenamento comum do aplicativo;
- o mesmo identificador é reutilizado em todos os logins seguintes no mesmo aparelho;
- o desbloqueio local é exigido apenas ao retomar o acesso com refresh token, não a cada requisição;
- renovações simultâneas com o mesmo refresh token devem ser evitadas, sob risco de disparar a detecção de reutilização descrita no ADR-005.

## Critérios de aceite

- [x] No primeiro uso, o aplicativo gera um identificador de dispositivo e o guarda em armazenamento seguro.
- [x] O identificador enviado no segundo login do mesmo aparelho é igual ao do primeiro.
- [x] Reinstalar o aplicativo gera um identificador novo, e o acesso exige login por e-mail e senha.
- [x] Encerrada a sessão, retomar o acesso exige desbloqueio por biometria ou PIN antes de qualquer chamada de renovação.
- [x] Recusado ou cancelado o desbloqueio, o refresh token não é enviado e o aplicativo apresenta o login por e-mail e senha.
- [x] Em aparelho sem biometria nem PIN configurados, o aplicativo apresenta o login por e-mail e senha.
- [x] O identificador de dispositivo não é gravado em log nem enviado a qualquer destino além da Auth API.
- [x] Duas telas que expirem ao mesmo tempo não disparam duas renovações concorrentes com o mesmo refresh token.

## Registro da execução

Entrega em [SURA-Team/sura-app#29](https://github.com/SURA-Team/sura-app/pull/29). A evidência de cada critério está na descrição daquele PR.

### Feito também, além do escopo

Estas mudanças não estavam no escopo. Foram feitas nesta entrega para que a abertura do app e a retomada funcionem juntas, sem precisar de outra alteração depois:

- **Animação de abertura:** no React Native 0.86, `StyleSheet.absoluteFillObject` não existe mais. A abertura ficava abaixo da navegação, e o painel de login aparecia por cima da animação. Agora ela cobre a tela inteira, e nada do app aparece durante a animação.
- **Tela depois da abertura:** o app abre na landing com o login fechado, inclusive enquanto pede a biometria. O login abre por **Continuar** ou sozinho quando a retomada falha, com a orientação do estado 4.8 da [Especificação de UX/UI — Retomada de Acesso](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-retomada-de-acesso.md).
- **Ícones dos modais:** novos desenhos de sucesso, erro e aviso, e um ícone novo de sem conexão, usado nos modais da retomada.
- **Login em camelCase:** o login do app contra a API real estava quebrado desde a TASK-AUTH-016, que passou login e renovação para camelCase. O app foi ajustado junto, porque usa os mesmos campos.
- **HTTP 401 nas chamadas autenticadas:** o app leva o 401 ao fluxo de retomada, que é critério da [TASK-AUTH-020](task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md). A TASK-AUTH-020 só precisa conferir esse critério.

## Pendências

> **PENDENTE:** até a [TASK-AUTH-015](../backend/task-auth-015-sessao-deslizante.md) entrar na `dev` do `SURA`, a Auth API recusa renovar uma sessão encerrada. Até lá, a retomada contra a API real só funciona com a sessão ainda ativa; nos outros casos, o app cai no login.

> **PENDENTE:** a Auth API devolve `user` sem `roles` no login, embora o contrato exija o campo. Com a API real, o usuário entra sem papéis.

> **PENDENTE:** confirmar com UX o texto da permissão do Face ID: "O S.U.R.A. usa o Face ID para retomar seu acesso com segurança." O Face ID ainda não foi testado em aparelho, porque não funciona no Expo Go.

> **PENDENTE:** a versão web do app não envia o identificador de dispositivo, e a API real recusa esse login. A web ficou fora desta Task.

> **PENDENTE:** definir no contrato o tamanho máximo de `deviceIdentifier`. O app gera um UUID de 36 caracteres.

---

**Área:** [Frontend](../../00-governanca/areas/area-frontend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
