# Monitoramento, Observabilidade e Auditoria

## 1\. Identificação do Documento

**Projeto:** S.U.R.A. — Sistema Unificado Rede Andrade
**Documento:** Monitoramento, Observabilidade e Auditoria
**Versão:** 1.0
**Data:** 05/03/2026
**Status:** Em elaboração

## Documentação de Monitoramento, Observabilidade e Auditoria

Sistema: **SURA**
Cloud: **AWS** | Região: **São Paulo (sa-east-1)**
Ambientes: **Desenvolvimento (dev)** e **Homologação (hml)**
Arquitetura: **API REST em EC2 (m5.large)** + **PostgreSQL em RDS**

## 1\. Objetivo

Este documento define como o sistema SURA é acompanhado em tempo real, quais dados são coletados e quais ações executar quando algo sair do normal, com foco em:

- detectar falhas rapidamente
- evitar indisponibilidade
- melhorar performance
- apoiar investigações de erro e auditoria
- dar visibilidade técnica e operacional
  Monitoramento responde “está funcionando?”
  Observabilidade responde “por que não está funcionando?”.

---

## 2\. Escopo monitorado

### Infraestrutura

- Instâncias EC2 (API)
- Sistema operacional da EC2
- Rede (NetworkIn/Out)
- Disco e memória (via CloudWatch Agent)

### Aplicação

- API REST (endpoints, latência, taxa de erro)
- Logs estruturados (JSON)

### Banco de dados

- RDS PostgreSQL (conexões, latência, CPU, storage, IOPS)

### Auditoria e acesso

- Ações administrativas na conta AWS (CloudTrail)
- Sessões administrativas via SSM (logs)
- Controle de usuários e credenciais

---

## 3\. Ferramentas oficiais AWS

- **Amazon CloudWatch**
  - métricas
  - logs
  - dashboards
  - alarmes
- **Amazon RDS (PostgreSQL)**
  - banco gerenciado + métricas nativas
- **AWS CloudTrail**
  - auditoria de ações administrativas
- **Amazon S3 (bucket de auditoria)**
  - armazenamento dos logs do CloudTrail
- **AWS SNS**
  - envio de alertas por **e-mail**
- **AWS X-Ray** (via OpenTelemetry/ADOT)
  - tracing distribuído (observabilidade)

---

## 4\. Métricas coletadas

### 4.1 Infraestrutura EC2 (CloudWatch)

- CPUUtilization
- NetworkIn / NetworkOut
- StatusCheckFailed
  **Complementares (via CloudWatch Agent):**
- Memória utilizada (%)
- Disco utilizado (%)

### 4.2 Aplicação (API REST)

Métricas da aplicação serão coletadas via **CloudWatch Embedded Metric Format (EMF)** (geradas pela aplicação em logs JSON e convertidas em métricas).
Métricas mínimas:

- requests_total (por endpoint)
- error_4xx_total
- error_5xx_total
- latency_ms (p50/p95/p99)
- request_rate (RPS)

### 4.3 Banco (RDS PostgreSQL)

- CPUUtilization
- DatabaseConnections
- FreeStorageSpace
- ReadLatency / WriteLatency
- ReadIOPS / WriteIOPS (quando aplicável)

---

## 5\. Logs

### 5.1 Padrão oficial de log

Formato: **JSON estruturado**
Campos mínimos obrigatórios:

- timestamp (ISO-8601)
- level (INFO/WARN/ERROR/DEBUG)
- service (“sura”)
- env (“dev”/“hml”)
- message
- request_id
  Campos recomendados:
- http_method
- path
- status_code
- latency_ms
- trace_id / span_id (quando tracing estiver ativo)
- error.type / error.stack (quando houver erro)

### 5.2 Coleta e destino

Destino oficial: **CloudWatch Logs**
Serão coletados:

- logs da aplicação
- logs do sistema
- logs de sessão SSM

### 5.3 Retenção

- **CloudWatch Logs:** 90 dias

### 5.4 Eventos de auditoria da renovação de token

Toda tentativa de renovação de token no AuthApi deve gerar evento de auditoria em log estruturado e ser enviada ao mecanismo de observabilidade vigente, incluindo CloudWatch Logs quando aplicável.

Eventos mínimos:

- `TokenRefreshSucceeded`
- `RefreshTokenRotated`
- `RefreshTokenReuseDetected`
- `TokenRefreshDeniedExpiredToken`
- `TokenRefreshDeniedExpiredSession`
- `TokenRefreshDeniedRevokedToken`
- `TokenRefreshDeniedInvalidToken`
- `TokenRefreshDeniedInactiveUser`
- `TokenRefreshDeniedBlockedUser`
- `TokenRefreshDeniedRateLimited`
- `SessionActivityConfirmationRequested`
- `SessionActivityConfirmed`
- `SessionExpired`
- `SessionRevoked`

Campos mínimos:

- UserId, quando disponível.
- RefreshTokenId, quando disponível.
- IpAddress.
- UserAgent.
- EventType.
- FailureReason, quando aplicável.
- CreatedAt.
- CorrelationId ou RequestId, quando disponível.

Regras de segurança:

- O valor completo do RefreshToken não deve ser registrado em logs.
- O valor completo do AccessToken não deve ser registrado em logs.
- Logs podem conter identificadores internos, como RefreshTokenId, UserId, RequestId ou CorrelationId.
- Motivos de falha devem ser claros para auditoria, sem expor detalhes sensíveis.
- Tokens revogados, expirados ou inválidos nunca devem gerar novo AccessToken.
- Usuários INATIVOS ou BLOQUEADOS nunca devem renovar tokens.
- Sessões expiradas, revogadas ou comprometidas nunca devem permitir refresh, mesmo quando o RefreshToken ainda estiver dentro do TTL de 1 dia.
- Todo refresh bem-sucedido deve gerar evento de rotação do RefreshToken sem expor o valor bruto do token.

