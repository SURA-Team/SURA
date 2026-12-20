---
tipo: adr
status: aprovado
identificador: ADR-002
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-002 — Execução dos microsserviços em contêineres gerenciados

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Aceito         |
| Data      | 2026-09-21     |
| Decisores | Tech Lead |

## Contexto

O backend terá vários serviços Python conteinerizados, deverá operar 24 horas e poderá crescer para mais de 500 usuários. A equipe é pequena e precisa minimizar administração de servidores e clusters.

## Decisão

Executar cada microsserviço como um serviço independente em **contêineres gerenciados, sem servidores operados pelo time**, utilizando imagens Docker armazenadas num registro privado de imagens.

- Os serviços executarão em sub-redes privadas;
- O gateway de API acessará os serviços por integração privada e balanceamento;
- Cada serviço possuirá definição de execução, health check, configuração e escala próprias;
- Produção utilizará múltiplas instâncias para os serviços críticos;
- Logs serão enviados ao serviço de logs centralizado.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

### Positivas

- Dispensa gerenciamento de servidores e nós de cluster;
- Oferece isolamento, implantação e escala independentes;
- Tem complexidade operacional menor que Kubernetes;
- Integra-se ao registro de imagens, aos logs, ao gerenciador de segredos e à escala automática do provedor.

### Negativas e riscos

- Pode ter custo superior a máquinas virtuais bem otimizadas em uso constante e elevado;
- Exige domínio de redes, controle de acesso, balanceamento e configuração da plataforma de contêineres;
- Há dependência maior dos serviços gerenciados do provedor;
- WebSocket exige configuração adequada de timeout, conexão e escala.

## Alternativas consideradas

- **Kubernetes gerenciado:** rejeitado inicialmente devido à complexidade operacional desproporcional ao tamanho da equipe;
- **Máquinas virtuais gerenciadas pela equipe:** rejeitado pela necessidade de manutenção de sistema operacional, capacidade e disponibilidade;
- **Funções sem servidor:** não adotado como padrão devido aos serviços persistentes e às conexões WebSocket, podendo ser usado futuramente em tarefas pontuais.

## Critérios de revisão

Reavaliar se custo, requisitos de portabilidade, escala ou necessidade de recursos de orquestração avançada justificarem outra plataforma.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
