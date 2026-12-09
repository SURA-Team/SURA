---

description: "Modelo da lista de tarefas para implementar uma funcionalidade"
---

# Tarefas: [NOME DA FUNCIONALIDADE]

**Entrada**: documentos de desenho em `specs/[###-nome-da-funcionalidade]/`

**Tarefa no Suricato**: [CHAVE-DA-TAREFA, que é `SPEC-NNN` enquanto o Suricato não der chave à tarefa criada à mão]. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: plan.md (obrigatório), spec.md (obrigatório para as histórias de usuário), research.md, data-model.md, contracts/

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Telas**: cada história que cria ou altera uma tela tem, ao fim da implementação dela, uma tarefa de conferência com os frames do Figma apontados no spec.md, abertos pelo MCP do Figma antes do código. O resultado, tela por tela, vai na descrição do PR, e as divergências que contradizem uma regra vão à UX/UI (princípio VII da constituição; AGENTS.md, Spec-Driven Development, item 8).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

Escreva em português do Brasil.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (por exemplo: US1, US2, US3)
- Inclua os caminhos exatos dos arquivos na descrição

## Convenções de caminho

- **Serviço Python**: `services/<nome-do-servico>/src/<pacote_do_servico>/` e `services/<nome-do-servico>/tests/`
- **Aplicativo**: `apps/mobile/src/`
- **Frontend web**: `apps/web/src/`
- **Contratos**: `docs/04-contratos/`
- Os caminhos abaixo são exemplos; ajuste à estrutura do plan.md

<!--
  ============================================================================
  IMPORTANTE: as tarefas abaixo são EXEMPLOS, só para ilustrar.

  O comando /speckit-tasks DEVE substituí-las por tarefas reais, com base em:
  - histórias de usuário do spec.md (com as prioridades P1, P2, P3...);
  - requisitos e decisões do plan.md;
  - entidades do data-model.md;
  - rotas de contracts/ e do contrato oficial em docs/04-contratos/.

  As tarefas DEVEM ser organizadas por história de usuário, para que cada uma possa ser:
  - implementada de forma independente;
  - testada de forma independente;
  - entregue como incremento do MVP.

  NÃO mantenha estas tarefas de exemplo no tasks.md gerado.
  ============================================================================
-->

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: estrutura inicial e configuração

- [ ] T001 Criar a estrutura do projeto conforme o plano de implementação
- [ ] T002 Inicializar o projeto [linguagem] com as dependências de [framework]
- [ ] T003 [P] Configurar as ferramentas de lint e formatação

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: infraestrutura central que PRECISA estar pronta antes de QUALQUER história de usuário

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

Exemplos de tarefas de base (ajuste ao projeto):

- [ ] T004 Criar o schema do banco e a estrutura de migrations
- [ ] T005 [P] Integrar a autenticação e a autorização da Auth API
- [ ] T006 [P] Criar a estrutura de rotas e middlewares da API
- [ ] T007 Criar as entidades de base das quais as histórias dependem
- [ ] T008 Configurar o tratamento de erros e os logs estruturados
- [ ] T009 Configurar as variáveis de ambiente

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar em paralelo

---

## Fase 3: História de usuário 1 - [Título] (Prioridade: P1) 🎯 MVP

**Objetivo**: [Descrição curta do que esta história entrega]

**Teste independente**: [Como verificar que esta história funciona sozinha]

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **OBSERVAÇÃO: escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [ ] T010 [P] [US1] Teste de contrato de [rota] em services/<servico>/tests/contract/test_[nome].py
- [ ] T011 [P] [US1] Teste de integração de [jornada] em services/<servico>/tests/integration/test_[nome].py

### Implementação da história de usuário 1

- [ ] T012 [P] [US1] Criar a entidade [Entidade1] em services/<servico>/src/<pacote>/domain/[entidade1].py
- [ ] T013 [P] [US1] Criar a entidade [Entidade2] em services/<servico>/src/<pacote>/domain/[entidade2].py
- [ ] T014 [US1] Implementar o caso de uso [CasoDeUso] em services/<servico>/src/<pacote>/application/[caso_de_uso].py (depende de T012 e T013)
- [ ] T015 [US1] Implementar [rota ou tela] em [local]/[arquivo]
- [ ] T016 [US1] Acrescentar validação e tratamento de erros
- [ ] T017 [US1] Acrescentar logs das operações da história de usuário 1

**Ponto de verificação**: aqui, a história de usuário 1 já funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - [Título] (Prioridade: P2)

**Objetivo**: [Descrição curta do que esta história entrega]

**Teste independente**: [Como verificar que esta história funciona sozinha]

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [ ] T018 [P] [US2] Teste de contrato de [rota] em services/<servico>/tests/contract/test_[nome].py
- [ ] T019 [P] [US2] Teste de integração de [jornada] em services/<servico>/tests/integration/test_[nome].py

### Implementação da história de usuário 2