---

## 6\. Tracing (Observabilidade)

Ferramenta oficial: **AWS X-Ray**, com instrumentação via **OpenTelemetry (ADOT)**.
Objetivos:

- rastrear uma requisição ponta a ponta
- medir latência por endpoint
- identificar gargalos (ex.: banco)
- correlacionar traces com logs (trace_id)
  Status: **Implementação definida (a implantar)**

---

## 7\. Alertas e notificações

Canal oficial: **E-mail**, via **SNS**.

### 7.1 Severidades

- **Crítica:** impacto direto na disponibilidade/erro alto
- **Média:** degradação significativa, mas sistema ainda responde
- **Baixa:** tendência de problema (capacidade), sem urgência imediata

### 7.2 Alarmes oficiais (baseline)

#### EC2

- CPU > 90% por 5 min → Crítica
- CPU > 80% por 10 min → Média
- Disco > 90% → Crítica
- Disco > 80% → Média
- StatusCheckFailed > 0 → Crítica

#### API

- 5xx > 5% por 5 min → Crítica
- 5xx > 1% por 5 min → Média
- Latência p95 > 1500ms por 5 min → Crítica
- Latência p95 > 800ms por 10 min → Média

#### RDS PostgreSQL

- DatabaseConnections acima do limite definido → Média/Crítica (conforme limite)
- FreeStorageSpace baixo → Crítica
- ReadLatency/WriteLatency elevado → Média/Crítica
- CPU > 90% por 5 min → Crítica

---

## 8\. Dashboards

Ferramenta oficial: **CloudWatch Dashboards**
Dashboard padrão: **SURA – Overview**
Widgets mínimos:

- EC2: CPU, memória, disco, rede, status checks
- API: RPS, 4xx/5xx, latência p95/p99
- RDS: conexões, CPU, storage, latência read/write

---

## 9\. SLA / SLO / SLI

Status: **a definir formalmente** (documento registrará quando aprovado).
Recomendação (modelo):

- **SLI:** disponibilidade, taxa de erro, latência p95
- **SLO:** metas internas por ambiente/serviço
- **SLA:** compromisso externo (se existir)

---

## 10\. Procedimentos de incidente (Runbook)

### 10.1 Triagem inicial

1. Identificar qual alarme disparou (EC2 / API / RDS)
2. Checar Dashboard **SURA – Overview**
3. Consultar logs no CloudWatch Logs Insights
4. Se tracing ativo: abrir trace no X-Ray para requisições lentas/erro

### 10.2 Investigação por tipo

### **CPU alta (EC2)**

- validar processos e consumo
- verificar volume de tráfego (RPS)
- checar latência e taxa de erro na API
- avaliar necessidade de ajuste de instância/escala
  **Erros 5xx**
- buscar `level=ERROR` por `request_id`
- correlacionar com `trace_id`
- validar conectividade com RDS e timeouts
- verificar mudanças recentes (CloudTrail pode ajudar)
  **Latência alta**
- ver p95/p99 no dashboard
- abrir X-Ray e identificar o “span” mais lento
- checar ReadLatency/WriteLatency do RDS
- identificar endpoints mais afetados
  **Problemas no RDS**
- checar DatabaseConnections
- checar FreeStorageSpace
- checar latências
- avaliar queries lentas (Performance Insights se habilitado)

### 10.3 Pós-incidente

Para incidentes críticos:

- registrar timeline
- causa raiz
- impacto
- ação corretiva e preventiva (post-mortem)

---

## 11\. Segurança, auditoria e retenção

### 11.1 Política de usuários

- Usuário **master** → administração
- Usuário **dedicado** → aplicação

### 11.2 Rotação

- Rotação a cada **90 dias**

### 11.3 Auditoria (CloudTrail)

- CloudTrail ativo em todas as regiões
- destino: **S3 auditoria**
- retenção: **365 dias** (com lifecycle)

### 11.4 Proteção de dados em logs

Regras:

- não registrar segredos (tokens/senhas/chaves)
- mascarar dados sensíveis quando aplicável
- controle de acesso aos logs via IAM (menor privilégio)

---

## 12\. Credenciais: decisão oficial para eliminar Access Key na aplicação

A aplicação em EC2 **não deve usar Access Key fixa**.

### Padrão oficial

- A EC2 terá uma **IAM Role (Instance Profile)**
- A aplicação acessa serviços AWS via credenciais temporárias fornecidas automaticamente

### Benefícios

- sem segredo em arquivo/env
- rotação automática
- auditoria melhor
- reduz risco de vazamento

---

## Apêndice A — “Como saber se a Access Key mudou?”

**CloudTrail** registra os eventos:

- CreateAccessKey
- UpdateAccessKey
- DeleteAccessKey
  Caminho:
  CloudTrail → Event history → filtrar pelo nome do evento e pelo usuário.
  **Importante:** a _Secret Access Key_ só aparece **uma vez**, no momento da criação. Se foi perdida, deve-se **criar outra key** e invalidar a anterior.

---

## Apêndice B — Checklist de implementação

1. **CloudWatch Agent** na EC2 (memória/disco + logs)
2. **CloudWatch Log Groups** com retenção 90 dias
3. **SNS Topic** + inscrição de e-mail
4. **CloudWatch Alarms** (EC2 + RDS + API)
5. **Dashboard** “SURA – Overview”
6. **Logs JSON estruturados** (request_id obrigatório)
7. **EMF** para métricas da API
8. **RDS PostgreSQL** com métricas e alarmes
9. **X-Ray + OpenTelemetry (ADOT)** para tracing
10. **CloudTrail → S3 auditoria** com retenção 365 dias
