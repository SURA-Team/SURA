# Acessos e Credenciais

## **1\. Identificação do Documento**

**Projeto:** S.U.R.A. — Sistema Unificado Rede Andrade
**Documento:** Monitoramento e Escalabilidade
**Versão:** 1.0
**Data:** 05/03/2026
**Status:** Em elaboração

---

## **2\. Sistema**

**Tipo:** Sistema Interno com API
**Região:** sa-east-1
**Escala:** 103 usuários (planejado até 500+)
**Criticidade:** Crítico (LGPD)

---

## **3\. Acesso Administrativo**

**Usuários IAM autorizados:**

- usuario1
- usuario2
  **Grupo:**
  EC2-Prod-Master-Admins
  **Restrição:**
  Tag obrigatória na instância → `SSMAdmin=master`
  **Forma de acesso:**
  AWS Systems Manager — Session Manager
  **MFA:**
  Obrigatório para ambos usuários
  **Logs de sessão:**
- CloudWatch Logs
- S3 (auditoria)

---

## **4\. Banco de Dados (RDS)**

**Identifier Produção:**
usuario1
**Identifier Testes:**
usuario2
**Armazenamento de credenciais:**
AWS Secrets Manager
**Política de usuários:**

- Usuário **master** → administração
- Usuário **dedicado** → aplicação
  **Rotação de credenciais:**
  A cada **90 dias**

---

## **5\. Auditoria**

### **CloudTrail**

- Ativo em **todas as regiões**
- Destino: **S3 auditoria**
- Retenção: **365 dias** com lifecycle policy

---

## **6\. Monitoramento**

### **CloudWatch**

Monitoramento de:

- Logs da aplicação
- Logs do sistema
- Logs de sessão SSM
- Alarmes de **CPU**
- Alarmes de **memória**
- Alarmes de **disco**
- Alarmes do **RDS**
  **Retenção de logs:**
  90 dias

---

## **7\. S3**

**Bucket:**
bucket
**Configuração:**

- Block Public Access **ativado**
- Criptografia **habilitada**
- Versionamento **recomendado**

---

## **8\. Escalabilidade**

A infraestrutura está preparada para:

- Implementação de **Auto Scaling**
- Inclusão futura de **Application Load Balancer (ALB) interno**
  **Sessão da aplicação:**
  Armazenada no **PostgreSQL**, permitindo execução em **múltiplas instâncias**.