- [ ] T020 [P] [US2] Criar a entidade [Entidade] em services/<servico>/src/<pacote>/domain/[entidade].py
- [ ] T021 [US2] Implementar o caso de uso [CasoDeUso] em services/<servico>/src/<pacote>/application/[caso_de_uso].py
- [ ] T022 [US2] Implementar [rota ou tela] em [local]/[arquivo]
- [ ] T023 [US2] Integrar com os componentes da história de usuário 1 (se precisar)

**Ponto de verificação**: aqui, as histórias de usuário 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - [Título] (Prioridade: P3)

**Objetivo**: [Descrição curta do que esta história entrega]

**Teste independente**: [Como verificar que esta história funciona sozinha]

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T024 [P] [US3] Teste de contrato de [rota] em services/<servico>/tests/contract/test_[nome].py
- [ ] T025 [P] [US3] Teste de integração de [jornada] em services/<servico>/tests/integration/test_[nome].py

### Implementação da história de usuário 3

- [ ] T026 [P] [US3] Criar a entidade [Entidade] em services/<servico>/src/<pacote>/domain/[entidade].py
- [ ] T027 [US3] Implementar o caso de uso [CasoDeUso] em services/<servico>/src/<pacote>/application/[caso_de_uso].py
- [ ] T028 [US3] Implementar [rota ou tela] em [local]/[arquivo]

**Ponto de verificação**: todas as histórias de usuário funcionam de forma independente

---

[Acrescente outras fases de história de usuário se precisar, no mesmo padrão]

---

## Fase N: Acabamento e assuntos transversais

**Objetivo**: melhorias que afetam várias histórias de usuário

- [ ] TXXX [P] Atualizar a documentação técnica do código (README do serviço ou do app) e, se a entrega mudou regra, contrato ou decisão, o acervo em docs/
- [ ] TXXX Limpeza e refatoração do código
- [ ] TXXX Otimização de desempenho entre as histórias
- [ ] TXXX [P] Testes unitários adicionais (se pedidos) em services/<servico>/tests/unit/
- [ ] TXXX Reforço de segurança
- [ ] TXXX Validar o quickstart.md

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências; pode começar na hora
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA todas as histórias de usuário
- **Histórias de usuário (Fase 3 em diante)**: todas dependem da Base
  - depois disso, as histórias podem seguir em paralelo (se houver gente);
  - ou em sequência, por prioridade (P1 → P2 → P3)
- **Acabamento (fase final)**: depende das histórias de usuário desejadas estarem prontas

### Dependências entre histórias de usuário

- **História de usuário 1 (P1)**: começa depois da Base (Fase 2); não depende de outras histórias
- **História de usuário 2 (P2)**: começa depois da Base (Fase 2); pode integrar com a US1, mas deve ser testável sozinha
- **História de usuário 3 (P3)**: começa depois da Base (Fase 2); pode integrar com a US1 e a US2, mas deve ser testável sozinha

### Dentro de cada história de usuário

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- Entidades antes dos casos de uso
- Casos de uso antes das rotas
- Implementação principal antes da integração
- Frame do Figma aberto antes do código da tela, e a conferência com ele no fim da história
- História concluída antes de passar para a próxima prioridade

### Oportunidades de paralelismo

- As tarefas de Preparação marcadas com [P] podem rodar em paralelo
- As tarefas de Base marcadas com [P] podem rodar em paralelo (dentro da Fase 2)
- Terminada a Base, as histórias de usuário podem começar em paralelo (se a equipe permitir)
- Os testes de uma história marcados com [P] podem rodar em paralelo
- As entidades de uma história marcadas com [P] podem rodar em paralelo

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Rodar juntos todos os testes da história de usuário 1:
Tarefa: "Teste de contrato de [rota] em services/<servico>/tests/contract/test_[nome].py"
Tarefa: "Teste de integração de [jornada] em services/<servico>/tests/integration/test_[nome].py"

# Rodar juntas todas as entidades da história de usuário 1:
Tarefa: "Criar a entidade [Entidade1] em services/<servico>/src/<pacote>/domain/[entidade1].py"
Tarefa: "Criar a entidade [Entidade2] em services/<servico>/src/<pacote>/domain/[entidade2].py"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Concluir a Fase 1: Preparação
2. Concluir a Fase 2: Base (CRÍTICO, bloqueia todas as histórias)
3. Concluir a Fase 3: História de usuário 1
4. **PARAR E VALIDAR**: testar a história de usuário 1 sozinha
5. Demonstrar, se estiver pronta

### Entrega incremental

1. Preparação + Base → base pronta
2. História de usuário 1 → testar sozinha → demonstrar (MVP!)
3. História de usuário 2 → testar sozinha → demonstrar
4. História de usuário 3 → testar sozinha → demonstrar
5. Cada história acrescenta valor sem quebrar as anteriores

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Cada história de usuário deve poder ser concluída e testada sozinha
- Confirme que os testes falham antes de implementar
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Pare em qualquer ponto de verificação para validar a história sozinha
- Evite: tarefas vagas, conflitos no mesmo arquivo e dependências entre histórias que quebrem a independência
