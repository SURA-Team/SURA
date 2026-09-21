# Regras de negócio — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |

As regras abaixo foram separadas dos requisitos funcionais para permitir reutilização e rastreabilidade. Valores e comportamentos ainda não confirmados estão marcados como `PENDENTE`.

### RN-AUTH-01 — Situação compatível com autenticação

Somente usuários com situação que permita autenticação podem iniciar ou renovar uma sessão. A fonte legada identifica `ATIVO` como situação permitida e `INATIVO` ou `BLOQUEADO` como situações impeditivas.

> **PENDENTE:** o módulo de Usuários deve confirmar os nomes, significados e transições das situações de usuário.

### RN-AUTH-02 — E-mail único para autenticação

O e-mail utilizado como identificador de login deve ser único no sistema.

> **PENDENTE:** confirmar normalização, sensibilidade a maiúsculas e minúsculas e responsabilidade pela garantia de unicidade.

### RN-AUTH-03 — Proteção da senha

A senha deve ser armazenada somente como derivação criptográfica adequada para senhas, nunca em texto puro ou de forma reversível.

A escolha do algoritmo e dos parâmetros é tratada no [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md).

### RN-AUTH-04 — Vínculo e validade do refresh token

O refresh token deve ser vinculado ao usuário e à sessão, possuir validade limitada e deixar de ser aceito quando expirar, for revogado ou for identificado como comprometido.

> **PENDENTE:** aprovar no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) a duração, a rotação, o vínculo com dispositivo e a detecção de reutilização. A fonte legada propõe validade de 1 hora.

### RN-AUTH-05 — Invalidação da sessão no logout

O logout deve invalidar o refresh token ou o registro de sessão correspondente, impedindo renovações posteriores dessa sessão.

### RN-AUTH-06 — Comprovação temporária e de uso único para redefinição

A redefinição de senha deve exigir uma comprovação com validade limitada e uso único.

> **PENDENTE:** Produto e Segurança devem aprovar a duração. A fonte legada apresenta 30 minutos apenas como exemplo.

### RN-AUTH-07 — Invalidação após redefinição de senha

A conclusão da redefinição de senha deve invalidar as sessões anteriores do usuário.

> **PENDENTE:** confirmar se a sessão utilizada para concluir a alteração também deve ser encerrada e se a mesma regra se aplica à alteração autenticada de senha.

### RN-AUTH-08 — Autorização por perfil e permissão

Cada usuário deve possuir ao menos um perfil válido, e as permissões aplicáveis devem ser avaliadas em cada operação protegida.

> **PENDENTE:** validar no [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) se perfil é obrigatório, como cargos e hierarquia participam da autorização e qual módulo mantém a fonte de verdade.

### RN-AUTH-09 — Bloqueio por tentativas inválidas

Tentativas consecutivas de autenticação inválida devem causar bloqueio temporário conforme limite e duração aprovados.

> **PENDENTE:** Produto e Segurança devem validar a proposta legada de bloqueio após 5 tentativas consecutivas por 5 minutos, além do critério de contagem e da forma de recuperação.

### RN-AUTH-10 — Auditoria de login

Cada tentativa de login deve gerar evento de auditoria, independentemente do resultado. O evento deve usar motivos de falha padronizados sem facilitar a enumeração de usuários e não deve conter senha ou token completo.

Quando o usuário não puder ser identificado, o identificador informado deve ser tratado de forma controlada.

### RN-AUTH-11 — Auditoria e notificação de bloqueio

O bloqueio deve gerar evento `usuario_bloqueado`, e o desbloqueio deve gerar evento distinto. O suporte deve ser notificado somente quando o bloqueio for efetivado, com dados suficientes para investigação e sem segredos.

> **PENDENTE:** confirmar o canal, os destinatários, o conteúdo mínimo e o responsável pela notificação ao suporte.

### RN-AUTH-12 — Auditoria de senha

A solicitação, a conclusão e as falhas de redefinição ou alteração de senha devem gerar eventos distintos, sem armazenar senha ou comprovação completa de redefinição.

Nomes originados no legado: `senha_reset_solicitada`, `senha_alterada` e `senha_reset_falha`.

> **PENDENTE:** validar a nomenclatura no padrão corporativo de eventos antes de publicar contrato.

### RN-AUTH-13 — Auditoria de tokens

A emissão e a renovação de tokens devem gerar eventos correlacionáveis, inclusive quando a renovação falhar. Tokens completos não devem ser registrados; somente identificadores técnicos seguros e metadados aprovados podem ser usados.

Nomes originados no legado: `token_emitido` e `token_renovado`.

### RN-AUTH-14 — Auditoria de logout

Toda solicitação de logout processada deve gerar evento `logout` com o resultado e a indicação de invalidação da sessão, sem expor o token.

### RN-AUTH-15 — Auditoria e notificação de acesso negado

Tentativas de acesso negado devem ser classificadas entre falha de autenticação e falta de autorização. Quando o limite aprovado por usuário ou origem for excedido dentro da janela aprovada, o suporte deve ser notificado sem exposição de tokens.

> **PENDENTE:** Produto e Segurança devem validar a proposta legada de mais de 5 ocorrências em 5 minutos, o agrupamento por usuário ou IP e o comportamento para origens compartilhadas.
