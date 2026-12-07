# Plano de implementação: [FUNCIONALIDADE]

**Branch da spec**: `feat/[CHAVE-DA-TAREFA]-[nome-curto]` | **Data**: [DATA] | **Spec**: [link]

**Entrada**: especificação da funcionalidade em `specs/[###-nome-da-funcionalidade]/spec.md`

**Observação**: este modelo é preenchido pelo comando `/speckit-plan`. Escreva em português do Brasil. Este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

[Extraia da spec: o requisito principal e a abordagem técnica que saiu da pesquisa]

## Contexto técnico

<!--
  AÇÃO NECESSÁRIA: substitua o conteúdo desta seção pelos detalhes técnicos da
  funcionalidade. A estrutura abaixo é uma orientação para o preenchimento.
  O que já está decidido no acervo é citado pelo identificador, sem copiar.
-->

**Linguagem e versão**: [por exemplo: Python 3.12, TypeScript, ou NEEDS CLARIFICATION]

**Dependências principais**: [por exemplo: FastAPI, Expo, React, ou NEEDS CLARIFICATION]

**Armazenamento**: [se houver, por exemplo: PostgreSQL do próprio serviço (ADR-001), armazenamento de objetos (ADR-003), ou N/A]

**Testes**: [por exemplo: pytest em tests/unit, tests/contract e tests/integration; Jest no app; ou NEEDS CLARIFICATION]

**Plataforma alvo**: [por exemplo: serviço em contêiner gerenciado (ADR-002), app Android e iOS, web, ou NEEDS CLARIFICATION]

**Partes afetadas**: [por exemplo: services/users-api, apps/mobile, apps/web, ou NEEDS CLARIFICATION]

**Metas de desempenho**: [do domínio, por exemplo: p95 abaixo de 200 ms, ou NEEDS CLARIFICATION]

**Restrições**: [do domínio, por exemplo: funcionar offline, LGPD, ou NEEDS CLARIFICATION]

**Escala e escopo**: [do domínio, por exemplo: número de propriedades, usuários ou telas, ou NEEDS CLARIFICATION]

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

[Verificações definidas a partir de `.specify/memory/constitution.md`]

## Contratos e decisões do acervo

<!--
  O contrato oficial fica em docs/04-contratos/. Quando a funcionalidade cria ou
  muda uma rota, um campo ou um evento, ele é alterado nesta branch, junto com
  este plano, antes do código (princípio II da constituição). A pasta contracts/ desta
  spec não substitui o contrato do acervo. Decisão de mão única vira ADR em docs/02-arquitetura/adrs/
  (ADR-032).
-->

- **Contratos**: [links para os arquivos de docs/04-contratos/ afetados e o que muda em cada um]
- **ADRs**: [ADRs vigentes que esta funcionalidade segue, e ADR novo se houver decisão de mão única]

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/[###-funcionalidade]/
├── spec.md              # Especificação (comando /speckit-specify)
├── plan.md              # Este arquivo (saída do comando /speckit-plan)
├── research.md          # Saída da Fase 0 (comando /speckit-plan)
├── data-model.md        # Saída da Fase 1 (comando /speckit-plan)
├── quickstart.md        # Saída da Fase 1 (comando /speckit-plan)
├── contracts/           # Saída da Fase 1 (comando /speckit-plan); o oficial fica em docs/04-contratos/
└── tasks.md             # Saída da Fase 2 (comando /speckit-tasks, NÃO criado pelo /speckit-plan)
```

### Código-fonte (raiz do repositório)

<!--
  AÇÃO NECESSÁRIA: substitua a árvore abaixo pelos caminhos reais desta
  funcionalidade. Apague as partes que não forem usadas e detalhe as que forem.
  O plano entregue não deve conter os rótulos "Parte".
-->

```text
# [REMOVA SE NÃO FOR USADA] Parte 1: serviço Python
services/<nome-do-servico>/
├── src/<pacote_do_servico>/
│   ├── api/
│   ├── application/
│   ├── domain/
│   └── infrastructure/
└── tests/
    ├── contract/
    ├── integration/
    └── unit/

# [REMOVA SE NÃO FOR USADA] Parte 2: aplicativo React Native (Expo)
apps/mobile/src/
├── app/
├── features/
└── services/

# [REMOVA SE NÃO FOR USADA] Parte 3: frontend web
apps/web/src/

# [REMOVA SE NÃO FOR USADA] Parte 4: pacote comum Python
packages/python/sura-common/
```

**Decisão de estrutura**: [Registre a estrutura escolhida e cite os diretórios reais acima]

## Acompanhamento de complexidade

> **Preencha SOMENTE se a verificação da constituição tiver violações que precisem ser justificadas**

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| [por exemplo: serviço novo] | [necessidade atual] | [por que os serviços existentes não bastam] |
| [por exemplo: acesso ao banco de outro serviço] | [problema específico] | [por que a API do outro serviço não basta] |
