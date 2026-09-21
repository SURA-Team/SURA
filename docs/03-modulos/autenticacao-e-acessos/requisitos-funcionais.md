# Requisitos funcionais — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |
| Público-alvo | Produto, desenvolvimento, qualidade e responsáveis técnicos |

## Orientações de leitura

Os identificadores `RF-A01` a `RF-A14` foram preservados para manter a rastreabilidade com a fonte, embora a convenção atual recomende o prefixo `RF-AUTH`. Regras reutilizadas foram separadas em [Regras de negócio](regras-de-negocio.md); decisões técnicas e requisitos não funcionais permanecem em seus documentos próprios.

Todos os itens estão sujeitos à validação de Produto. Os critérios abaixo foram convertidos em checklist, sem adicionar comportamento que não constava na fonte.

## Requisitos

### RF-A01 — Autenticar por e-mail e senha

O sistema deve permitir que o usuário se autentique utilizando e-mail e senha.

Regras relacionadas: `RN-AUTH-01`, `RN-AUTH-02` e `RN-AUTH-03`.

#### Critérios de aceite

- [ ] Credenciais válidas de um usuário autorizado a autenticar iniciam uma sessão e disponibilizam as credenciais de acesso aplicáveis.
- [ ] Credenciais inválidas não iniciam uma sessão e produzem resultado de falha padronizado.
- [ ] Usuários impedidos de autenticar conforme `RN-AUTH-01` não iniciam uma sessão.

### RF-A02 — Emitir access token

Após uma autenticação válida, o sistema deve emitir um access token com as informações necessárias para a autorização.

