# Fluxos Complementares de Autenticação

## Documento Complementar — Fluxos e Exceções

## Módulo de Autenticação e Acesso — SURA

Este documento complementa as Regras de Negócio do módulo de Autenticação e Acesso, detalhando fluxos principais, fluxos de exceção, validações operacionais e tratamento de falhas conforme definido no PRD e no documento de contexto do sistema.

---

## 1\. Fluxo Principal de Autenticação (Login)

1. Usuário informa **e-mail** e **senha** .
2. Sistema valida o **formato do e-mail** .
3. Sistema de busca do usuário na base de dados.
4. Sistema de validação do **status do usuário** .
5. Sistema valida a **senha criptografada** utilizando hash seguro.
6. Sistema de registro de evento de auditoria de tentativa de login.
7. Caso as credenciais sejam válidas:
   - sistema gera **token de acesso**
   - sistema gera **token de atualização**
8. Sistema retorna resposta contendo:
   - token de acesso
   - token de atualização
   - perfil do usuário
   - ✓ do usuário

---

## 2\. Fluxo de Senha Incorreta

Este fluxo ocorre quando o usuário informa senha inválida durante o processo de autenticação.

1. Usuário informa **e-mail válido** .
2. Sistema de localização de usuário na base.
3. Sistema compara senha informada com o **hash armazenado** .
4. Sistema identifica **senha incorreta** .
5. Sistema de registro de evento de auditoria com motivo:
   credencial_inválida
6. Sistema incremental contador de tentativas de login inválidas.
7. Caso o número de tentativas consecutivas seja menor que 5:
   - sistema retorna erro padronizado de autenticação.
8. Caso o número de seleção seletiva alcance 5:
   - sistema aplicado bloqueio temporário do usuário.
   - sistema registra evento de auditoria **usuario_bloqueado** .

---

## 3\. Fluxo de usuário bloqueado

1. O usuário tenta realizar login.
2. Status de identificação do sistema **BLOQUEADO** .
3. Sistema interrompeu o fluxo de autenticação.
4. Sistema de registro de eventos de auditoria **usuario_bloqueado** .
5. O sistema retorna erro padronizado informando impossibilidade de autenticação.
   O bloqueio possui duração de **5 minutos** , conforme definido no requisito RF-A08.

---

## 4\. Fluxo de Usuário Inativo

1. Usuário tenta autenticar.
2. Status de identificação do sistema **INATIVO** .
3. O sistema interrompeu a autenticação.
4. Sistema de registro de evento de auditoria **usuario_inativo** .
5. O sistema retorna erro padronizado de acesso negado.

---

## 5\. Fluxo de Token Expirado

1. Usuário realiza requisição autenticada.
2. Sistema de assinatura válida do **Access Token** .
3. Sistema verifica o tempo de expiração.
4. Caso o token esteja expirado:
   - sistema reservar requisição.
   - sistema retorna erro padronizado.
5. O cliente deve utilizar **Refresh Token** para solicitar novo token de acesso.

---

## 6\. Fluxo de Renovação de Token

1. O cliente envia um token de atualização.
2. Sistema válido:
   - assinatura do token
   - validade do token
   - queda do token
   - status do usuário.
3. Caso todas as validações sejam aprovadas:
   - sistema gera novo token de acesso.
4. Sistema de registro de evento de auditoria **token_renovado** .

---

## 7\. Fluxo de Refresh Token Inválido

1. Cliente solicita atualização de token.
2. Sistema identifica token de atualização inválido ou revogado.
3. Sistema rejeita a solicitação.
4. Sistema de registro de eventos de auditoria **token_renovacao_falha** .
5. O sistema retorna erro padronizado.

---

## 8\. Fluxo de Logout

1. Solicitação do usuário para sair da sessão.
2. Sistema de identificação associado ao token de atualização.
3. Token de atualização do sistema invalidado.
4. Sistema de registro de evento de auditoria **logout** .
5. Sessão é encerrada.

---

## 9\. Fluxo de Redefinição de Senha

1. Usuário solicita redefinição de senha.
2. Sistema gera token de redefinição.
3. Token possui validade de **30 minutos** .
4. O usuário recebe link por e-mail ou SMS.
5. Usuário define nova senha.
6. Sistema invalida tokens anteriores.
7. Sistema de registro de evento **senha_alterada** .

---

## 10\. Validações do Módulo

Durante a autenticação o sistema deve validar:

- formato do e-mail
- existência do usuário
- status do usuário
- validade da senha criptografada
- validade do token de acesso
- validade do token de atualização
- ✓ do usuário
- expiração de sessão

---

## 11\. Mensagens de Erro Padronizadas

| Código   | Descrição                 |
| -------- | ------------------------- |
| AUTH-001 | Credenciais inválidas     |
| AUTH-002 | Usuário inativo           |
| AUTH-003 | Usuário bloqueado         |
| AUTH-004 | Token expirado            |
| AUTH-005 | Token de atualização vago |
| AUTH-006 | Acesso negado             |
| AUTH-007 | Senha                     |

---

## 12\. Diagrama Lógico Simplificado

```less
flowchart TD
A[Usuário envia email e senha]
B[Validar formato do email]
C[Buscar usuário]
D[Validar status]
E[Validar senha]
F[Senha incorreta?]
G[Registrar tentativa inválida]
H[Gerar Access Token]
I[Gerar Refresh Token]
J[Resposta de autenticação]
A --> B --> C --> D --> E
E --> F
F -->|Sim| G
F -->|Não| H
H --> I --> J
```
