# Segurança e conformidade

## DOCUMENTAÇÃO DE SEGURANÇA E CONFORMIDADE

Projeto: SURA
Módulo: Infraestrutura
Título: Documentação de Segurança e Conformidade
Data: 11/03/2026
Elaboração: Henrique Gravi
Status: Aprovado

---

## 1\. Introdução

Este documento tem como objetivo registrar e formalizar os controles de segurança da informação e práticas de conformidade aplicadas à infraestrutura do projeto SURA hospedada na plataforma Amazon Web Services (AWS).
A documentação estabelece diretrizes relacionadas à proteção de dados, controle de acessos administrativos, auditoria de atividades e monitoramento do ambiente em nuvem.
Essas práticas visam garantir rastreabilidade das operações realizadas na infraestrutura, reduzir riscos de segurança e apoiar processos de auditoria técnica e administrativa.

---

## 2\. Identificação do Sistema

O sistema documentado corresponde a uma API interna utilizada no projeto SURA.
A infraestrutura está hospedada na plataforma Amazon Web Services (AWS), operando na região **sa-east-1**.
A escala inicial prevista para o sistema é de aproximadamente **103 usuários**, com planejamento de expansão para mais de **500 usuários**.
O ambiente é classificado como **crítico**, considerando a dependência operacional do sistema e o processamento de dados pela aplicação.

---

## 3\. Infraestrutura e Componentes

A arquitetura do ambiente utiliza serviços gerenciados da AWS para garantir disponibilidade, monitoramento e controle administrativo.
Componentes principais da infraestrutura:
Compute
Instâncias **Amazon EC2** responsáveis pela execução da API da aplicação.
Banco de Dados
**Amazon RDS PostgreSQL** utilizado para armazenamento de dados do sistema.
Monitoramento
**Amazon CloudWatch** utilizado para coleta de métricas, logs operacionais e alarmes.
Auditoria
**AWS CloudTrail** utilizado para registrar todas as ações administrativas realizadas na conta AWS.
Armazenamento de logs
**Amazon S3** utilizado para retenção e armazenamento de logs de auditoria.

---

## 4\. Controle de Acesso e Identidade

O controle de acesso à infraestrutura AWS é realizado através do serviço **AWS Identity and Access Management (IAM)**.
O acesso administrativo é restrito a usuários autorizados e configurados em grupos específicos de administração.
As seguintes práticas de segurança são aplicadas:

- autenticação multifator (MFA) obrigatória para usuários administrativos
- acesso às instâncias EC2 exclusivamente através do **AWS Systems Manager Session Manager**
- utilização de usuários dedicados para execução da aplicação
- segregação entre acesso administrativo e acesso operacional
  Essas medidas garantem rastreabilidade de acessos e redução de risco de uso indevido da infraestrutura.

---

## 5\. Gestão de Credenciais

As credenciais utilizadas pela aplicação e pelos serviços da infraestrutura são armazenadas de forma segura no **AWS Secrets Manager**.
O usuário master do banco de dados é utilizado exclusivamente para atividades administrativas.
Aplicações utilizam usuários dedicados com permissões restritas para acesso ao banco de dados.
A rotação de credenciais é realizada com periodicidade de **90 dias**, garantindo atualização periódica das chaves de acesso.

---

## 6\. Proteção de Dados

A infraestrutura utiliza mecanismos de proteção de dados fornecidos pelos serviços da AWS.
Proteção de dados em trânsito
A comunicação entre clientes e a aplicação é realizada utilizando **HTTPS/TLS**, garantindo criptografia durante a transmissão de dados.
Proteção de dados em repouso

- O bucket S3 utilizado no ambiente possui **criptografia de dados em repouso habilitada**.
- O banco de dados **Amazon RDS utiliza criptografia habilitada via AWS KMS**.
  O bucket S3 também possui **bloqueio de acesso público**, garantindo que dados armazenados não possam ser acessados externamente sem autorização.

---

## 7\. Auditoria e Registro de Atividades

O registro de atividades administrativas na conta AWS é realizado através do serviço **AWS CloudTrail**.
Todas as ações executadas em serviços como EC2, IAM, RDS e S3 são registradas e armazenadas para fins de auditoria.
Os logs de auditoria são armazenados em bucket S3 dedicado.
Períodos de retenção definidos:
Logs de auditoria (CloudTrail)
365 dias
Logs operacionais (CloudWatch Logs)
90 dias
Essa configuração permite rastrear alterações na infraestrutura e apoiar investigações técnicas ou operacionais.

---

## 8\. Monitoramento de Segurança

O monitoramento do ambiente é realizado através do **Amazon CloudWatch**.
O serviço coleta métricas de desempenho da infraestrutura e da aplicação, incluindo:

- utilização de CPU das instâncias EC2
- métricas de rede (NetworkIn / NetworkOut)
- métricas do banco de dados RDS
- logs do sistema operacional e da aplicação
  Alarmes são configurados para identificar eventos críticos como uso elevado de recursos ou falhas operacionais.
  Alertas são enviados através do **Amazon SNS** para notificação administrativa.

---

## 9\. Continuidade e Recuperação

O ambiente utiliza mecanismos de backup fornecidos pelo serviço **Amazon RDS**, permitindo recuperação de dados do banco de dados.
Para armazenamento em S3, é recomendado o uso de **versionamento de objetos** para proteção contra exclusões ou alterações acidentais.
A definição de políticas adicionais de backup e recuperação de desastres encontra-se em planejamento para evolução da infraestrutura.

---

## 10\. Gestão de Vulnerabilidades

Atualmente não existe processo formal documentado de varredura de vulnerabilidades ou testes de segurança.
A definição de procedimentos de segurança adicionais, incluindo **scans de vulnerabilidade, atualizações de segurança e testes de penetração**, encontra-se em planejamento para evolução futura da infraestrutura.

---

## 11\. Conformidade e Governança

No momento, o ambiente não possui exigências formais de conformidade regulatória específicas como **ISO 27001, SOC2 ou PCI-DSS**.
A infraestrutura segue boas práticas operacionais da plataforma AWS para segurança, auditoria e controle de acessos.
A definição de classificação de dados e políticas formais de governança de segurança encontra-se em planejamento para futuras melhorias do ambiente.