Decisão relacionada: [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

#### Critérios de aceite

- [ ] O token emitido pode ter sua integridade e autenticidade verificadas.
- [ ] Tokens inválidos ou expirados são rejeitados.
- [ ] O token contém somente as informações aprovadas para autorização.

### RF-A03 — Emitir refresh token

O sistema deve emitir um refresh token vinculado ao usuário e à sessão para permitir a renovação do acesso sem novo login.

Regras relacionadas: `RN-AUTH-04`. Decisão relacionada: [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

#### Critérios de aceite

- [ ] Um refresh token válido pode ser usado somente no contexto ao qual está vinculado.
- [ ] Refresh tokens expirados, inválidos ou revogados são rejeitados.

### RF-A04 — Renovar o acesso

O sistema deve permitir a renovação do acesso mediante refresh token válido e situação de usuário compatível com a autenticação.

Regras relacionadas: `RN-AUTH-01` e `RN-AUTH-04`. Decisão relacionada: [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

#### Critérios de aceite

- [ ] Um refresh token válido, não expirado e não revogado permite emitir novo acesso para um usuário autorizado a autenticar.
- [ ] Um refresh token inválido, expirado, revogado ou comprometido não permite emitir tokens.
- [ ] A renovação é negada quando a situação do usuário impede autenticação.

### RF-A05 — Encerrar sessão

O sistema deve permitir que o usuário encerre sua sessão.

Regra relacionada: `RN-AUTH-05`.

#### Critérios de aceite

- [ ] O encerramento invalida a capacidade de renovar a sessão encerrada.
- [ ] Uma tentativa posterior de renovação da sessão encerrada é rejeitada.

### RF-A06 — Redefinir senha

O sistema deve permitir que o usuário solicite e conclua a redefinição de senha por meio de uma comprovação temporária e de uso único.

Regras relacionadas: `RN-AUTH-06` e `RN-AUTH-07`. Decisão relacionada: [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md).

#### Critérios de aceite

- [ ] O usuário recebe instruções de redefinição pelo canal aprovado.
- [ ] A comprovação de redefinição expirada, inválida ou já utilizada é rejeitada.
- [ ] A conclusão da redefinição invalida as sessões anteriores conforme `RN-AUTH-07`.

### RF-A07 — Controlar acesso por perfil e permissão

O sistema deve controlar o acesso às funcionalidades protegidas de acordo com os perfis e as permissões atribuídos ao usuário.

Regra relacionada: `RN-AUTH-08`. Decisão relacionada: [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

#### Critérios de aceite

- [ ] Uma operação protegida é autorizada somente quando o usuário possui a permissão aplicável.
- [ ] A ausência de permissão produz resultado de acesso negado sem executar a operação.

### RF-A08 — Bloquear temporariamente tentativas inválidas

O sistema deve bloquear temporariamente novas autenticações quando o limite vigente de tentativas consecutivas inválidas for atingido.

Regra relacionada: `RN-AUTH-09`.

#### Critérios de aceite

- [ ] O bloqueio é aplicado quando o limite aprovado é atingido.
- [ ] Novas autenticações são rejeitadas durante o período do bloqueio.
- [ ] O acesso volta a ser avaliado após o término do bloqueio ou após desbloqueio administrativo, caso essa operação seja aprovada.

### RF-A09 — Auditar tentativas de login

O sistema deve registrar as tentativas de login bem-sucedidas e malsucedidas.

Regra relacionada: `RN-AUTH-10`. Decisão relacionada: [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

#### Critérios de aceite

- [ ] Cada tentativa registra data e hora, origem, resultado e identificador do usuário quando disponível.
- [ ] Falhas são registradas mesmo quando a autenticação não é concluída.
- [ ] Senhas e tokens completos não são registrados.

### RF-A10 — Auditar bloqueios por tentativas inválidas

O sistema deve registrar bloqueios e desbloqueios decorrentes de tentativas inválidas e notificar o suporte quando o bloqueio for efetivado.

Regras relacionadas: `RN-AUTH-09` e `RN-AUTH-11`.

#### Critérios de aceite

- [ ] O bloqueio registra usuário, data e hora, origem, critério aplicado e duração.
- [ ] O suporte é notificado uma vez quando o bloqueio é efetivado, sem receber senhas ou tokens.
- [ ] O desbloqueio registra data e hora e, quando aplicável, origem e ator.

### RF-A11 — Auditar redefinição e alteração de senha

O sistema deve registrar solicitações, conclusões e falhas de redefinição ou alteração de senha.

Regra relacionada: `RN-AUTH-12`.

#### Critérios de aceite

- [ ] Solicitações e conclusões registram usuário quando identificável, data e hora, origem e resultado.
- [ ] O uso de comprovação inválida, expirada ou reutilizada produz evento de falha.
- [ ] Senhas e comprovações completas de redefinição não são registradas.

### RF-A12 — Auditar emissão e renovação de tokens

O sistema deve registrar a emissão e a renovação de tokens, incluindo falhas relevantes.

Regra relacionada: `RN-AUTH-13`.

#### Critérios de aceite

- [ ] A emissão registra usuário, data e hora, origem, tipo de emissão e resultado.
- [ ] A renovação registra usuário quando disponível, data e hora, resultado e motivo padronizado em caso de falha.
- [ ] Tokens completos não são registrados.

### RF-A13 — Auditar logout

O sistema deve registrar as solicitações de logout e o resultado do encerramento da sessão.

Regra relacionada: `RN-AUTH-14`.

#### Critérios de aceite

- [ ] O logout registra usuário, data e hora, origem, resultado e indicação de invalidação da sessão.
- [ ] Uma tentativa inválida de logout registra falha quando for possível processá-la com segurança.

### RF-A14 — Auditar acessos negados

O sistema deve registrar tentativas de acesso negado a recursos protegidos e notificar o suporte quando o limite vigente for excedido.

Regra relacionada: `RN-AUTH-15`. Decisões relacionadas: [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

#### Critérios de aceite

- [ ] Acesso negado por falta de permissão registra usuário quando autenticado, data e hora, recurso ou ação, origem e motivo.
- [ ] Acesso negado por ausência ou invalidade de autenticação registra origem e recurso ou ação solicitada.
- [ ] O suporte é notificado quando o limite aprovado de ocorrências por usuário ou origem for excedido na janela aprovada.
- [ ] Logs e notificações não contêm tokens completos.

## Pendências gerais

> **PENDENTE:** Produto deve aprovar o conjunto de requisitos e os critérios de aceite migrados do documento legado.

> **PENDENTE:** definir Feature Specs para agrupar os requisitos por funcionalidade e documentar atores, pré-condições, fluxos e exceções.

> **PENDENTE:** documentar os contratos OpenAPI e os códigos de erro somente após a aprovação dos comportamentos funcionais.
