# Especificação da funcionalidade: [NOME DA FUNCIONALIDADE]

**Branch da spec**: `docs/[CHAVE-DA-TAREFA]-[nome-curto]`

**Tarefa no Suricato**: [CHAVE-DA-TAREFA, que é `SPEC-NNN` enquanto o Suricato não der chave à tarefa criada à mão]

**Criada em**: [DATA]

**Entrada**: descrição de quem pediu: "$ARGUMENTS"

<!--
  Escreva em português do Brasil. Este arquivo é do PO, com a UX/UI para tela,
  fluxo e layout (ADR-039, item 4). Descreva o quê e o porquê, sem detalhe de
  implementação: arquitetura, contratos e decisões técnicas ficam no plan.md.
-->

## Referências do acervo *(preencha quando houver)*

<!--
  Quando a funcionalidade mexer em algo que já existe, aponte para a Feature Spec,
  as regras (RN-<MÓDULO>-NN), os requisitos (RF-<MÓDULO>-NN), os ADRs e o contrato
  que descrevem o comportamento atual, e descreva aqui só o que muda. Não copie o
  conteúdo deles.
-->

- [Feature Spec, regra, requisito, ADR ou contrato, com link relativo]

## Cenários de usuário e testes *(obrigatório)*

<!--
  IMPORTANTE: as histórias de usuário devem ser PRIORIZADAS como jornadas, em ordem
  de importância. Cada história precisa ser TESTÁVEL DE FORMA INDEPENDENTE: se só uma
  delas for implementada, ainda deve existir um MVP viável que entregue valor.

  Atribua prioridades (P1, P2, P3 etc.) a cada história, sendo P1 a mais crítica.
  Pense em cada história como uma fatia de funcionalidade que pode ser:
  - desenvolvida de forma independente;
  - testada de forma independente;
  - implantada de forma independente;
  - demonstrada aos usuários de forma independente.
-->

### História de usuário 1 - [Título curto] (Prioridade: P1)

[Descreva esta jornada em linguagem simples]

**Por que esta prioridade**: [Explique o valor e por que ela tem esta prioridade]

**Teste independente**: [Descreva como testá-la sozinha, por exemplo: "Pode ser testada por completo com [ação específica] e entrega [valor específico]"]

**Cenários de aceite**:

1. **Dado** [estado inicial], **quando** [ação], **então** [resultado esperado]
2. **Dado** [estado inicial], **quando** [ação], **então** [resultado esperado]

---

### História de usuário 2 - [Título curto] (Prioridade: P2)

[Descreva esta jornada em linguagem simples]

**Por que esta prioridade**: [Explique o valor e por que ela tem esta prioridade]

**Teste independente**: [Descreva como testá-la sozinha]

**Cenários de aceite**:

1. **Dado** [estado inicial], **quando** [ação], **então** [resultado esperado]

---

### História de usuário 3 - [Título curto] (Prioridade: P3)

[Descreva esta jornada em linguagem simples]

**Por que esta prioridade**: [Explique o valor e por que ela tem esta prioridade]

**Teste independente**: [Descreva como testá-la sozinha]

**Cenários de aceite**:

1. **Dado** [estado inicial], **quando** [ação], **então** [resultado esperado]

---

[Acrescente outras histórias de usuário se precisar, cada uma com prioridade]

### Casos de borda

<!--
  AÇÃO NECESSÁRIA: o conteúdo desta seção é só um exemplo.
  Substitua pelos casos de borda reais.
-->

- O que acontece quando [condição de limite]?
- Como o sistema trata [cenário de erro]?

## Requisitos *(obrigatório)*

<!--
  AÇÃO NECESSÁRIA: o conteúdo desta seção é só um exemplo.
  Substitua pelos requisitos funcionais reais.

  Os códigos FR-001, FR-002 etc. valem só dentro desta spec: as skills do Spec Kit
  usam esses códigos para cruzar a spec, o plano e as tarefas. Requisitos e regras do
  acervo são citados pelo identificador deles (RF-AUTH-01, RN-AUTH-12), sem renumerar.
-->

### Requisitos funcionais

- **FR-001**: O sistema DEVE [capacidade específica, por exemplo: "permitir que o usuário crie uma conversa"]
- **FR-002**: O sistema DEVE [capacidade específica, por exemplo: "validar o e-mail informado"]
- **FR-003**: O usuário DEVE conseguir [interação principal, por exemplo: "redefinir a própria senha"]
- **FR-004**: O sistema DEVE [requisito de dados, por exemplo: "guardar as preferências do usuário"]
- **FR-005**: O sistema DEVE [comportamento, por exemplo: "registrar os eventos de segurança na auditoria"]

*Exemplo de como marcar um requisito ainda não definido:*

- **FR-006**: O sistema DEVE autenticar o usuário por [NEEDS CLARIFICATION: método de autenticação não informado]
- **FR-007**: O sistema DEVE manter os dados do usuário por [NEEDS CLARIFICATION: prazo de retenção não informado]

### Entidades principais *(inclua se a funcionalidade envolver dados)*

- **[Entidade 1]**: [O que ela representa e seus atributos principais, sem detalhe de implementação]
- **[Entidade 2]**: [O que ela representa e como se relaciona com outras entidades]

## Critérios de sucesso *(obrigatório)*

<!--
  AÇÃO NECESSÁRIA: defina critérios de sucesso mensuráveis.
  Eles não dependem de tecnologia e precisam poder ser medidos.
-->

### Resultados mensuráveis

- **SC-001**: [Métrica mensurável, por exemplo: "O usuário conclui o cadastro em menos de 2 minutos"]
- **SC-002**: [Métrica mensurável, por exemplo: "O sistema atende 1.000 usuários simultâneos sem degradação"]
- **SC-003**: [Métrica de satisfação, por exemplo: "90% dos usuários concluem a tarefa principal na primeira tentativa"]
- **SC-004**: [Métrica de negócio, por exemplo: "Reduzir em 50% os chamados de suporte sobre [X]"]

## Premissas

<!--
  AÇÃO NECESSÁRIA: o conteúdo desta seção é só um exemplo.
  Substitua pelas premissas reais, adotadas quando a descrição da funcionalidade não
  definiu algum detalhe. Premissa não é decisão: o que precisar de decisão vira
  [NEEDS CLARIFICATION] ou segue a seção "Decisão que falta" do AGENTS.md.
-->

- [Premissa sobre os usuários, por exemplo: "O usuário tem conexão estável com a internet"]
- [Premissa sobre o escopo, por exemplo: "O aplicativo fica fora desta primeira versão"]
- [Premissa sobre dados ou ambiente, por exemplo: "A autenticação atual será reaproveitada"]
- [Dependência de sistema ou serviço existente, por exemplo: "Depende da consulta de usuário do Serviço de Usuários"]
