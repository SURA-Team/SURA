# Documento de Regras de Negócio

## Regras de Negócio e Lógica — Módulo de Autenticação e Acesso

## 1\. Identificação do Documento

**Projeto:** SURA — Sistema Unificado Rede Andrade
**Módulo:** Autenticação e Acesso
**Documento:** Regras de Negócio — Módulo 1
**Base documental:** PRD - Documento de Requisitos do Produto e Contexto do Módulo de Autenticação e Acesso
**Status:** Aprovado

---

## 2\. Regras de Negócio do Módulo 1 — Autenticação e Acesso

### 2.1 Login e Acesso

**RB-AUT-001** — O acesso ao SURA deve ocorrer por autenticação com identificador único (e-mail) e senha.
**RB-AUT-002** — O identificador do usuário deve ser único no sistema, impedindo duplicidade de conta para autenticação.
**RB-AUT-003** — Apenas usuários com status **ATIVO** podem autenticar no módulo.
**RB-AUT-004** — Usuários com status **INATIVO** ou **BLOQUEADO** não podem concluir autenticação, mesmo que informem credenciais corretas.
**RB-AUT-005** — A senha do usuário deve existir no sistema somente em formato criptografado por hash seguro, sem armazenamento em texto puro.
**RB-AUT-006** — O sistema só pode emitir tokens quando a autenticação tiver sido concluída com sucesso.
**RB-AUT-007** — Quando o login é válido, o sistema deve retornar token de acesso e atualizar tokens válidos ao usuário autenticado.
**RB-AUT-008** — Quando uma senha for inválida, o sistema deverá retornar erro padronizado, sem conclusão autenticada.

### 2.2 Token de Acesso

**RB-AUT-009** — Após autenticação válida, o sistema deve gerar um token de acesso seguro para suportar a autorização das requisições autenticadas.
**RB-AUT-010** — O token de acesso deve conter apenas as informações mínimas permitidas para autorização: ID do usuário, perfil, dados de emissão e dados de expiração.
**RB-AUT-011** — O token de acesso deve possuir tempo de expiração de 15 minutos.
**RB-AUT-012** — O token de acesso deve ser assinado digitalmente e deve ser rejeitado quando estiver inválido ou expirado.

### 2.3 Token de atualização

**RB-AUT-013** — O sistema deve gerar refresh token para permitir a renovação do token de acesso sem exigir novo login.
**RB-AUT-014** — O token de atualização deve ter validade de 1 hora e pode ser atualizado de acordo com a política de verificação de identidade vigente.
**RB-AUT-015** — O token de atualização deve estar vinculado exclusivamente a um usuário e a uma sessão, impedindo o uso cruzado entre usuários e contextos de acesso.

### 2.4 Renovação de token

**RB-AUT-016** — A renovação do token de acesso só pode ocorrer por meio de atualização de token válido, não expirado e não revogado.
**RB-AUT-017** — A renovação só pode ocorrer quando o usuário vinculado ao refresh token continuar com status **ATIVO** .
**RB-AUT-018** — Usuários **INATIVOS** ou **BLOQUEADOS** não podem renovar tokens, mesmo que o refresh token ainda esteja dentro da validade.
**RB-AUT-019** — O sistema deve permitir a revogação do token de atualização em caso de suspeita ou comprometimento, impedindo qualquer renovação posterior.
**RB-AUT-020** — A renovação de token deve respeitar a política vigente de renovação, incluindo rotações de atualização de token quando essa política for adotada.

### 2.5 Sair e controlar a sessão

**RB-AUT-021** — O usuário deve poder encerrar sua sessão por meio de logout.
**RB-AUT-022** — O logout deve invalidar o token de atualização associado à sessão encerrada.
**RB-AUT-023** — Após o logout, qualquer tentativa de renovação de token vinculada à sessão encerrada deverá falhar.

### 2.6 Redefinição e gerenciamento de senha

**RB-AUT-024** — O sistema deve permitir que o usuário solicite redefinição de senha por canal de recuperação previsto no módulo.
**RB-AUT-025** — A redefinição de senha deve utilizar token ou link de validade limitada.
**RB-AUT-026** — O link ou token de redefinição deve ser de uso único.
**RB-AUT-027** — Após uma redefinição de senha, os tokens anteriores do usuário deverão ser invalidados.

### 2.7 Controle de acesso por perfil e permissão

**RB-AUT-028** — O acesso às funcionalidades do SURA deve ser controlado com base no perfil do usuário.
**RB-AUT-029** — Cada usuário deve possuir ao menos um perfil válido para acessar funcionalidades protegidas.
**RB-AUT-030** — As permissões do usuário devem ser avaliadas a cada requisição autenticada.
**RB-AUT-031** — Quando o usuário não possui permissão para o recurso solicitado, o sistema deve retornar acesso negado (403).

### 2.8 Bloqueio por tentativas inválidas

**RB-AUT-032** — O sistema deve bloquear temporariamente o usuário após 5 tentativas consecutivas de login incorreto.
**RB-AUT-033** — O bloqueio temporário deve ter duração de 5 minutos.
**RB-AUT-034** — Durante o período de bloqueio, o usuário não pode autenticar até o término do prazo definido.

### 2.9 Auditorias de autenticação e autorização

