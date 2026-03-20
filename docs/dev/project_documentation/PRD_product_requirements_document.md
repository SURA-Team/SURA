# PRD - Product Requirements Document

## 1\. Identificação do Documento

**Projeto:** S.U.R.A. — Sistema Unificado Rede Andrade
**Documento:** PRD - Product Requirements Document
**Versão:** 1.0
**Data:** 25/02/2026
**Status:** Aprovado

## 2\. Requisitos Funcionais

### Autenticação e Acesso

#### **RF-A01 – Autenticação por Login e Senha**
**Descrição:**
O sistema deve permitir que o usuário autenticado realize login utilizando identificador único (e-mail) e senha.
**Dependências:**
*   Base de usuários cadastrados (Módulo de Usuários)
*   Banco de dados
*   Serviço de criptografia de senha
**Regras de Negócio:**
*   Apenas usuários com status **ATIVO** podem autenticar.
*   O identificador deve ser único no sistema.
*   A senha deve estar armazenada de forma criptografada (hash seguro).
**Critérios de Aceitação:**
*   Ao informar credenciais válidas, o sistema retorna access token e refresh token válidos.
*   Ao informar senha inválida, o sistema retorna erro padronizado.
*   Usuário com status INATIVO ou BLOQUEADO não pode autenticar.

#### **RF-A02 – Geração de Access Token**
**Descrição:**
*   Após autenticação válida, o sistema deve gerar um access token seguro contendo informações mínimas necessárias para autorização.
**Dependências:**
*   RF-A01 – Autenticação por Login e Senha
*   Serviço de geração de token (JWT)
**Regras de Negócio:**
*   O token deve conter: ID do usuário, perfil, data de emissão e expiração.
*   Tempo de expiração de 15 minutos.
**Critérios de Aceitação:**
*   Token deve ser assinado digitalmente.
*   Token inválido ou expirado deve ser rejeitado pelo sistema.

#### **RF-A03 - Geração de Refresh Token**
**Descrição:**
O sistema deve gerar refresh token para renovação do access token sem necessidade de novo login.
**Dependências:**
*   RF-A02 – Geração de Access Token
**Regras de Negócio:**
*   Refresh token deve possuir validade de 1 hora, atualizado em caso de verificação de identidade.
*   Deve estar vinculado exclusivamente a um usuário e sessão.
**Critérios de Aceitação:**
*   Refresh token válido gera novo access token.
*   Refresh token expirado ou revogado deve ser rejeitado.

#### **RF-A04 – Renovação de Token**
**Descrição:**
O sistema deve permitir a renovação do access token por meio de refresh token válido.
**Dependências:**
*   RF-A03 – Geração de Refresh Token
**Regras de Negócio:**
*   A renovação do access token só pode ocorrer mediante refresh token válido, não expirado e não revogado.
*   O refresh token deve estar vinculado ao usuário e à sessão/dispositivo (quando aplicável), impedindo uso cruzado.
*   Caso o usuário esteja com status INATIVO/BLOQUEADO, a renovação deve ser negada mesmo que o refresh token ainda esteja dentro da validade.
*   Em caso de suspeita/comprometimento, o sistema deve permitir revogar refresh token e impedir renovações subsequentes.
*   A renovação deve respeitar a janela de validade e política definida (ex.: rotação de refresh token, se adotada).
**Critérios de Aceitação:**
*   Dado um refresh token válido e usuário ATIVO, ao solicitar renovação, o sistema retorna novo access token válido (e refresh token conforme política: mantém ou rotaciona).
*   Dado um refresh token expirado/revogado/inválido, o sistema retorna erro padronizado e não emite novo token.
*   Dado um refresh token válido, mas usuário INATIVO/BLOQUEADO, o sistema retorna erro de autorização/autenticação e não emite tokens.
*   Quando um refresh token é marcado como comprometido/revogado, qualquer tentativa de uso posterior deve falhar.

#### **RF-A05 – Logout e Invalidação de Sessão**
**Descrição:**
O sistema deve permitir que o usuário encerre sua sessão.
**Dependências:**
*   RF-A02 – Geração de Access Token
*   RF-A03 – Geração de Refresh Token

**Regras de Negócio:**
*   Logout deve invalidar refresh token.
**Critérios de Aceitação:**
*   Após logout, tentativa de renovação de token deve falhar.

