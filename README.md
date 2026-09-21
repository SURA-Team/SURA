# SURA — Documentação

Repositório oficial das documentações técnicas e funcionais do **SURA — Sistema Unificado Rede Andrade**.

Este repositório concentra as informações necessárias para planejar, desenvolver, integrar, testar, operar e evoluir o sistema. A documentação deve ser objetiva, rastreável e simples de consultar, inclusive por desenvolvedores Júnior.

## Como utilizar este repositório

Comece pelo documento correspondente ao nível de informação necessário:

1. Consulte o **HLD geral** para compreender a arquitetura do SURA.
2. Acesse o **Overview do módulo** para entender seu objetivo, entidades e funcionalidades.
3. Leia a **Feature Spec** para conhecer o comportamento da funcionalidade.
4. Use a **Task** como referência direta para o desenvolvimento.
5. Consulte regras de negócio, contratos de API, ADRs e materiais de design somente quando precisar aprofundar uma decisão.

Princípio de leitura:

> Um desenvolvedor deve compreender aproximadamente 80% do que precisa executar apenas lendo a Task. Os demais documentos servem como referências de aprofundamento.

## Estrutura do repositório

```text
.
├── README.md
├── AGENTS.md
├── CLAUDE.md
├── docs/
│   ├── 00-governanca/
│   │   ├── guia-para-agentes-de-ia.md
│   │   ├── glossario.md
│   │   └── convencoes-documentais.md
│   ├── 01-produto/
│   │   ├── visao-geral-do-sura.md
│   │   ├── escopo-do-projeto.md
│   │   └── brd.md
│   ├── 02-arquitetura/
│   │   ├── hld/
│   │   ├── adrs/
│   │   ├── diagramas/
│   │   └── requisitos-nao-funcionais/
│   ├── 03-modulos/
│   │   ├── autenticacao-e-acessos/
│   │   ├── estrutura-organizacional/
│   │   ├── usuarios/
│   │   ├── arquivos/
│   │   ├── chat/
│   │   └── gerenciamento-de-tarefas/
│   ├── 04-contratos/
│   │   ├── openapi/
│   │   ├── websocket/
│   │   └── eventos/
│   ├── 05-experiencia-do-usuario/
│   │   ├── sitemap/
│   │   ├── userflows/
│   │   ├── wireframes/
│   │   └── design-system/
│   ├── 06-processos/
│   │   ├── bpmn/
│   │   └── fluxos-operacionais/
│   ├── 07-qualidade/
│   │   ├── testes-unitarios/
│   │   ├── testes-de-integracao/
│   │   └── testes-de-aceite/
│   └── 08-operacao/
│       ├── ambientes/
│       ├── ci-cd/
│       ├── deploy/
│       ├── monitoramento/
│       ├── observabilidade/
│       └── runbooks/
├── templates/
└── assets/
    ├── imagens/
    ├── diagramas/
    └── anexos/
```

As pastas devem ser criadas conforme a necessidade. Evite manter diretórios vazios apenas para reproduzir toda a estrutura planejada.

## Hierarquia documental

```text
HLD
└── Overview do módulo
    └── Feature Spec
        └── Task
            └── Desenvolvimento
```

Regras de negócio, requisitos funcionais, OpenAPI, ADRs, testes e materiais de design funcionam como referências laterais dessa hierarquia.

## Organização dos módulos

Cada módulo deve seguir, quando aplicável, a estrutura abaixo:

```text
docs/03-modulos/<modulo>/
├── README.md
├── hld-do-modulo.md
├── requisitos-funcionais.md
├── regras-de-negocio.md
├── features/
└── tasks/
    ├── backend/
    ├── frontend/
    ├── testes/
    └── infraestrutura/
```

O `README.md` do módulo funciona como seu Overview e deve oferecer uma visão rápida do objetivo, entidades, relações, funcionalidades e documentos relacionados.

## Tipos de documento

