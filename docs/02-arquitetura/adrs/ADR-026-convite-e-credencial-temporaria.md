---
tipo: adr
status: aprovado
identificador: ADR-026
decisao: aceito
modulo:
  - autenticacao-e-acessos
  - usuarios
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-026 — Convite e credencial temporária

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-06 |
| Decisores | Tech Lead; Eduardo Kipper, na revisão de 2026-12-08 (SPEC-010) |
| Revisão | Revisão da [TASK-DOC-048 — Unificar o convite em um e-mail, como no Figma](../../09-tasks/documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md): o convite passa a ter um único e-mail, enviado pela Auth API, com a senha temporária e o link de download do aplicativo, que vem da configuração própria da Auth API. Decisões do Tech Lead de 2026-10-23 (e-mail único) e de 2026-10-22 (origem do link e link não configurado). Em 2026-12-08, pela SPEC-010 (`specs/010-bloqueios-de-inativacao/`), acrescenta a seção "Cancelamento pela Estrutura Organizacional": cancelamento em lote sem ser quem convidou, revogação antes da mudança de situação, motivo e origem gravados e conclusão da operação de Estrutura Organizacional só depois da confirmação. Em 2026-12-09, o [ADR-056 — Reativação de usuário](ADR-056-reativacao-de-usuario.md) estende o comando de emissão à reativação e liga a troca obrigatória a toda senha temporária, e não à situação `convidado`, na SPEC-016 (PR #195). O restante permanece |

## Contexto

Em 2026-10-06, o Tech Lead decidiu substituir o cadastro conduzido pelo RH por um cadastro por convite, conforme a [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md):

- quem tem a permissão de convite informa o e-mail, a propriedade, o setor, o cargo e a data de admissão;
- o convidado recebe dois e-mails: um com o link de download do aplicativo e outro de primeiro acesso, com uma **senha temporária** válida por até 1 dia. Revisto pela decisão de 2026-10-23, descrita abaixo: o convite passa a ter um único e-mail;
- quem convidou pode reenviar ou cancelar o convite;
- no primeiro acesso, o aplicativo exige a troca de senha e, em seguida, o autocadastro com os dados obrigatórios;
- o código de seis dígitos do [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md) continua exclusivo da redefinição de senha.

O [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md) define que somente a Auth API grava e verifica a credencial, e que o Serviço de Usuários não armazena nem recebe senhas. Ele prevê entre os dois serviços apenas as consultas de e-mail e de situação, feitas pela Auth API, e o comando de revogação por usuário, feito pelo Serviço de Usuários. Nenhuma dessas chamadas cria uma credencial.

A [FEAT-USER-003 — Link de acesso para o novo usuário](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md) deixou em aberto o canal de envio, a validade do acesso temporário, a troca obrigatória de senha, o reenvio e o módulo dono do envio.

No teste de 2026-10-22, o convite gerou dois e-mails no Mailpit, como previa a versão anterior desta decisão: um com o link de download, enviado pelo Serviço de Usuários, e outro com a senha temporária, enviado pela Auth API. A tela do e-mail de boas-vindas no Figma, [EMAIL 01 · Primeiro acesso — Senha temporária](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2145-1064), reúne a senha e o download numa só mensagem. Em 2026-10-23, o Tech Lead decidiu que o convite segue o Figma, com um único e-mail, conforme a TASK-DOC-048. Em 2026-10-22, ele decidiu também que o link de download vem da configuração própria da Auth API, sem mudança no corpo da emissão, porque o link é o mesmo para todos os convites, e que, em homologação e produção, a Auth API não inicia sem o link configurado.

No ambiente local, o e-mail de redefinição de senha é enviado por SMTP para o Mailpit, sem conexão externa nem credencial, conforme o [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md) e o [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md). O provedor definitivo de e-mail é escolhido na [TASK-INFRA-007](../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md).

## Decisão

### Responsabilidades

| Responsabilidade | Serviço |
| --- | --- |
| Registrar o convite, o vínculo, a data de admissão e a situação do usuário | Serviço de Usuários |
| Validar o escopo da permissão de quem convida | Serviço de Usuários, conforme o [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md) |
| Gerar, guardar por hash e verificar a senha temporária | Auth API |
| Enviar o e-mail do convite, único, com a senha temporária e o link de download do aplicativo | Auth API |
| Manter o link de download do aplicativo na própria configuração | Auth API |
| Exigir a troca de senha antes de qualquer outro uso da sessão | Auth API |

A senha temporária nasce e é enviada na Auth API, e não passa pelo Serviço de Usuários. Assim, a regra de credencial do ADR-025 permanece intacta. Por isso, quem envia o e-mail único é a Auth API, que conhece a senha. O link de download não é segredo e é o mesmo para todos os convites: ele fica na configuração da Auth API, e o Serviço de Usuários não o informa na emissão. O Serviço de Usuários não envia e-mail no convite.

**Link não configurado.** Por decisão do Tech Lead de 2026-10-22, em homologação e produção a Auth API não inicia sem o link de download configurado. No ambiente local e no de teste, o link pode ser fictício, com valor fixo no `.env` e no `.env.example`. Assim, o e-mail do convite nunca sai sem o link.

### Comando de emissão da credencial temporária

A Auth API passa a expor ao Serviço de Usuários um comando interno e **idempotente** de emissão de credencial temporária, identificado pelo usuário:

1. o Serviço de Usuários registra o convite e o usuário com a situação `convidado`;
2. o Serviço de Usuários chama o comando da Auth API, informando o identificador do usuário e a validade;
3. a Auth API consulta o e-mail pelo identificador, pela consulta já prevista no ADR-025;
4. a Auth API gera a senha temporária, grava somente o hash, no formato do [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md), e envia o e-mail único do convite, com a senha temporária e o link de download da própria configuração;
5. a Auth API confirma a emissão só depois de persistir o hash e de aceitar o envio do e-mail;
6. o Serviço de Usuários só então apresenta o convite como enviado.

Se a Auth API falhar ou estiver indisponível, o convite não é apresentado como enviado. A operação preserva um estado que permite repetir com segurança, como a inativação do ADR-025. Repetir o comando para o mesmo convite não gera duas credenciais válidas.

**Revisão de 2026-12-09.** O mesmo comando emite a credencial temporária da reativação de usuário inativo, que também invalida a senha definitiva anterior. A troca obrigatória passa a valer para toda senha temporária, em qualquer situação que permita sessão. As regras estão no [ADR-056 — Reativação de usuário](ADR-056-reativacao-de-usuario.md).

### Senha temporária

- É gerada pela Auth API com gerador criptograficamente seguro e atende à política de senha do ADR-006.
- Vale por 24 horas a partir da emissão. Depois disso, o login com ela é recusado.
- Pode ser usada em mais de um login dentro da validade, até ser trocada. Isso evita que uma falha do aplicativo entre o login e a troca deixe o convidado sem acesso. Ela deixa de valer na primeira troca concluída.
- O valor bruto nunca é gravado, nem em log, nem em evento de auditoria, como os códigos do ADR-014.

### Reenvio e cancelamento

- **Reenvio:** o Serviço de Usuários chama de novo o comando de emissão. A Auth API invalida a senha temporária anterior, gera uma nova com nova validade de 24 horas e envia de novo o e-mail único do convite, com a nova senha e o link de download.
- **Cancelamento:** o Serviço de Usuários chama um comando idempotente de revogação da credencial temporária. A Auth API invalida a senha e revoga as sessões abertas com ela, pelo mesmo mecanismo da revogação por usuário do ADR-025. O Serviço de Usuários registra o convite como `convite cancelado`.
- **Expiração:** um convite não usado em 24 horas passa a `convite expirado`. Quem convidou pode reenviá-lo.

Reenvio e cancelamento só são aceitos enquanto o usuário estiver na situação `convidado` ou `convite expirado`. O reenvio de um convite expirado o devolve a `convidado`.

### Cancelamento pela Estrutura Organizacional

Revisão de 2026-12-08, pela SPEC-010. Pelas decisões da TASK-DOC-066, a inativação de propriedade, setor ou cargo e a retirada de setor do tipo ou de cargo da lista do setor cancelam os convites pendentes afetados. Esse cancelamento segue estas regras:

- **Quem cancela.** O cancelamento é pedido por Estrutura Organizacional, pela operação interna `cancelPendingInvitations` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), com o token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md). Não exige ser quem convidou nem a permissão `users.invitations.create`: a autorização é a da operação de Estrutura Organizacional, já conferida por ela. Quem fez essa operação é identificado pelo token encaminhado e registrado na auditoria.
- **Revogação antes da situação.** Para cada convite do alcance, o Serviço de Usuários registra o cancelamento como pendente, chama o comando de revogação da credencial temporária e só depois de todas as confirmações passa os convites a `convite cancelado`. Se a Auth API falhar, nenhuma situação muda, a operação de Estrutura Organizacional é recusada, e as credenciais já revogadas continuam revogadas: quem convidou recupera o convite pelo reenvio. O cancelamento individual continua com a ordem anterior.
- **Registro.** Cada cancelamento guarda o motivo, a operação de origem, o recurso de Estrutura Organizacional e a chave da operação, que tornam a repetição idempotente e servem à auditoria e ao aviso a quem enviou o convite, da SPEC-040 — Notificações do SURA (decisões DEC-048 q1 e DEC-060 do Suricato).
- **Uma operação só.** Estrutura Organizacional só conclui a operação dela depois de o Serviço de Usuários confirmar o cancelamento; sem a confirmação, recusa com 503 e não altera nada. Se a gravação final de Estrutura Organizacional falhar depois do cancelamento, os convites ficam cancelados, e o caso fica registrado em auditoria e log, com a chave da operação, para correção manual. Decisão de Eduardo Kipper de 2026-12-08, no esclarecimento da SPEC-010.

