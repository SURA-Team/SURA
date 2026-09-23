---
tipo: adr
status: em-revisao
identificador: ADR-002
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - area/arquitetura
---

# ADR-002 — Execução dos microsserviços no ECS com Fargate

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE — proposto: Tech Lead e equipe responsável pela infraestrutura |

## Contexto

O backend terá vários serviços Python conteinerizados, deverá operar 24 horas e poderá crescer para mais de 500 usuários. A equipe é pequena e precisa minimizar administração de servidores e clusters.

## Decisão

Executar cada microsserviço como um serviço independente no **Amazon ECS com AWS Fargate**, utilizando imagens Docker armazenadas no Amazon ECR.

- Os serviços executarão em sub-redes privadas;
- O API Gateway acessará os serviços por integração privada e balanceamento;
- Cada serviço possuirá definição de tarefa, health check, configuração e escala próprias;
- Produção utilizará múltiplas tarefas para os serviços críticos;
- Logs serão enviados ao CloudWatch Logs.

## Consequências

### Positivas

- Dispensa gerenciamento de servidores e nós de cluster;
- Oferece isolamento, implantação e escala independentes;
- Tem complexidade operacional menor que Kubernetes;
- Integra-se diretamente com ECR, CloudWatch, Secrets Manager e autoscaling.

### Negativas e riscos

- Pode ter custo superior a EC2 bem otimizado em uso constante e elevado;
- Exige domínio de redes, IAM, balanceamento e configuração do ECS;
- Há dependência maior de serviços AWS;
- WebSocket exige configuração adequada de timeout, conexão e escala.

## Alternativas consideradas

- **Amazon EKS:** rejeitado inicialmente devido à complexidade operacional desproporcional ao tamanho da equipe;
- **EC2 gerenciada pela equipe:** rejeitado pela necessidade de manutenção de sistema operacional, capacidade e disponibilidade;
- **AWS Lambda:** não adotado como padrão devido aos serviços persistentes e às conexões WebSocket, podendo ser usado futuramente em tarefas pontuais.

## Critérios de revisão

Reavaliar se custo, requisitos de portabilidade, escala ou necessidade de recursos de orquestração avançada justificarem outra plataforma.

## Referências

- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md)
- [ADR-004 — Isolamento dos ambientes AWS](ADR-004-isolamento-dos-ambientes-aws.md)

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