#### **RF-A06 – Redefinição de Senha**
**Descrição:**
O sistema deve permitir que o usuário solicite redefinição de senha.
**Dependências:**
*   Módulo de Usuários
*   Serviço de envio de e-mail
*   Serviço de envio de sms
**Regras de Negócio:**
*   Token de redefinição deve ter validade limitada (ex.: 30 minutos).
*   Link deve ser de uso único.
**Critérios de Aceitação:**
*   Usuário recebe e-mail ou sms com link válido.
*   Após redefinição, tokens anteriores são invalidados.

#### **RF-A07 – Controle de Acesso por Perfil**
**Descrição:**
O sistema deve controlar acesso às funcionalidades com base no perfil do usuário.
**Dependências:**
*   Módulo de Perfis e Permissões
*   RF-A02 – Geração de Access Token
**Regras de Negócio:**
*   Cada usuário deve possuir ao menos um perfil válido.
*   Permissões devem ser avaliadas a cada requisição autenticada.
**Critérios de Aceitação:**
*   Usuário sem permissão recebe erro de acesso negado (403).

#### **RF-A08 – Bloqueio por Tentativas Inválidas**
**Descrição:**
O sistema deve bloquear temporariamente o usuário após número configurável de
tentativas inválidas de login.
**Dependências:**
*   RF-A01 – Autenticação por Login e Senha
**Regras de Negócio:**
*   Bloquear após 5 tentativas consecutivas incorretas.
*   Bloqueio temporário de 5 minutos.
**Critérios de Aceitação:**
*   Usuário bloqueado não pode autenticar até o término do prazo.

#### **RF-A09 — Registro de Tentativas de Login (Sucesso e Falha)**
**Descrição:**
O sistema deve registrar todas as tentativas de autenticação (login), incluindo
tentativas bem-sucedidas e mal-sucedidas.
**Dependências:**
*   RF-A01 – Autenticação por Login e Senha
*   Serviço de logs/auditoria (infra/observabilidade)
**Regras de Negócio:**
*   Toda tentativa de login deve gerar um evento de auditoria, independente do
resultado.
*   O evento não deve conter senha, nem qualquer segredo em texto claro.
*   Quando o usuário não for identificável (login inexistente), o evento deve registrar o identificador informado de forma controlada (ex.: mascarado ou normalizado) e o IP/origem.
*   O motivo da falha deve ser registrado de forma padronizada (ex.: credencial\_invalida, usuario\_invalido, usuario\_bloqueado) sem expor detalhes que facilitem enumeração de usuários.
**Critérios de Aceitação:**
*   Para cada tentativa de login, o sistema registra eventos contendo, no mínimo: data/hora, IP, user-agent (se disponível), identificador do usuário (quando possível), resultado (sucesso/falha) e código de motivo (quando falha).
*   Em falha de login, o evento é gerado mesmo sem autenticação concluída.
*   O log não contém senha e não armazena tokens completos.

#### **RF-A10 — Registro de Bloqueio de Usuário por Tentativas Inválidas**
**Descrição:**
O sistema deve registrar eventos de bloqueio de usuário decorrentes de excesso de
tentativas inválidas de login e notificar o suporte em caso de bloqueio.
**Dependências:**
*   RF-A08 – Bloqueio por Tentativas Inválidas
*   Serviço de logs/auditoria
**Regras de Negócio:**
*   Ao ocorrer bloqueio por tentativas inválidas (RF-A08), deve ser gerado evento de auditoria “usuario\_bloqueado”.
*   A notificação ao suporte deve ocorrer somente quando o bloqueio for efetivado (não a cada tentativa inválida).
*   A notificação deve conter dados suficientes para averiguação sem expor segredos (ex.: usuário, horário, IP/origem, contagem, duração, motivo).
*   Desbloqueio automático (timeout) ou administrativo (se existir) deve registrar eventos distintos.
**Critérios de Aceitação:**
*   Ao aplicar bloqueio, o sistema registra eventos contendo: usuário, data/hora, IP/origem, critério (quantidade de tentativas) e duração.
*   Ao efetuar bloqueio, o sistema envia notificação ao suporte (e-mail) contendo os mesmos campos do evento, sem senha/tokens.
*   Ao desbloquear (expiração ou ação administrativa), o sistema registra evento “usuario\_desbloqueado” com data/hora e origem/ator (se aplicável).

