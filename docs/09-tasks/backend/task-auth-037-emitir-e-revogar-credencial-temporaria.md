---
tipo: task
status: aprovado
identificador: TASK-AUTH-037
execucao: concluida
modulo:
  - autenticacao-e-acessos
  - usuarios
area: backend
atualizado_em: 2026-10-21
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - execucao/concluida
---

# TASK-AUTH-037 — Emitir e revogar a credencial temporária do convite

## Objetivo

Implementar na Auth API os dois comandos internos da `RF-AUTH-27`, chamados pelo Serviço de Usuários: a **emissão** da senha temporária do convidado, com o envio do e-mail de primeiro acesso, e a **revogação** dessa senha, com o encerramento de todas as sessões do usuário. Implementar também a recusa da senha temporária vencida no login (`RN-AUTH-39`).

## Contexto

Módulo de Autenticação e Acessos, a serviço do convite de funcionário do módulo de Usuários.

O [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito) define que a senha temporária nasce, é guardada por hash e é enviada pela Auth API, sem passar pelo Serviço de Usuários. O Serviço de Usuários registra o convite e chama a Auth API por dois comandos internos e idempotentes, um de emissão e outro de revogação. O reenvio do convite chama de novo a emissão, que invalida a senha anterior.

A `RF-AUTH-27` registra esses comandos, mas não há Task que os implemente, e o contrato interno da Auth API ainda não os documenta, como diz a pendência da própria RF. Sem eles, a [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](task-user-005-implementar-cadastro-de-usuario.md) não pode ser concluída. Ela traz essa ausência na seção "Bloqueada por".

Duas entregas já concluídas servem de base:

- a [TASK-AUTH-030](task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), em que a Auth API guarda só a credencial e consulta e-mail e situação no Serviço de Usuários. Desde ela, `invited` já é uma situação que inicia sessão, conforme a `RN-AUTH-01`;
- a [TASK-AUTH-031](task-auth-031-expor-revogacao-imediata-por-usuario.md), que expõe a revogação de sessões por usuário. O ADR-026 manda usar esse mesmo mecanismo no cancelamento.

A [TASK-AUTH-036](task-auth-036-devolver-password-change-required-no-login-e-no-refresh.md) devolve `passwordChangeRequired` e cria na sessão a marcação de sessão restrita. Em 2026-10-18, Eduardo Kipper decidiu a primeira pendência dela pela alternativa (a): quem preenche a marcação é o login com a senha temporária, nesta Task.

Também em 2026-10-18, ele decidiu como o Serviço de Usuários fica sabendo do vencimento: a emissão devolve a validade (`expiresAt`), o Serviço de Usuários a guarda e trata o convite como expirado quando ela passa. A Auth API não precisa avisar ninguém.

O ADR-026 diz que o Serviço de Usuários chama a emissão informando o identificador e a validade. Em 2026-10-19, João Emanuel Danielski, responsável por esta Task, decidiu que a validade é fixa em 24 horas e definida pela Auth API, conforme a `RN-AUTH-39`: o Serviço de Usuários informa só o identificador e recebe a validade em `expiresAt`. O ajuste do ADR-026 está em Pendências.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-037-emitir-e-revogar-credencial-temporaria`
- **Responsável:** João Emanuel Danielski

## Escopo

- Registrar as duas operações internas no [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), com consumidor `usuarios`, seguindo o padrão de `revokeUserSessions` no nome, no caminho e nos códigos de erro, conforme a decisão de Eduardo Kipper de 2026-10-18. A entrada inválida responde HTTP 400 com `VALIDATION_ERROR` (ADR-011), como as demais operações desde a TASK-AUTH-025, sem a ressalva de HTTP 422 que o contrato ainda traz em `revokeUserSessions`;
- **emissão:** receber o identificador do usuário, consultar o e-mail no Serviço de Usuários pela consulta do ADR-025, gerar a senha temporária, gravar somente o hash e a validade, fixa em 24 horas e definida pela Auth API (`RN-AUTH-39`), enviar o e-mail de primeiro acesso e só então confirmar, devolvendo a validade em `expiresAt`;
- **reemissão:** uma nova emissão para o mesmo usuário invalida a senha temporária anterior e gera outra, com nova validade;
- **revogação:** invalidar a senha temporária e revogar todas as sessões e refresh tokens do usuário, pelo mecanismo da TASK-AUTH-031, sem filtrar pela origem da sessão;
- **login:** aceitar a senha temporária dentro da validade, marcando a sessão como restrita na marcação criada pela TASK-AUTH-036, e recusar a senha temporária correta, mas vencida, com HTTP 401 e `AUTH_TEMPORARY_PASSWORD_EXPIRED`;
- registrar auditoria da emissão, da reemissão, da revogação e do login recusado por vencimento, sem a senha;
- usar no ambiente local o mesmo envio de e-mail da redefinição de senha (SMTP para o Mailpit), e em testes um emissor que não envia nada.

## Fora do escopo

- O registro do convite, do vínculo, da situação e do e-mail com o link de download, que ficam no Serviço de Usuários, na TASK-USER-005;
- a negação das rotas protegidas com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED` na sessão restrita (`RN-AUTH-38`), tratada na [TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso](task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md);
- a criação da marcação de sessão restrita e do campo `passwordChangeRequired`, entregues pela TASK-AUTH-036;
- a troca de senha pela `changePassword` e seus efeitos sobre a senha temporária e as demais sessões, tratados na [TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso](task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md) e no ADR-026;
- a passagem do convite para `convite expirado` no Serviço de Usuários, que usa o `expiresAt` devolvido pela emissão, na TASK-USER-005;
- a definição da autenticação entre serviços, que depende de ADR próprio ainda não criado.