**RB-AUT-035** — Toda tentativa de login, com sucesso ou falha, deve gerar evento de auditoria.
**RB-AUT-036** — Eventos de autenticação não podem conter senha, nem qualquer segredo em texto claro.
**RB-AUT-037** — Quando o usuário não puder ser identificado, o evento de login deverá registrar o identificador informado de forma controlada e a origem da tentativa.
**RB-AUT-038** — O motivo de falha no login deve ser registrado por código padronizado, sem expor detalhes que facilitam a enumeração de usuários.
**RB-AUT-039** — Quando o bloqueio por tentativa inválida para efetivação, o sistema deve registrar o evento `usuario_bloqueado`e notificar o suporte apenas no momento da efetivação do bloqueio.
**RB-AUT-040** — O desbloqueio automático por expiração de prazo ou desbloqueio administrativo, quando houver, deverá gerar evento distinto de auditoria.
**RB-AUT-041** — Uma solicitação de redefinição de senha deve gerar evento `senha_reset_solicitada`, a conclusão deve gerar `senha_alterada`, e falhas por token inválido, expirado ou reutilizado devem gerar `senha_reset_falha`.
**RB-AUT-042** — A emissão de tokens sem login deve gerar evento `token_emitido`e a renovação por atualização deve gerar evento `token_renovado`, com sucesso ou falha.
**RB-AUT-043** — Toda ação de logout deve gerar evento `logout`, inclusive informando a invalidação do token de atualização quando aplicável.
**RB-AUT-044** — Toda tentativa de acesso negado a recurso protegido deve gerar evento `acesso_negado`, distinguindo falta de autorização e falta ou invalidade de autenticação.
**RB-AUT-045** — Quando houver excesso de acessos negados para o mesmo IP e/ou usuário, acima do limite configurado na janela definida, o sistema deverá notificar o suporte sem expor segredos.

### 2.10 Segurança, privacidade e rastreabilidade

**RB-AUT-046** — Toda comunicação entre cliente e servidor no módulo deve ocorrer exclusivamente via HTTPS com TLS 1.2 ou superior.
**RB-AUT-047** — Token de acesso e token de atualização devem ser assinados digitalmente para garantir integridade e proteção.
**RB-AUT-048** — Os logs do módulo não podem armazenar senhas, tokens completos ou dados sensíveis em formato legível.
**RB-AUT-049** — O tratamento de e-mail, identificadores e IP deve seguir as diretrizes de proteção de dados pessoais aplicáveis ​​ao módulo.
**RB-AUT-050** — Os tokens devem conter apenas os dados necessários para autorização.
**RB-AUT-051** — Os eventos de auditoria do módulo devem ser retidos em conformidade com a política de segurança, suportar rastreabilidade por usuário e origem, e permitir visualização entre requisições e serviços.
**RB-AUT-052** — Os logs devem possuir mecanismos de integridade e proteção contra alteração não autorizada, com acesso restrito por perfil e trilha auditável de consulta e exportação.
**RB-AUT-053** — Os serviços do módulo devem operar com sincronização de tempo e logs estruturados em formato padronizado com campos mínimos obrigatórios.

---

## 3\. Rastreabilidade com Requisitos Funcionais e Não Funcionais

| Regra de então          | Requisito de Origem |
| ----------------------- | ------------------- |
| RB-AUT-001 a RB-AUT-008 | RF-A01              |
| RB-AUT-009 e RB-AUT-012 | RF-A02              |
| RB-AUT-013 e RB-AUT-015 | RF-A03              |
| RB-AUT-016 a RB-AUT-020 | RF-A04              |
| RB-AUT-021 e RB-AUT-023 | RF-A05              |
| RB-AUT-024 e RB-AUT-027 | RF-A06              |
| RB-AUT-028 e RB-AUT-031 | RF-A07              |
| RB-AUT-032 e RB-AUT-034 | RF-A08              |
| RB-AUT-035 e RB-AUT-038 | RF-A09              |
| RB-AUT-039 e RB-AUT-040 | RF-A10              |
| RB-AUT-041              | RF-A11              |
| RB-AUT-042              | RF-A12              |
| RB-AUT-043              | RF-A13              |
| RB-AUT-044 e RB-AUT-045 | RF-A14              |
| RB-AUT-005              | RNF-SEG-01          |
| RB-AUT-046              | RNF-SEG-02          |
| RB-AUT-012 e RB-AUT-047 | RNF-SEG-03          |
| RB-AUT-006              | RNF-SEG-04          |
| RB-AUT-022              | RNF-SEG-05          |
| RB-AUT-028              | RNF-SEG-06          |
| RB-AUT-003 e RB-AUT-017 | RNF-SEG-07          |

---

## 3\. Observações Finais

1. Este documento consolida exclusivamente as regras de negócio do módulo, sem detalhamento de implementação técnica.
2. A função de alteração de senha autenticada pode ser detalhada em complemento posterior, caso exista requisito funcional específico adicional fora do fluxo de redefinição.
3. O conteúdo foi estruturado para servir como base de alinhamento entre Desenvolvimento, Infraestrutura, QA e Dados.
4. Private ([https://app.clickup.com/90132857406/docs/2ky5cghy-2653/2ky5cghy-2993](https://app.clickup.com/90132857406/docs/2ky5cghy-2653/2ky5cghy-2993))

##