**Como desfazer.** As colunas novas de `invitation_cancellations` são anuláveis e podem ser retiradas por migração sem perda dos cancelamentos individuais. A permissão para cancelar sem ser quem convidou depende só da operação interna: retirar `cancelPendingInvitations` faz Estrutura Organizacional voltar a não cancelar convites, sem mudar o cancelamento individual.

### Troca obrigatória no primeiro acesso

O login com a senha temporária abre uma **sessão restrita**:

- a resposta de login informa que a troca de senha é obrigatória;
- a resposta de login e a de renovação trazem o campo `passwordChangeRequired`, verdadeiro enquanto a troca não for concluída;
- enquanto a sessão estiver restrita, toda rota protegida é negada com HTTP 403 e o código `AUTH_PASSWORD_CHANGE_REQUIRED`, exceto a troca de senha (`changePassword`), a identidade do usuário autenticado (`getCurrentUser`) e o encerramento de sessão (`logout`);
- o login com a senha temporária correta, mas vencida, é recusado com HTTP 401 e o código `AUTH_TEMPORARY_PASSWORD_EXPIRED`, para orientar o pedido de reenvio. Como só ocorre com a senha correta, não revela a existência do e-mail a quem não recebeu o convite;
- a troca reutiliza a operação `changePassword`, com a senha temporária como senha atual e a política de senha do ADR-006 aplicada à nova senha. No aplicativo, ela reutiliza a tela de troca de senha com o painel da política (TASK-AUTH-020 e TASK-AUTH-033);
- concluída a troca, a senha temporária deixa de valer, a sessão deixa de ser restrita e as demais sessões abertas com a senha temporária são revogadas.