## Regras e referências

- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md), Feature Spec de origem da `RF-AUTH-27`;
- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seções "Comando de emissão da credencial temporária", "Senha temporária", "Reenvio e cancelamento", "Envio no ambiente local" e "Auditoria";
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto à consulta de e-mail pelo identificador e à revogação por usuário;
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto à política de senha e ao formato do hash;
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-27`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01`, `RN-AUTH-38` e `RN-AUTH-39`;
- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): `login` e `revokeUserSessions`;
- [TASK-AUTH-031 — Expor revogação imediata por usuário](task-auth-031-expor-revogacao-imediata-por-usuario.md).

## Dependências

Bloqueada por: [TASK-AUTH-036](task-auth-036-devolver-password-change-required-no-login-e-no-refresh.md), somente quanto à marcação de sessão restrita, que ela cria e esta Task preenche. Os demais critérios não dependem dela. As bases (TASK-AUTH-030 e TASK-AUTH-031) estão concluídas.

Desbloqueia: [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](task-user-005-implementar-cadastro-de-usuario.md).

## Requisitos técnicos

- A senha temporária é gerada com gerador criptograficamente seguro e atende à política de senha do ADR-006;
- o valor bruto nunca é gravado nem aparece em resposta, log ou evento de auditoria;
- os dois comandos são idempotentes: repetir a emissão com a mesma chave idempotente não gera uma segunda senha válida nem um segundo e-mail, e repetir a revogação não é erro;
- a emissão só é confirmada depois de persistir o hash e de o envio do e-mail ser aceito; sem isso, nenhuma senha temporária nova fica válida;
- a indisponibilidade do Serviço de Usuários ou do envio de e-mail resulta em HTTP 503 com `SERVICE_UNAVAILABLE`;
- como `revokeUserSessions`, as duas operações só respondem nos ambientes `local` e `test` enquanto a autenticação entre serviços não for definida, conforme confirmado por Eduardo Kipper em 2026-10-18;
- a sessão com `passwordChangeRequired: true` sem a negação das rotas protegidas contraria o ADR-026. Por isso, como diz a TASK-AUTH-036, esta entrega e a do HTTP 403 com `AUTH_PASSWORD_CHANGE_REQUIRED` (`RN-AUTH-38`) chegam juntas à homologação. Até lá, a restrição a `local` e `test` cobre o risco.

## Critérios de aceite

- [x] A emissão para um usuário convidado grava somente o hash de uma senha que atende à política do ADR-006, com validade de 24 horas, envia o e-mail de primeiro acesso ao e-mail informado pelo Serviço de Usuários e só então confirma, devolvendo em `expiresAt` a mesma validade gravada.
- [x] Repetir a emissão com a mesma chave idempotente não gera uma segunda senha válida nem envia outro e-mail.
- [x] Uma nova emissão para o mesmo usuário invalida a senha temporária anterior: o login com a anterior falha, e o login com a nova funciona.
- [x] Com o envio de e-mail ou o Serviço de Usuários indisponível, a emissão retorna HTTP 503 com `SERVICE_UNAVAILABLE`, e nenhuma senha temporária nova fica válida.
- [x] O login com a senha temporária dentro da validade abre a sessão do convidado marcada como restrita, e o login e a renovação dessa sessão devolvem `passwordChangeRequired: true`.
- [x] O login com a senha temporária correta, mas vencida, retorna HTTP 401 com `AUTH_TEMPORARY_PASSWORD_EXPIRED`; com senha incorreta, retorna a resposta neutra `AUTH_LOGIN_FAILED`.
- [x] A revogação invalida a senha temporária e revoga todas as sessões e refresh tokens do usuário, pelo mecanismo da TASK-AUTH-031; repeti-la não é erro e não muda mais nada.
- [x] A emissão, a reemissão, a revogação e o login recusado por vencimento geram eventos de auditoria, e nenhum evento, log ou resposta contém a senha temporária.
- [x] As duas operações estão documentadas no contrato de Autenticação e Acessos, e o teste de contrato confirma que a implementação coincide com ele.

## Pendências

> **PENDENTE:** criar e aprovar o ADR de autenticação entre serviços antes de habilitar as duas operações fora do ambiente local.

> **PENDENTE:** ajustar o ADR-026, que diz que o Serviço de Usuários informa a validade na emissão, para registrar que ela é fixa em 24 horas e definida pela Auth API, conforme a decisão de 2026-10-19 registrada no Contexto.

> **PENDENTE:** atualizar a pendência da `RF-AUTH-27`, que ainda diz que o contrato interno da Auth API não existe, embora `revokeUserSessions` já esteja nele.

Resolvidas por Eduardo Kipper em 2026-10-18:

- **Contrato:** as duas operações seguem o padrão de `revokeUserSessions` no nome, no caminho e nos códigos de erro;
- **Sessão restrita:** alternativa (a) da TASK-AUTH-036, em que o login com a senha temporária, nesta Task, preenche a marcação;
- **Convite expirado:** a emissão devolve `expiresAt`, e o Serviço de Usuários trata o convite como expirado quando a validade passa, sem aviso da Auth API;
- **Ambientes:** só `local` e `test` até o ADR de autenticação entre serviços.
