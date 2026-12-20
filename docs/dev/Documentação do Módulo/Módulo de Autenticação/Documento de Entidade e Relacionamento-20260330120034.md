# Documento de Entidade e Relacionamento

[https://drive.google.com/file/d/1sS6veQdgrwm_VfzDnsOoD8cGqagq74pw/view?usp=sharing](https://drive.google.com/file/d/1sS6veQdgrwm_VfzDnsOoD8cGqagq74pw/view?usp=sharing)

## 1\. Identificação do Documento

**Projeto:** S.U.R.A. — Sistema Unificado Rede Andrade
**Módulo:** Autenticação e Acesso
**Documento:** Documento de Entidade e Relacionamento
**Versão:** 1.0
**Data:** 25/02/2026
**Status:** Aprovado

## **2\. Objetivo do Documento**

Este documento tem como objetivo complementar o Diagrama de Entidade e Relacionamento (DER) do Módulo de Autenticação e Acesso do sistema SURA, detalhando:

- Descrição das entidades
- Especificação dos atributos
- Chaves primárias e estrangeiras
- Cardinalidades
- Tabelas associativas
- Regras de integridade
- Versionamento do modelo
  O diagrama visual permanece como artefato principal de modelagem estrutural, enquanto este documento fornece especificação técnica e rastreabilidade das regras de negócio.

## 3\. **Visão Geral da Arquitetura de Dados**

O módulo de Autenticação e Acesso é responsável por:

- Autenticação de usuários (login/logout)
- Controle de sessão
- Emissão e renovação de tokens
- Redefinição de senha
- Bloqueio por tentativas inválidas
- Auditoria de eventos de segurança
- Controle de acesso baseado em papéis (RBAC)
  O modelo foi estruturado para garantir:
- Integridade referencial
- Rastreabilidade de eventos
- Conformidade com boas práticas de segurança
  Escalabilidade e manutenção simplificada

## **4\. Entidades e Descrições**

### **4.1 User**

Representa o usuário autenticável do sistema.
É a entidade central do módulo e origina sessões, tokens, tentativas de login, eventos de auditoria e solicitações de redefinição de senha.

### **4.2 Session**

Representa uma sessão ativa ou histórica de autenticação.
Permite:

- Controle de múltiplos dispositivos
- Encerramento individual de sessão
- Rastreabilidade por contexto (IP, user-agent)
- Controle da validade de 1 hora da sessão
- Separação entre validade da sessão e validade do refresh token
- Marcação de sessões expiradas, revogadas, encerradas por logout ou comprometidas por reuse de refresh token

Campos conceituais esperados:

- `id`
- `userId`
- `status`
- `startedAt`
- `expiresAt`
- `lastActivityAt`
- `activityConfirmationRequiredAt`
- `confirmedAt`
- `endedAt`
- `endReason`
- `createdAt`
- `updatedAt`

Status sugeridos:

- `ACTIVE`
- `EXPIRED`
- `REVOKED`
- `COMPROMISED`
- `LOGGED_OUT`

### **4.3 RefreshToken**

Representa o token persistido utilizado para renovação do access token.
Características:

- Vinculado a User e Session
- Pode ser revogado
- Possui validade de 1 dia
- É rotacionado a cada refresh bem-sucedido
- O valor bruto nunca deve ser armazenado
- Apenas `tokenHash` e metadados não sensíveis devem ser persistidos
- Cada rotação deve registrar vínculo com o token substituído por `replacedByTokenId`, quando o modelo suportar
- Reuse de token antigo já rotacionado deve ser detectado e pode marcar a sessão como comprometida

Campos conceituais esperados:

- `id`
- `userId`
- `sessionId`
- `tokenHash`
- `status`
- `issuedAt`
- `expiresAt`
- `revokedAt`
- `replacedByTokenId`
- `reuseDetectedAt`
- `createdAt`
- `updatedAt`

Status sugeridos:

- `ACTIVE`
- `ROTATED`
- `REVOKED`
- `EXPIRED`
- `REUSED`

Índices conceituais esperados:

- `tokenHash`
- `sessionId`
- `userId`
- `status`
- `expiresAt`

###

### **4.4 LoginAttempt**

Registra todas as tentativas de login (sucesso ou falha).
Permite:

- Identificação de padrões suspeitos
- Aplicação de bloqueios automáticos
- Auditoria de acesso
  Observação: pode existir mesmo quando o usuário não é identificado.

### **4.5 UserLock**

Representa bloqueio temporário aplicado ao usuário após tentativas inválidas consecutivas.
Regra de negócio:

- Bloqueio após 5 tentativas incorretas
- Duração: 5 minutos (configurável)

### **4.6 PasswordResetRequest**

Representa solicitação de redefinição de senha.
Regras:

- Usuário deve existir
- Token de uso único
- Expiração controlada (ex: 30 minutos)

### 4**.7 AuditLog**

Registra eventos relevantes de segurança.
Exemplos:

- Login
- Logout
- Token emitido
- Token renovado
- Reset de senha
- Acesso negado
  Observação: pode existir sem vínculo obrigatório com usuário.

### **4.8 Role**

Representa um papel/perfil de acesso.
Exemplos:

- ADMIN
- OPERADOR
- SUPORTE

### **4.9 Permission**

Representa uma permissão específica do sistema.
Exemplo:

- VISUALIZAR_RELATORIO
- EDITAR_USUARIO

### **4.10 UserRole (Tabela Associativa)**

Representa a associação entre User e Role.
Permite modelar relacionamento N:N:

- Um usuário pode ter vários papéis.
- Um papel pode ser atribuído a vários usuários.

### **4.11 RolePermission (Tabela Associativa)**

Representa a associação entre Role e Permission.
Permite modelar relacionamento N:N:

- Um papel pode conceder várias permissões.
  Uma permissão pode pertencer a vários papéis.

## **5\. Relacionamentos e Cardinalidades**

| Relacionamento                           | Cardinalidade | Descrição                                        |
| ---------------------------------------- | ------------- | ------------------------------------------------ |
| User — Has — Session                     | 1:N           | Um usuário pode ter múltiplas sessões            |
| Session — Has — RefreshToken             | 1:N           | Uma sessão pode possuir múltiplos refresh tokens |
| User — Owns — RefreshToken               | 1:N           | Um usuário pode possuir múltiplos refresh tokens |
| User — Creates — LoginAttempt            | 0..1:N        | Tentativa pode ocorrer sem usuário identificado  |
| User — Triggers — UserLock               | 1:N           | Usuário pode sofrer múltiplos bloqueios          |
| User — Requests — PasswordResetRequest   | 1:N           | Usuário pode solicitar múltiplos resets          |
| User — Generates — AuditLog              | 0..1:N        | Logs podem existir sem usuário identificado      |
| User — Assigned_To — UserRole            | 1:N           | Associação usuário-perfil                        |
| Role — Assigned_To — UserRole            | 1:N           | Associação perfil-usuário                        |
| Role — Grants — RolePermission           | 1:N           | Perfil concede permissões                        |
| Permission — Granted_By — RolePermission | 1:N           | Permissão vinculada a perfis                     |

## **6\. Chaves Primárias e Estrangeiras**

### **Principais PKs**

- userId
- sessionId
- refreshTokenId
- attemptId
- lockId
- resetId
- logId
- roleId
- permissionId

### **FKs principais**

- session.userId → user.userId
- refreshToken.userId → user.userId
- refreshToken.sessionId → session.sessionId
- loginAttempt.userId → user.userId (nullable)
- passwordResetRequest.userId → user.userId
- auditLog.userId → user.userId (nullable)
- userRole.userId → user.userId
- userRole.roleId → role.roleId
- rolePermission.roleId → role.roleId
- rolePermission.permissionId → permission.permissionId

## **7\. Regras de Integridade e Restrições**

1. Email de usuário deve ser único.
2. Senha nunca pode ser armazenada em texto puro.
3. Refresh token deve estar vinculado a usuário e sessão.
4. Refresh token deve durar 1 dia e ser rotacionado a cada refresh bem-sucedido.
5. Sessão deve durar 1 hora e bloquear refresh quando expirada, mesmo que o refresh token ainda esteja válido.
6. Logout deve invalidar a sessão e os refresh tokens ativos da sessão.
7. Reset de senha deve invalidar sessões ativas.
8. Logs não devem armazenar senha ou token completo.
9. Usuário deve possuir ao menos um Role ativo.
10. Bloqueio automático após 5 tentativas inválidas.
11. Reset de senha possui uso único e expiração.
12. Reuse de refresh token antigo deve ser detectado e tratado como suspeita de comprometimento.
13. Confirmação explícita de atividade deve estender a sessão por mais 1 hora a partir da confirmação.
