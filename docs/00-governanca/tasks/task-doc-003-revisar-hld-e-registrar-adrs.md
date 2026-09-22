# TASK-DOC-003 — Revisar o HLD geral e registrar as decisões arquiteturais

## Objetivo

Revisar a arquitetura de alto nível do SURA, separar decisões que exigem histórico próprio e tornar explícitas as pendências necessárias para sua aprovação.

## Contexto

O [HLD geral](../../02-arquitetura/hld/hld-geral-sura.md) está em revisão, assume quatro ADRs ainda inexistentes no repositório e registra decisões operacionais pendentes. O documento deve permanecer em alto nível e apontar para ADRs e documentos especializados.

Os ADRs `ADR-001` a `ADR-020` já estão registrados com status `Proposto`. Os ADRs `ADR-010` a `ADR-020`, derivados da revisão do contrato de API, alcançam módulos que ainda não possuem documentação e mantêm pendências de conciliação registradas em cada documento.

## Dependências

- conclusão de [TASK-DOC-001](task-doc-001-inventariar-e-priorizar-documentacao-tecnica.md);
- validação técnica dos limites dos serviços e integrações;
- fontes aprovadas para decisões de infraestrutura, segurança, dados e comunicação.

## Escopo

- revisar o HLD geral contra as fontes técnicas vigentes;
- registrar como ADRs com status `Proposto` as decisões arquiteturais que ainda exigem aprovação;
- iniciar pelos ADRs já citados como `ADR-001` a `ADR-004`, preservando seus identificadores;
- identificar outras decisões relevantes que necessitem de ADR, sem considerá-las aprovadas;
- remover do HLD somente detalhes que forem transferidos para uma fonte mais adequada, mantendo links relativos;
- atualizar status, referências e pendências do HLD conforme as decisões efetivamente validadas.

## Fora do escopo

- marcar ADRs como `Aceito` sem evidência de aprovação;
- detalhar contratos, payloads, regras de negócio ou implementação interna dos serviços;
- escolher silenciosamente alternativas para SLA, RTO, RPO, retenção ou outras pendências.

## Critérios de aceite

- [ ] Cada decisão arquitetural relevante está no HLD ou em ADR referenciado, conforme seu ciclo de vida.
- [ ] Os ADRs `ADR-001` a `ADR-004` existem e seus status correspondem às aprovações disponíveis.
- [ ] Os ADRs que dependem de outra decisão apontam explicitamente a dependência, sem antecipá-la.
- [ ] Não existem dois ADRs propondo significados diferentes para o mesmo identificador público.
- [ ] Hipóteses, propostas e decisões aprovadas podem ser distinguidas sem ambiguidade.
- [ ] As pendências do HLD indicam a decisão necessária e seu impacto.
- [ ] O HLD não duplica contratos, regras funcionais ou instruções detalhadas de implementação.
- [ ] Links entre HLD e ADRs são relativos e válidos.

## Pendências

> **PENDENTE:** identificar as pessoas ou instância responsáveis pela aprovação dos ADRs.

> **PENDENTE:** confirmar as decisões sobre SLA, RTO, RPO e retenção antes de tratá-las como requisitos vigentes.
