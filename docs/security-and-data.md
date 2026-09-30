# Segurança e tratamento de dados

Este documento registra o comportamento técnico atual. Ele não substitui revisão
jurídica, política corporativa de segurança ou política de privacidade destinada
aos usuários.

## Dados tratados

O app pode processar:

- e-mail e senha durante o login;
- access token e refresh token;
- identificador e e-mail do usuário autenticado;
- e-mail, assunto e mensagem em um futuro chamado de suporte;
- uma futura imagem anexada ao chamado;
- nome, setor, CPF e e-mail de colaboradores vinculados a uma propriedade.

CPF e e-mail de colaboradores só chegam a quem tem a permissão
`people.collaborators.personal-data.read` (hoje, administrador e RH). Para os
demais perfis o serviço omite os campos da resposta, em vez de a tela apenas
escondê-los. Hoje isso é aplicado no mock; o endpoint real precisa aplicar a
mesma regra no servidor. Confirmar com o jurídico a base legal e a necessidade
de exibir o CPF completo, e não mascarado, para esses perfis.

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
- Em Android e iOS, tokens e metadados são persistidos com Expo SecureStore.
- Na web, são persistidos em `sessionStorage` e permanecem acessíveis ao
  JavaScript da mesma origem até o encerramento da sessão do navegador.
- O logout remove access token, refresh token e metadados locais.
- Se a gravação da sessão falhar, o app tenta limpar todas as chaves.

O uso de `sessionStorage` exige prevenção rigorosa de XSS. Antes de disponibilizar
a versão web, avaliar se a autenticação deve usar cookies `HttpOnly`, `Secure` e
`SameSite`, o que requer suporte do backend.

## Expiração da sessão

Na restauração, o app interpreta `sessionExpiresAt`. Se a data for válida e já
tiver passado, os dados locais são removidos. Ainda não são aplicadas diretamente
as durações `expiresIn`, `refreshExpiresIn` ou `sessionExpiresIn`.

Pendências de implementação no app (as regras de refresh, revogação e validade
estão no [ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)):

- refresh automático;
- revogação no logout;
- bloqueio central de rotas;
- tratamento uniforme de HTTP 401;
- validação da integridade e do formato dos metadados restaurados.

## Rede

- Desenvolvimento local pode usar HTTP.
- Homologação e produção devem usar HTTPS.
- Certificados inválidos não devem ser contornados no app.
- Corpos de login, cabeçalhos de autorização e tokens nunca devem aparecer em
  logs, analytics, relatórios de erro ou capturas de depuração.

## Recuperação de senha

O fluxo, os limites e a resposta que não revela se a conta existe estão no
[ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md).
Cabe ao app não diferenciar, na interface, contas existentes e inexistentes.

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
- [ ] Refresh e revogação de tokens foram definidos.
- [ ] Deep links de reset são restritos e validados.
- [ ] Dependências foram verificadas quanto a vulnerabilidades conhecidas.
- [ ] Política de privacidade foi aprovada e publicada.
- [ ] Fluxo de suporte possui retenção e controles de anexos definidos.

## Reporte de vulnerabilidades

O canal corporativo para reporte ainda precisa ser definido. Se o repositório for
aberto a colaboradores externos, criar um `SECURITY.md` na raiz com versões
suportadas, contato privado e expectativa de resposta.
