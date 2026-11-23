# Constituição do SURA

Esta constituição é a porta de entrada do Spec Kit para as regras do SURA — Sistema Unificado Rede Andrade. Ela não repete regras: aponta para o [AGENTS.md](../../AGENTS.md) da raiz e para os ADRs, que são a fonte. Se esta constituição e o `AGENTS.md` ou um ADR divergirem, valem o `AGENTS.md` e o ADR, e a divergência é corrigida aqui.

A adoção do Spec Kit está no [ADR-039 — Spec-Driven Development com o Spec Kit](../../docs/02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).

## Princípios

### I. Fonte de verdade

Vale como decisão o que está em `docs/` e em `specs/` na `dev` e a resposta decidida na aba Decisões do Suricato, citada pelo id. Branch e PR aberto são propostas. Detalhes na seção "Fonte de verdade" do `AGENTS.md`.

**Verificação**: o plano cita pelo identificador as Feature Specs, regras, requisitos, ADRs e contratos em que se apoia, sem copiá-los, e não usa como fonte nada que esteja só em branch ou PR aberto.

### II. Contrato do acervo

O código segue o contrato OpenAPI do módulo em `docs/04-contratos/` e os ADRs de convenção (ADR-010, ADR-011, ADR-012 e ADR-019). Quando a funcionalidade muda o contrato, o contrato do acervo é alterado no mesmo PR; a pasta `contracts/` da spec não o substitui.

**Verificação**: toda rota nova ou alterada do plano aponta para o contrato de `docs/04-contratos/` e para o que muda nele.

### III. Serviços donos dos próprios dados

Cada serviço é dono dos próprios dados e não acessa o banco de outro serviço (ADR-001). `packages/` não recebe regra de negócio. Não se cria serviço fora do HLD geral do SURA ou de uma decisão registrada. Detalhes na seção "Código" do `AGENTS.md`.

**Verificação**: o plano não lê nem grava no banco de outro serviço e não cria serviço novo sem ADR.

### IV. Segurança, auditoria e LGPD

As regras de respostas, logs, segredos e autenticação estão na seção "Contratos, respostas e segurança" do `AGENTS.md`. Tudo o que toca segurança, autenticação, permissões ou LGPD é decisão de mão única.

**Verificação**: o plano trata erros sem expor detalhe técnico, não registra segredo nem dado pessoal em log e aponta o ADR de cada decisão de segurança.

### V. Decisão que falta

Lacuna não é preenchida por suposição. O que falta é decidido conforme a seção "Decisão que falta" do `AGENTS.md` e o ADR-032, com a exceção do ADR-039: na funcionalidade nova, as decisões técnicas ficam no `plan.md`, do Tech Lead. Decisão de mão única vira ADR em `docs/02-arquitetura/adrs/`.

**Verificação**: não há `[NEEDS CLARIFICATION]` em aberto no plano, e cada decisão de mão única tem ADR.

### VI. Português do Brasil

Spec, plano, tarefas, código, comentários, logs, commits e PRs são escritos em português do Brasil.

**Verificação**: os arquivos da spec estão em português do Brasil.

## Papéis no ciclo da spec

Quem escreve cada arquivo está no item 4 do ADR-039: o `spec.md` é do PO, com a UX/UI para tela, fluxo e layout; o `plan.md` é do Tech Lead; o `tasks.md` e o código são do dev dono da spec; a validação é de outro dev, por revisão cruzada.

## Governança

Esta constituição muda por PR, como qualquer documento. Uma regra nova entra primeiro no `AGENTS.md` ou num ADR, e aqui só se acrescenta o apontamento e a verificação correspondente.

**Versão**: 1.0.0 | **Ratificada em**: 2026-11-23 | **Última alteração**: 2026-11-23