#### **RF-A11 — Registro de Redefinição/Alteração de Senha**
**Descrição:**
O sistema deve registrar eventos relacionados à redefinição e alteração de senha do
usuário.
**Dependências:**
*   RF-A06 – Redefinição de Senha
*   Serviço de logs/auditoria
**Regras de Negócio:**
*   Solicitação de redefinição deve gerar evento “senha\_reset\_solcitada”.
*   Conclusão de redefinição/alteração deve gerar evento “senha\_alterada”.
*   Eventos não devem conter senha, token de redefinição completo, nem qualquer segredo.
*   Em caso de tentativa inválida (token expirado/uso único), registrar evento de falha “senha\_reset\_falha”.
**Critérios de Aceitação:**
*   Ao solicitar redefinição, registra evento com usuário (quando identificável), data/hora, IP/origem e resultado.
*   Ao concluir redefinição/alteração, registra evento com usuário, data/hora, IP/origem e resultado (sucesso).
*   Ao tentar usar token inválido/expirado/reutilizado, registra evento de falha.
*   Nenhum evento contém senha ou token completo.

#### **RF-A12 — Registro de Geração e Renovação de Tokens**
**Descrição:**
O sistema deve registrar eventos de geração de access token/refresh token e eventos
de renovação de token (refresh).
**Dependências:**
*   RF-A02 – Geração de Access Token
*   RF-A03 – Geração de Refresh Token
*   RF-A04 – Renovação de Token
*   Serviço de logs/auditoria
**Regras de Negócio:**
*   A emissão de tokens no login deve gerar evento “token\_emitido”.
*   A renovação via refresh deve gerar evento “token\_renovado” (sucesso ou falha).
*   Tokens completos não podem ser registrados; quando necessário, registrar apenas identificador técnico seguro (ex.: hash/ID interno) e metadados não sensíveis.
*   Eventos devem ser correlacionáveis por trace-id/correlation-id quando aplicável.
**Critérios de Aceitação:**
*   Ao emitir tokens no login, registrar “token\_emitido” com: usuário, data/hora, IP/origem, tipo de emissão (login) e resultado.
*   Ao renovar tokens, registrar “token\_renovado” com: usuário, data/hora, resultado (sucesso/falha) e motivo em falhas (ex.: refresh expirado).
*   Logs não contêm access token/refresh token completos.

#### **RF-A13 — Registro de Logout**
**Descrição:**
O sistema deve registrar eventos de encerramento de sessão/logout.
**Dependências:**
*   RF-A05 – Logout e Invalidação de Sessão
*   Serviço de logs/auditoria
**Regras de Negócio:**
*   Toda ação de logout deve gerar evento “logout”.
*   Caso o logout resulte em invalidação de refresh token, isso deve constar no evento (sem expor token).
*   Logout inválido (ex.: token já inválido) deve gerar evento com resultado “falha” (se aplicável).
**Critérios de Aceitação:**
*   Ao executar logout com sessão válida, registrar evento com usuário, data/hora, IP/origem, resultado e indicador de invalidação de refresh token.
*   Ao tentar logout com token inválido/expirado (se o endpoint existir), registrar evento com resultado falha e motivo padronizado.

#### **RF-A14 — Registro de Tentativas de Acesso Negado**

**Descrição:**
O sistema deve registrar tentativas de acesso negado a recursos protegidos quando o
usuário não possuir permissão/perfil adequado. O sistema também deve notificar o
suporte caso tenha tentativas em excesso.
**Dependências:**
*   RF-A07 – Controle de Acesso por Perfil
*   Serviço de logs/auditoria
**Regras de Negócio:**
*   Toda tentativa de acesso negado deve gerar evento “acesso\_negado”.
*   Para acesso negado por falta de permissão, registrar como “acesso\_negado\_autorizacao”.
*   Para acesso negado por ausência/invalidade de autenticação, registrar como “acesso\_negado\_autenticacao”.
*   Limite de notificação: quando houver mais de 5 ocorrências (configurável) em janela de tempo definida (ex.: 5 minutos) para o mesmo IP e/ou usuário, notificar suporte.
*   A notificação não deve expor tokens, somente metadados (IP, usuário se existir, recurso, volume, intervalo).
**Critérios de Aceitação:**
*   Toda resposta 403 gera log com: usuário (se autenticado), data/hora, recurso/rota/ação, IP/origem e motivo (sem permissão/perfil).
*   Toda resposta por falta de autenticação gera log “acesso\_negado\_autenticacao” com IP/origem e rota.
*   Ao exceder 5 tentativas por IP e/ou usuário dentro da janela definida, o sistema envia notificação ao suporte contendo IP/usuário (se houver), rota(s), contagem e intervalo.
*   Logs não contêm tokens completos.

