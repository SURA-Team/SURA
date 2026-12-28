---
tipo: task
status: aprovado
identificador: TASK-AUTH-033
execucao: concluida
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-033 — Implementar no aplicativo a redefinição de senha em três etapas

## Objetivo

Substituir, no aplicativo, a solicitação de redefinição por link pelo fluxo de três etapas do ADR-014 — e-mail, código de seis dígitos e nova senha —, aplicando à nova senha a política do ADR-006.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native (`SURA-Team/sura-app`). Hoje a tela "Esqueci minha senha" só pede o e-mail e promete um link; o app não tem tela de nova senha. O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define o fluxo com código de seis dígitos enviado por e-mail, validação explícita e `resetToken` de uso único, e os wireframes das três telas já existem no Figma.

A [TASK-AUTH-020](task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) entregou a política de senha da interface (`src/features/auth/password-policy.js`) e o indicador `PasswordRequirements`, sem uma tela de nova senha onde aplicá-los. Esta Task é essa tela.

O backend do fluxo é a [TASK-AUTH-027](../backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md). Enquanto ela não estiver concluída, o fluxo é exercitado pelo modo mock do aplicativo.

## Escopo

- Reescrever a solicitação (frame AUTH 03.1) para chamar `forgotPassword` e apresentar a resposta neutra;
- criar a verificação do código (frame AUTH 03.2), com envio a `verifyPasswordCode` e reenvio do código;
- criar a nova senha (frame AUTH 03.3), com nova senha e confirmação, enviadas a `resetPassword` com o `resetToken`;
- aplicar à nova senha `validateNewPassword` e o `PasswordRequirements`, e o limite de 72 bytes em UTF-8 à nova senha e à confirmação;
- tratar os códigos de erro das operações `verifyPasswordCode` e `resetPassword` do contrato;
- atualizar o serviço de autenticação e o modo mock para as três operações, com cenários determinísticos dos códigos de erro.

## Fora do escopo