| Documento | Finalidade | Local principal |
|---|---|---|
| HLD geral | Apresentar a arquitetura de alto nível do SURA | `docs/02-arquitetura/hld/` |
| ADR | Registrar uma decisão arquitetural relevante | `docs/02-arquitetura/adrs/` |
| Overview do módulo | Resumir objetivo, entidades, relações e funcionalidades | `docs/03-modulos/<modulo>/README.md` |
| HLD do módulo | Apresentar a arquitetura de alto nível do módulo | `docs/03-modulos/<modulo>/` |
| Requisitos funcionais | Registrar capacidades rastreáveis do sistema | Dentro do módulo correspondente |
| Regras de negócio | Registrar regras pequenas, independentes e identificáveis | Dentro do módulo correspondente |
| Feature Spec | Definir o comportamento de uma funcionalidade | `docs/03-modulos/<modulo>/features/` |
| Task | Orientar uma implementação executável | `docs/03-modulos/<modulo>/tasks/` |
| OpenAPI | Definir o contrato de integração HTTP | `docs/04-contratos/openapi/` |
| Contrato WebSocket | Definir eventos e mensagens em tempo real | `docs/04-contratos/websocket/` |
| UX e design | Registrar sitemap, fluxos, wireframes e componentes | `docs/05-experiencia-do-usuario/` |
| Testes | Registrar estratégias, cenários e rastreabilidade | `docs/07-qualidade/` |
| Operação | Documentar ambientes, entrega, monitoramento e suporte | `docs/08-operacao/` |

## Convenções de escrita

- Utilize português do Brasil.
- Prefira títulos, listas, tabelas e parágrafos curtos.
- Explique siglas na primeira ocorrência.
- Utilize linguagem objetiva e evite formalidade sem finalidade prática.
- Não repita regras completas em vários documentos; referencie seus identificadores.
- Utilize links relativos para conectar documentos do próprio repositório.
- Não misture decisões arquiteturais, comportamento funcional e instruções de implementação no mesmo documento.
- Quando uma informação ainda não estiver decidida, registre-a como `PENDENTE` e indique o responsável ou decisão necessária quando essa informação estiver disponível.

### Tamanho recomendado

- Documentos operacionais e de desenvolvimento: entre 1 e 5 páginas.
- Documentos estruturais ou arquiteturais: até 10 páginas.
- Se um documento ultrapassar esses limites, verifique se há responsabilidades diferentes que possam ser separadas.

### Identificadores

Utilize identificadores estáveis e sequenciais:

```text
RF-AUTH-01
RN-AUTH-01
FEAT-AUTH-001
TASK-AUTH-001
ADR-001
```

Não reutilize o identificador de um item removido. Quando necessário, marque o item como descontinuado e preserve seu histórico no Git.

### Nomes de arquivos

Utilize letras minúsculas, sem acentos e separadas por hífen:

```text
recuperacao-de-senha.md
cadastro-de-propriedade.md
estrategia-de-testes.md
ADR-001-api-gateway-central.md
```

ADRs mantêm o prefixo em maiúsculas para facilitar sua identificação.

## Fluxo para criação ou alteração

1. Identifique o tipo e o objetivo do documento.
2. Confirme que o conteúdo pertence ao local escolhido.
3. Pesquise documentos relacionados para evitar duplicação ou contradição.
4. Utilize o template correspondente, quando existir.
5. Preserve identificadores, termos e links existentes.
6. Inclua critérios de aceite objetivos quando o documento representar uma feature ou task.
7. Revise links relativos, referências e pendências antes do pull request.

## Critérios de aceite

Critérios de aceite devem ser escritos como checklist, ser verificáveis e permanecer diretamente relacionados ao escopo.

Exemplo:

```markdown
## Critérios de aceite

- [ ] O endpoint retorna HTTP 200 quando as credenciais são válidas.
- [ ] O endpoint retorna HTTP 401 quando as credenciais são inválidas.
- [ ] A tentativa de autenticação é registrada na auditoria.
```

Evite critérios subjetivos como “funcionar corretamente”, “estar bem documentado” ou “possuir boa performance” sem uma medida verificável.

## Uso de inteligência artificial

O repositório está preparado para uso com **Codex** e **Claude**:

- O Codex deve ler `AGENTS.md`.
- O Claude deve ler `CLAUDE.md`.
- Ambos devem seguir `docs/00-governanca/guia-para-agentes-de-ia.md` como referência compartilhada.

As respostas de IA devem ser revisadas por uma pessoa responsável antes da aprovação. Decisões não confirmadas não devem ser apresentadas como definições oficiais do projeto.

## Pull requests

Cada pull request deve, preferencialmente:

- tratar um único objetivo documental;
- explicar quais documentos foram criados ou alterados;
- informar requisitos, regras, features, tasks ou ADRs afetados;
- indicar decisões pendentes;
- evitar alterações de formatação sem relação com o objetivo principal.

## Responsabilidade

A documentação é parte do produto. Quem altera uma funcionalidade também deve avaliar os impactos sobre requisitos, regras de negócio, contratos, testes, ADRs e documentos operacionais relacionados.
