# Segurança e tratamento de dados

Este documento registra o comportamento técnico atual. Ele não substitui revisão
jurídica, política corporativa de segurança ou política de privacidade destinada
aos usuários.

## Dados tratados

O app pode processar:

- e-mail e senha durante o login;
- e-mail, código de seis dígitos, `resetToken` e nova senha durante a
  redefinição de senha, só em memória;
- access token e refresh token;
- identificador de dispositivo;
- identificador e e-mail do usuário autenticado;
- e-mail, assunto e mensagem em um futuro chamado de suporte;
- uma futura imagem anexada ao chamado;
- nome, telefone e e-mail do responsável e o contato de cada propriedade;
- a foto da propriedade, enviada ao Serviço de Arquivos (ADR-015);
- o rascunho de um formulário de cadastro (valores digitados e cópias dos
  arquivos escolhidos), guardado no aparelho; ver
  [Rascunho dos formulários](#rascunho-dos-formulários).
- as conversas e as mensagens do Chat (SPEC-022 e SPEC-024), só em memória,
  inclusive as mensagens ainda não enviadas (DEC-017 q4);
- os avisos da central de notificações e o token de push do aparelho
  (SPEC-040), só em memória.

A `photoUrl` de uma propriedade é temporária (ADR-015): o app a usa direto na
imagem e não a guarda. O envio do binário vai para a URL assinada devolvida
pelo `createFile`, sem o access token.

No estado atual, mensagens e anexos de suporte não são enviados a um serviço
remoto pelo aplicativo.

## Variáveis de ambiente

`EXPO_PUBLIC_API_BASE_URL` é pública e incorporada ao bundle. Ela deve conter
somente o endereço da API. Nunca armazenar em variáveis `EXPO_PUBLIC_*` senhas,
chaves privadas, tokens de serviço, credenciais de banco ou segredos de
assinatura.

## Credenciais e tokens

- A senha é enviada para o endpoint de login e não é persistida pelo código do
  app.
- A política de senha da interface fica em `src/features/auth/password-policy.js`
  (TASK-AUTH-020, conforme o ADR-006): toda entrada de senha acima de 72 bytes em
  UTF-8 é recusada antes do envio, sem truncagem, e as mensagens nunca repetem o
  valor digitado. A validação do servidor continua sendo a fonte de verdade.
- Em Android e iOS, tokens e metadados são persistidos com Expo SecureStore.
- Na web, são persistidos em `sessionStorage` e permanecem acessíveis ao
  JavaScript da mesma origem até o encerramento da sessão do navegador.
- O SecureStore usa `WHEN_UNLOCKED_THIS_DEVICE_ONLY`: os valores não migram
  para outro aparelho por backup do iOS.
- No Android, o plugin `expo-secure-store` exclui os dados do SecureStore do
  backup automático (opção `configureAndroidBackup`, ligada por padrão), porque
  as chaves do Android Keystore não sobrevivem à restauração. Se o app ganhar
  regras de backup próprias, essa exclusão precisa ser feita à mão.
- O logout remove access token, refresh token e metadados locais, mas não o
  identificador de dispositivo, e depois encerra a sessão no servidor
  (`POST /api/v1/auth/logout`, FEAT-AUTH-004) em segundo plano
  (`services/auth/session-logout.js`). Com o access token vencido, renova uma
  vez só para obter um token aceito pelo logout, sem gravar nada no aparelho.
  Sem conexão, a sessão do servidor continua válida até expirar.
- Se a gravação da sessão falhar, o app tenta limpar todas as chaves de sessão.

## Identificador de dispositivo

Regras na [TASK-AUTH-019](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md)
e no [ADR-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).
No código (`services/storage/device-identifier.js`):

- é um UUID v4 gerado por `Crypto.randomUUID()` (`expo-crypto`, fonte
  criptograficamente segura) no primeiro login, sem relação com identificadores
  do sistema ou do aparelho;
- fica no SecureStore, na chave `sura.device.identifier`, fora das chaves que o
  logout apaga, e é reutilizado em todos os logins do aparelho;
- só é enviado no corpo de `POST /api/v1/auth/login`; não deve ir para log, analytics
  nem relatório de erro;
- na web não existe.

### Reinstalação

No Android, desinstalar apaga o SecureStore. No iOS, o Keychain sobrevive à
desinstalação. Para que a reinstalação gere identificador novo e exija login,
`services/storage/install-marker.js` grava um arquivo marcador no diretório de
documentos do app (`expo-file-system`), que a desinstalação apaga. Ao abrir sem
o marcador, o app apaga identificador e tokens do SecureStore antes de qualquer
leitura e só então grava o marcador.

Consequência: na primeira abertura da versão que traz o marcador, quem já tinha
o app instalado também precisa entrar com e-mail e senha.

## Desbloqueio local e retomada do acesso

Os estados e textos estão na
[Especificação de UX/UI — Retomada de Acesso](https://github.com/SURA-Team/docs-sura/blob/main/docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-retomada-de-acesso.md).
No código (`services/auth/session-resume.js` e `providers/AuthProvider.jsx`):

- com refresh token guardado, a abertura do app pede o desbloqueio do aparelho
  (`expo-local-authentication`), depois que a animação de abertura termina;
- a biometria e o PIN, padrão ou senha do aparelho são aceitos; o app não cria
  PIN próprio e não lê nem guarda o dado biométrico;
- aparelho sem biometria nem PIN (`SecurityLevel.NONE`), desbloqueio recusado ou
  cancelado: o refresh token não é enviado e o app abre o login;
- nesses casos os tokens ficam guardados, porque não saíram do aparelho; a
  próxima abertura volta a pedir o desbloqueio;
- sem conexão depois do desbloqueio (`expo-network`), o refresh token não é
  enviado e **Tentar novamente** recomeça pelo desbloqueio;
- renovação recusada ou sem resposta apaga os tokens (não o identificador) e
  leva ao login, sem informar o motivo técnico;
- durante o uso, um HTTP 401 renova sem desbloqueio só enquanto a sessão local
  estiver ativa; ver [api-contract.md](api-contract.md#http-401-nas-chamadas-autenticadas).

O servidor não verifica o desbloqueio local: a proteção da janela de 7 dias do
refresh token depende deste fluxo.

O texto da permissão do Face ID (`NSFaceIDUsageDescription`, nos plugins
`expo-secure-store` e `expo-local-authentication` do `app.json`) ainda aguarda
confirmação de UX.

O uso de `sessionStorage` exige prevenção rigorosa de XSS. Antes de disponibilizar
a versão web, avaliar se a autenticação deve usar cookies `HttpOnly`, `Secure` e
`SameSite`, o que requer suporte do backend.

## Expiração da sessão

Na restauração, o app não decide se a sessão vale: sem refresh token, não há o
que retomar; com ele, a abertura entra no fluxo de desbloqueio e a validade fica
com o servidor. Ainda não são aplicadas diretamente as durações `expiresIn`,
`refreshExpiresIn`, `sessionInactivityTimeout` ou `sessionAbsoluteTimeout`
(estes dois só estimam a sessão local, em `session-activity.js`). O
`sessionInactivityTimeout` também é a janela de interação da conexão em tempo
real do Chat: sem toque do colaborador dentro dela, o app não reabre a conexão
nem chama a API por causa de um evento, para que a conexão não estenda a
sessão (ADR-043, item 4).

Pendências de implementação no app (as regras de refresh, revogação e validade
estão no [ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)):

- bloqueio central de rotas;
- validação da integridade e do formato dos metadados restaurados.

## Rede

- Desenvolvimento local pode usar HTTP.
- Homologação e produção devem usar HTTPS.
- Certificados inválidos não devem ser contornados no app.
- Corpos de login, cabeçalhos de autorização e tokens nunca devem aparecer em
  logs, analytics, relatórios de erro ou capturas de depuração.
- A conexão em tempo real do Chat abre o `url` devolvido por
  `createRealtimeTicket`, com o ticket de uso único e validade de 60 segundos
  na query (ADR-043). O app não registra esse `url` nem guarda o ticket, e o
  access token não vai no WebSocket.

## Recuperação de senha

O fluxo, os limites e a resposta que não revela se a conta existe estão no
[ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md).
Cabe ao app não diferenciar, na interface, contas existentes e inexistentes.

No código (TASK-AUTH-033, `features/auth/components/AuthFlow` e
`features/auth/password-reset-model.js`):

- o pedido e o reenvio do código mostram sempre o mesmo texto, sem o e-mail
  informado e sem a `message` da resposta;
- o código digitado é limpo do campo a cada recusa e não aparece em mensagem;
- o `resetToken` fica só no estado em memória do `AuthFlow`: não vai para o
  SecureStore, o `sessionStorage` nem log, serve só para a chamada a
  `resetPassword` e é descartado ao sair da nova senha, ao concluir, ao
  recomeçar o fluxo ou ao fechar o painel de login;
- a nova senha e a confirmação passam pela política de senha da interface e não
  são truncadas; a recusa do servidor mostra um texto fixo, sem o valor
  digitado.

## Arquivos

Comportamento do app com o Serviço de Arquivos (TASK-ARQ-005); as regras estão no
[ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
e no [ADR-023](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).

- O binário vai direto ao armazenamento pela URL assinada de escrita, sem o
  access token e sem passar pelos serviços.
- O app recusa tipo e tamanho antes do envio só para orientar o colaborador; a
  verificação que vale é a do servidor.
- A URL de leitura fica só em memória, sai da tela em `expiresAt` e nunca dura
  mais de 15 minutos no app. A imagem é carregada sem cache (`cachePolicy="none"`).
- Um arquivo em verificação não tem pré-visualização, e a interface não diz o
  motivo de uma recusa na verificação.

## Rascunho dos formulários

Comportamento do mecanismo da [SPEC-014](../../../specs/014-rascunho-de-formularios/spec.md). As decisões técnicas
são as D1 a D12 do [plano](../../../specs/014-rascunho-de-formularios/plan.md).

- **Onde fica:** no Android e no iOS, os valores ficam no `expo-secure-store`
  com `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, em partes de até 2.000 bytes, nas chaves
  `sura.draft.<userId>.<formType>.<n>`, com o índice em `sura.drafts.index`. Um
  rascunho por usuário e por tipo de cadastro.
- **Cópias dos arquivos:** em `Paths.cache/sura-drafts/<userId>/<formType>/`,
  com nome aleatório (`randomUUID`) e a extensão original. O nome original fica
  só nos metadados do rascunho.
- **Web:** os valores ficam no `sessionStorage`, sem cópia de arquivo; ao
  restaurar, o arquivo precisa ser escolhido de novo (D3).
- **Validade:** 7 dias desde a última gravação; a data mais de 24 horas no
  futuro também conta como vencida (D10). A varredura apaga os vencidos ao
  abrir o app e quando ele volta ao primeiro plano (D4).
- **Quando é apagado:** depois do envio com sucesso, ao começar de novo, no
  logout, no HTTP 401 depois da renovação, na renovação recusada pelo servidor,
  na sessão restrita descartada e na reinstalação; no login, saem os rascunhos
  de outros usuários. Desbloqueio cancelado e falha de rede não apagam (D5).
- **Logs:** nenhum módulo do rascunho registra valores, nomes de arquivo ou
  caminhos em `console` nem em mensagens de erro.
- **Configuração:** `services/drafts/draft-config.js` (`DRAFT_CONFIG`, D12) fixa
  a validade, a cópia dos arquivos e os tipos ligados (`enabledFormTypes`). A
  lista começou vazia (DEC-104). Hoje só o cadastro de propriedade está ligado,
  e guarda só nome, tipo, CNPJ e endereço; responsáveis, telefone, e-mail,
  observações e foto não vão para o aparelho (DEC-127 e DEC-129;
  [SPEC-041](../../../specs/041-rascunho-no-cadastro-de-propriedade/spec.md)).

> **PENDENTE:** o parecer de LGPD do Jurídico sobre guardar o rascunho no
> aparelho (FR-013). Os demais cadastros, e os campos com dado pessoal da
> propriedade, só entram com o parecer registrado.

> **PENDENTE (Tech Lead):** confirmar, na documentação do Android e do iOS, que
> o cache fica fora do backup automático, para o pedido de parecer (nota da T002
> na [pesquisa](../../../specs/014-rascunho-de-formularios/research.md)).

## Notificações

Comportamento do app com o Serviço de Notificações
([SPEC-040](../../../specs/040-notificacoes-do-sura/spec.md)); as regras estão no
[ADR-060](../../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md)
e no [Contrato OpenAPI de Notificações](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml).

- A permissão do sistema é pedida uma vez, depois do primeiro login com o acesso
  liberado. Com ela negada, o app não registra o aparelho e apaga o registro
  anterior. O `google-services.json` do Firebase fica fora do repositório, e as
  credenciais do FCM e do APNs são do `notifications-api`, nunca do app.
- O token de push vai só ao `registerPushDevice`, junto com o identificador de
  dispositivo; nunca vai a log nem é gravado pelo app. No logout, o registro é
  removido antes de os tokens da sessão saírem.
- O conteúdo do push e o texto dos avisos vêm prontos do servidor. O app não
  guarda avisos no aparelho: o resumo do sino e a última lista da central ficam
  em memória e saem no logout.
- O aviso tocado só abre o item depois de o serviço do módulo confirmar o acesso.
  O toque sem sessão fica pendente, em memória, até o login, e é descartado se
  quem entra for outra pessoa.
- Na web não há push.

## Suporte e anexos

Antes de ativar o envio real:

- informar finalidade, retenção e destinatários dos dados;
- validar tipo e tamanho do arquivo no cliente e no servidor;
- verificar conteúdo malicioso no backend;
- remover metadados desnecessários das imagens quando aplicável;
- proibir o envio de senhas e credenciais;
- definir autenticação e autorização do endpoint;
- confirmar o prazo de resposta mostrado na interface.

## Checklist para revisão de segurança

- [ ] Produção usa somente HTTPS.
- [ ] Identificadores e URLs de produção foram aprovados.
- [ ] Logs foram revisados para dados sensíveis.
- [ ] Rotas autenticadas possuem proteção central.
- [x] Revogação de tokens no logout foi implementada.
- [ ] Dependências foram verificadas quanto a vulnerabilidades conhecidas.
- [ ] Política de privacidade foi aprovada e publicada.
- [ ] Fluxo de suporte possui retenção e controles de anexos definidos.
- [ ] Parecer de LGPD registrado antes de ligar o rascunho em um cadastro.

## Reporte de vulnerabilidades

O canal corporativo para reporte ainda precisa ser definido. Se o repositório for
aberto a colaboradores externos, criar um `SECURITY.md` na raiz com versões
suportadas, contato privado e expectativa de resposta.