- Implementação do fluxo no backend, tratada na [TASK-AUTH-027](../backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md);
- validação da senha no servidor, tratada na [TASK-AUTH-017](../backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md);
- migração dos caminhos para `/api/v1`, tratada na [TASK-AUTH-024](task-auth-024-acompanhar-migracao-no-aplicativo.md);
- cadastro e alteração de senha pelo usuário autenticado, que dependem de definições registradas em Pendências;
- conteúdo do e-mail que entrega o código.

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito);
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito);
- [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `forgotPassword`, `verifyPasswordCode` e `resetPassword`;
- [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md), seções 3.2, 3.3, 4, 5 e 7;
- [Inventário de páginas e frames — Wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md): [AUTH 03.1 · Recuperar senha — Esqueci minha senha](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2012-1958), [AUTH 03.2 · Recuperar senha — Verificar código](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2037-580) e [AUTH 03.3 · Recuperar senha — Criar nova senha](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2012-1847).

## Requisitos técnicos

- A política de senha vem de `src/features/auth/password-policy.js`, entregue pela TASK-AUTH-020; não duplicar as regras nem as mensagens;
- a validação no cliente é conveniência: a resposta do servidor continua sendo a fonte de verdade;
- o tamanho da senha é medido em bytes UTF-8, e a entrada nunca é truncada;
- a senha, o código e o `resetToken` não são registrados em log nem em relatório de erro, e as mensagens não repetem nenhum deles;
- o `resetToken` é usado somente para a chamada a `resetPassword` e não é gravado no armazenamento do aparelho;
- a resposta da solicitação e a do reenvio são as mesmas para e-mail cadastrado e não cadastrado, e não repetem o e-mail informado.

## Critérios de aceite

- [x] A solicitação chama `POST /auth/password/forgot` e, após toda solicitação aceita, apresenta o título "Confira seu e-mail", a mensagem "Se esse e-mail estiver cadastrado, enviaremos um código de 6 dígitos." e a ação "Digitar código".
- [x] O conteúdo apresentado após a solicitação é o mesmo para um e-mail cadastrado e para um não cadastrado, e não repete o e-mail informado.
- [x] Um reenvio aceito apresenta "Se esse e-mail estiver cadastrado, enviaremos um novo código."
- [x] A verificação só envia a `POST /auth/password/verify-code` um código com exatamente seis dígitos.
- [x] As respostas `PASSWORD_CODE_INVALID`, `PASSWORD_CODE_EXPIRED`, `PASSWORD_CODE_ALREADY_USED` e `PASSWORD_CODE_ATTEMPTS_EXCEEDED` mantêm o usuário no fluxo e não exibem o código digitado.
- [x] O campo da nova senha mostra, enquanto o usuário digita, quais das quatro classes ainda faltam.
- [x] Uma nova senha com menos de 8 caracteres não é submetida.
- [x] Uma nova senha ou confirmação com mais de 72 bytes em UTF-8 não é submetida e apresenta "Sua senha é muito longa.", sem repetir a senha.
- [x] Uma nova senha com exatamente 72 bytes em UTF-8 que atende às quatro classes, com confirmação igual, é enviada a `POST /auth/password/reset` com o `resetToken`.
- [x] As respostas `PASSWORD_RESET_TOKEN_INVALID`, `PASSWORD_RESET_TOKEN_EXPIRED` e `PASSWORD_RESET_TOKEN_ALREADY_USED` não deixam o usuário preso na tela de nova senha.
- [x] Uma nova senha recusada pelo servidor apresenta uma mensagem sem exibir o valor digitado.
- [x] O `resetToken` não aparece no armazenamento do aparelho nem em log após o fluxo.
- [x] O modo mock reproduz de forma determinística cada código de erro listado acima, e os cenários têm testes automatizados.

## Pendências

> **PENDENTE:** o documento de mensagens não define os textos para código inválido, expirado, já utilizado e tentativas esgotadas, nem para `resetToken` inválido, expirado ou já utilizado (a seção 1 coloca "os demais erros de recuperação" fora do escopo). Definir os textos com Produto/UX antes da implementação.

> **PENDENTE:** não há especificação de UX/UI do fluxo de recuperação. Definir o comportamento do reenvio enquanto os 60 segundos do ADR-014 não passam, o destino depois de tentativas esgotadas e de `resetToken` expirado, e a tela exibida após a redefinição concluída.

> **PENDENTE — conflito documental herdado da TASK-AUTH-020:** o critério original da TASK-AUTH-020 pedia apresentar a mensagem retornada pelo servidor quando a senha é recusada, enquanto a seção 7 do [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md) proíbe interpolar o conteúdo recebido do backend. Definir qual orientação prevalece para o texto exibido; o critério desta Task exige apenas que o valor digitado não apareça.

> **PENDENTE — herdado da TASK-AUTH-020:** o ADR-006 não define quais caracteres contam como maiúscula, minúscula, número e símbolo. A política da interface adota as categorias Unicode e trata como símbolo qualquer caractere que não seja letra, número ou espaço; a definição precisa ser confirmada e alinhada com a [TASK-AUTH-017](../backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md).

> **PENDENTE — fora desta Task:** a política de senha também deve ser aplicada à senha criada no cadastro e à alteração de senha pelo usuário autenticado. A senha do cadastro passou a ser criada no primeiro acesso, definido em 2026-10-06 na [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md), que reutiliza a tela de troca de senha com o painel da política e ainda não tem Task de frontend; a alteração (`RF-AUTH-24`, operação `changePassword` do contrato) tem o backend previsto na [TASK-AUTH-032 — Implementar a alteração de senha autenticada](../backend/task-auth-032-alterar-senha-autenticada.md), ainda não executada, mas não tem wireframe nem Task de frontend. Criar as Tasks de frontend quando essas definições existirem.