##   

## 3\. Requisitos Não Funcionais

### Segurança

#### **RNF-SEG-01 – Armazenamento Seguro de Senhas**
As senhas dos usuários devem ser armazenadas exclusivamente em formato criptografado, utilizando algoritmo de hash seguro (bcrypt), sendo vedado armazenamento em texto puro.

#### **RNF-SEG-02 – Criptografia de Credenciais em Trânsito**
Toda comunicação entre cliente e servidor deve ocorrer exclusivamente via HTTPS utilizando TLS 1.2 ou superior.

#### **RNF-SEG-03 – Assinatura Digital de Tokens**
Access Tokens (JWT) e Refresh Tokens devem ser assinados digitalmente para garantir integridade e autenticidade.

#### **RNF-SEG-04 – Emissão Condicionada de Tokens**
Tokens somente poderão ser emitidos após autenticação bem-sucedida.

#### **RNF-SEG-05 – Invalidação de Sessão**
O sistema deve invalidar o Refresh Token após logout, impedindo a reutilização.

#### **RNF-SEG-06 – Controle de Acesso por Perfil**
O acesso às funcionalidades deve ser controlado por perfil, cargo ou hierarquia organizacional.

#### **RNF-SEG-07 – Usuários Inativos Não Autenticam**
Usuários com status inativo não devem conseguir autenticar ou acessar funcionalidades.

### Disponibilidade

#### **RNF-DISP-01 – Disponibilidade do Serviço**
O serviço de autenticação deve possuir disponibilidade mínima mensal de 99,5%.

#### **RNF-DISP-02 – Redundância do Serviço**
O módulo deve possuir mecanismo de redundância ou failover para evitar indisponibilidade do processo de login.

#### **RNF-DISP-03 – Alta Disponibilidade para Emissão de Token**
A geração e validação de tokens devem permanecer operacionais mesmo em cenários de alta concorrência.

### Desempenho

#### **RNF-DESP-01 – Tempo Máximo de Resposta de Login**
O tempo máximo de resposta para requisição de login deve ser ≤ 2 segundos em condições normais de operação.

#### **RNF-DESP-02 – Tempo Máximo de Validação de Token**
A validação de token deve ocorrer em até 500 milissegundos.

#### **RNF-DESP-03 – Escalabilidade**
O módulo deve suportar crescimento horizontal para atender aumento de usuários simultâneos sem degradação crítica de desempenho.

### Conformidade com LGPD

#### **RNF-LGPD-01 – Proteção de Dados Sensíveis em Logs**
Logs não devem armazenar senhas, tokens completos ou dados sensíveis em formato legível.

#### **RNF-LGPD-02 – Tratamento Adequado de Dados Pessoais**
O tratamento de dados pessoais (e-mail, identificadores, IP) deve seguir as diretrizes da LGPD.

#### **RNF-LGPD-03 – Minimização de Dados**
Os tokens devem conter apenas as informações estritamente necessárias para autorização.

### Auditoria e Rastreabilidade

#### **RNF-AUD-01 — Retenção e Armazenamento de Logs**
Os logs de autenticação e auditoria do módulo devem ser armazenados e retidos por período mínimo definido pela política de segurança da organização, garantindo disponibilidade para auditorias e investigações.

#### **RNF-AUD-02 — Rastreabilidade e Correlação de Eventos**
Os eventos de auditoria do módulo devem permitir rastrear ações por usuário e origem, e suportar correlação entre serviços/requisições (ex.: uso de correlation-id/trace-id), possibilitando reconstrução de sequência de eventos.

#### **RNF-AUD-03 — Integridade e Imutabilidade dos Logs**
Logs devem possuir mecanismos que impeçam alteração não autorizada (WORM, trilha imutável, assinatura/encadeamento/hashing, controle de acesso rigoroso na plataforma de logs).

#### **RNF-AUD-04 — Controle de Acesso aos Logs**
Acesso aos logs deve ser restrito por perfil (mínimo privilégio) e todas as consultas/exportações relevantes devem ser auditáveis.

#### **RNF-AUD-05 — Sincronização de Tempo**
Serviços devem operar com sincronização de tempo (NTP) para garantir consistência temporal nos registros.

#### **RNF-AUD-06 — Padronização de Formato e Campos Obrigatórios**
Logs devem seguir padrão estruturado (JSON) e conter campos mínimos padronizados (timestamp, event\_type, user\_id quando aplicável, result, origin, trace\_id).