A restrição é verificada no mesmo ponto em que toda requisição protegida já verifica se a sessão está ativa, conforme o ADR-025. Por isso, ela não exige nova consulta a outro serviço.

### Exceção ao ADR-019

O [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md) define que o HTTP 403 usa sempre o código `FORBIDDEN`, com a permissão exigida em `details.requiredPermission`. `AUTH_PASSWORD_CHANGE_REQUIRED` é a única exceção a essa regra, por decisão do Tech Lead de 2026-10-07:

- a sessão restrita não indica permissão ausente, e não há permissão a informar em `details.requiredPermission`;
- o cliente precisa tratá-la de forma diferente de `FORBIDDEN`, abrindo a troca de senha em vez de mostrar acesso negado, o que atende à regra de crescimento do catálogo do próprio ADR-019;
- o 401 não serve, porque o ADR-019 reserva o 401 para pedir renovação, e a renovação não resolve a restrição.

Os dois códigos novos entram no catálogo das [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

### Situações e transição para o cadastro pendente

As situações `convidado` e `cadastro pendente` permitem iniciar sessão, o que altera a aplicação de `RN-AUTH-01`. `convite expirado` e `convite cancelado` não permitem.

O Serviço de Usuários passa o usuário de `convidado` para `cadastro pendente` na primeira requisição autenticada que recebe dele. Essa requisição só é possível depois da troca de senha, porque a sessão restrita é negada antes de chegar ao serviço. Assim, a Auth API não precisa chamar o Serviço de Usuários para informar a troca.

O bloqueio do aplicativo até a conclusão do autocadastro é decidido na FEAT-USER-013 e não faz parte deste ADR.

### Envio no ambiente local

O e-mail do convite usa no ambiente local o mesmo mecanismo do e-mail de redefinição de senha: envio SMTP para o Mailpit. Em testes, um emissor que não envia nada substitui o envio. O provedor de homologação e produção segue a TASK-INFRA-007.

### Auditoria

A Auth API registra a emissão, o reenvio, a revogação e o vencimento da credencial temporária, além da troca obrigatória concluída. O Serviço de Usuários registra a criação, o reenvio, o cancelamento e a expiração do convite. Os eventos seguem o [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md) e não contêm a senha.

## O que muda no ADR-025

Este ADR complementa o ADR-025 sem revogar nenhuma de suas decisões:

- acrescenta dois comandos internos da Auth API chamados pelo Serviço de Usuários: a emissão e a revogação da credencial temporária;
- acrescenta as situações `convidado` e `cadastro pendente` às situações que permitem iniciar sessão;
- mantém a regra de que o Serviço de Usuários não armazena nem recebe senhas.

## Consequências

- O convite passa a depender da disponibilidade da Auth API e do envio de e-mail, além do Serviço de Usuários.
- O contrato interno da Auth API ganha os comandos de emissão e de revogação da credencial temporária.
- O contrato público da Auth API passa a informar a troca obrigatória no login e na renovação (`passwordChangeRequired`) e ganha os códigos `AUTH_PASSWORD_CHANGE_REQUIRED` (403) e `AUTH_TEMPORARY_PASSWORD_EXPIRED` (401).
- O catálogo de erros passa a ter uma exceção à regra do 403 do ADR-019.
- Desde a revisão de 2026-12-08, um convite pode ser cancelado sem pedido de quem convidou, pela Estrutura Organizacional, e o Serviço de Usuários grava o motivo e a origem de cada cancelamento. A operação de Estrutura Organizacional passa a depender da Auth API, pela revogação das credenciais.
- `changePassword` passa a ser o caminho do primeiro acesso. Isso antecipa a necessidade da [TASK-AUTH-032 — Implementar a alteração de senha autenticada](../../09-tasks/backend/task-auth-032-alterar-senha-autenticada.md).
- O Serviço de Usuários não envia e-mail no convite. O envio do e-mail de download, implementado antes da revisão de 2026-10-23, é retirado na [TASK-USER-020](../../09-tasks/backend/task-user-020-deixar-de-enviar-o-e-mail-de-download.md), e o e-mail único é implementado na [TASK-AUTH-041](../../09-tasks/backend/task-auth-041-enviar-e-mail-unico-do-convite.md). As duas Tasks chegam juntas à `dev`, para que o convidado não receba o link duas vezes nem nenhuma.
- A Auth API passa a manter o link de download do aplicativo na própria configuração, por ambiente, e não inicia em homologação nem em produção sem ele. No ambiente local e no de teste, o `.env` e o `.env.example` trazem um link fictício fixo.
- Todo serviço que verifica a sessão passa a respeitar a restrição da troca obrigatória.
- A credencial temporária trafega em texto claro dentro do e-mail. Por isso, a retenção do conteúdo pelo provedor de e-mail continua sendo um critério de escolha na TASK-INFRA-007.

## Alternativas consideradas

Sobre quem gera a senha temporária:

- **Serviço de Usuários gera a senha e a repassa à Auth API:** rejeitada porque contradiz o ADR-025 e espalha a credencial fora do serviço que a verifica.
- **Auth API gera a senha e a devolve ao Serviço de Usuários para envio:** rejeitada pelo mesmo motivo, já que a senha passaria pelo Serviço de Usuários.

Sobre o envio do convite:

- **Dois e-mails, um enviado por cada serviço, como na versão de 2026-10-06:** rejeitada em 2026-10-23 porque diverge da tela do e-mail no Figma, que reúne senha e download numa só mensagem;
- **Serviço de Usuários envia o e-mail único:** rejeitada porque a senha passaria pelo Serviço de Usuários, contra o ADR-025;
- **Link de download informado pelo Serviço de Usuários na emissão:** rejeitada em 2026-10-22 porque o link é o mesmo para todos os convites e a opção mudaria o corpo de `issueTemporaryPassword`.

Sobre o primeiro acesso:

- **Link com token no e-mail, em vez de senha temporária:** rejeitada por decisão de 2026-10-06, que reserva o token para a redefinição de senha.
- **Operação própria de primeiro acesso, separada de `changePassword`:** rejeitada por duplicar a validação da política de senha e a tela do aplicativo sem ganho funcional.
- **Senha temporária de uso único:** rejeitada porque uma falha do aplicativo entre o login e a troca deixaria o convidado sem acesso até um reenvio.

Sobre o cancelamento pela Estrutura Organizacional (revisão de 2026-12-08):

- **Mesma ordem do cancelamento individual, com a situação antes da revogação:** rejeitada porque toda falha da Auth API deixaria convites cancelados com a estrutura sem alteração.
- **Cancelar primeiro e devolver o convite a pendente se a estrutura falhar:** rejeitada porque reativaria uma credencial já revogada, contra este ADR.
- **Cancelar depois de concluir a operação de Estrutura Organizacional, com nova tentativa, rotina ou fila:** rejeitada porque mudaria o 503 já previsto no contrato de Estrutura Organizacional, e a fila exigiria ADR de mensageria.
- **Exigir `users.invitations.create` de quem inativa:** rejeitada porque quem inativa não é quem enviou os convites.

Sobre a transição para o cadastro pendente:

- **Auth API informa a troca ao Serviço de Usuários por chamada síncrona:** rejeitada por criar uma escrita da Auth API no Serviço de Usuários e um novo ponto de falha na troca de senha, sem ganho sobre a transição na primeira requisição.

## Pendências

> **PENDENTE:** definir o valor definitivo do link de download do aplicativo em cada ambiente, que depende das contas das lojas da [TASK-INFRA-012](../../09-tasks/infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md). A origem do valor, a configuração da Auth API, e o comportamento sem o link configurado estão decididos.


## Referências

- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `login` e `changePassword`;
- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `cancelPendingInvitations`;
- plano da SPEC-010, `specs/010-bloqueios-de-inativacao/plan.md`.
