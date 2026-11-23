---
tipo: indice
aliases:
  - SURA — Documentação
status: aprovado
area: governanca
atualizado_em: 2026-11-12
tags:
  - tipo/indice
  - status/aprovado
  - area/governanca
---

# SURA — Documentação

Acervo das documentações técnicas e funcionais do **SURA — Sistema Unificado Rede Andrade**, dentro do monorepo `SURA-Team/SURA`, conforme o [ADR-038 — Monorepo do SURA](02-arquitetura/adrs/ADR-038-monorepo-do-sura.md).

Este acervo concentra as informações necessárias para planejar, desenvolver, integrar, testar, operar e evoluir o sistema. A documentação deve ser objetiva, rastreável e simples de consultar, inclusive por desenvolvedores Júnior.

## Como utilizar este repositório

Em trabalho novo, a especificação de cada funcionalidade fica em `specs/`, na raiz do monorepo, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md). Para o que já existe, comece pelo documento correspondente ao nível de informação necessário:

1. Consulte a **Visão do Produto** para compreender o problema, os objetivos e a estratégia do SURA, quando esse documento estiver disponível.
2. Acesse o **Overview do módulo** para entender seu objetivo, entidades e funcionalidades.
3. Leia a **Feature Spec** para conhecer o comportamento e os critérios da funcionalidade.
4. Consulte o **Fluxo do Usuário** e a **Especificação de UX/UI** para compreender a experiência e os estados da interface, quando aplicáveis.
5. Use a **Task** como referência direta para o desenvolvimento.
6. Consulte requisitos funcionais, regras de negócio, Design System, guia de conteúdo, contratos de API, ADRs e resultados de validação somente quando precisar aprofundar uma decisão.

Princípio de leitura:

> Um desenvolvedor deve compreender aproximadamente 80% do que precisa executar apenas lendo a Task. Os demais documentos servem como referências de aprofundamento.

## Estrutura do repositório

```text
.
├── README.md
├── AGENTS.md
├── CLAUDE.md
├── redocly.yaml
├── docs/
│   ├── 00-governanca/
│   │   ├── guia-para-agentes-de-ia.md
│   │   ├── convencoes-do-vault-obsidian.md
│   │   ├── configuracao-do-obsidian.md
│   │   ├── guia-de-tarefas-no-suricato.md
│   │   ├── guia-de-tarefas-no-clickup.md   (obsoleto)
│   │   ├── definicoes-de-pronto-e-preparado.md
│   │   ├── fluxo-de-alteracao-do-acervo.md
│   │   ├── guia-de-execucao-de-tasks.md
│   │   └── glossario.md                  (previsto na TASK-DOC-023)
│   ├── 01-produto/
│   │   ├── visao-e-estrategia/
│   │   ├── perfis-de-usuario/
│   │   ├── jornadas-do-usuario/
│   │   ├── discovery-e-pesquisas/
│   │   ├── metricas-e-instrumentacao/
│   │   └── validacoes-de-produto/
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
│   │   ├── pesquisas/
│   │   ├── sitemap/
│   │   ├── userflows/
│   │   ├── wireframes/
│   │   ├── especificacoes/
│   │   ├── testes-de-usabilidade/
│   │   ├── conteudo-e-mensagens/
│   │   ├── design-system/
│   │   └── figma/
│   ├── 06-processos/
│   │   ├── bpmn/
│   │   └── fluxos-operacionais/
│   ├── 07-qualidade/
│   │   ├── testes-unitarios/
│   │   ├── testes-de-integracao/
│   │   └── testes-de-aceite/
│   ├── 08-operacao/
│   │   ├── ambientes/
│   │   ├── ci-cd/
│   │   ├── deploy/
│   │   ├── monitoramento/
│   │   ├── observabilidade/
│   │   └── runbooks/
│   └── 09-tasks/
│       ├── README.md
│       ├── backend/
│       ├── frontend/
│       ├── testes/
│       ├── infraestrutura/
│       ├── ux-ui/
│       └── documentacao/
├── rascunhos/                        (descontinuada)
├── templates/
└── assets/
    ├── imagens/
    ├── diagramas/
    └── anexos/
```

O `redocly.yaml` registra os contratos OpenAPI para validação, conforme as [Convenções dos contratos OpenAPI](04-contratos/openapi/README.md).

As pastas devem ser criadas conforme a necessidade. Evite manter diretórios vazios apenas para reproduzir toda a estrutura planejada.

## Acervo e elaboração

Vale como decisão o que está em `docs/` e em `specs/` na `dev` e a resposta decidida na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), citada pelo id. Documento novo ou alterado é escrito direto no caminho final em `docs/`, numa branch própria, e o PR em rascunho faz o papel de rascunho. A aprovação é o merge do PR, feito pelo autor depois de 1 aprovação de outra pessoa, conforme o [ADR-032 — Quem decide e como se aprova](02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md) e o [Fluxo de alteração do acervo](00-governanca/fluxo-de-alteracao-do-acervo.md). A pasta [`rascunhos/`](../rascunhos/README.md) foi descontinuada.

Todo documento começa com um bloco de propriedades que registra seu tipo, sua situação e sua rastreabilidade.

O vocabulário de propriedades e tags está em [Convenções do vault Obsidian](00-governanca/convencoes-do-vault-obsidian.md); o passo a passo de configuração do aplicativo está em [Configuração do Obsidian](00-governanca/configuracao-do-obsidian.md).

## Navegação por área e por módulo

Além das pastas, a documentação é agrupada pelas propriedades `area` e `modulo` e pelas tags correspondentes `area/*` e `modulo/*`. Use essas propriedades, as tags e a busca por identificadores para localizar documentos relacionados em arquitetura, contratos, experiência do usuário e tasks.

Os mapas de área e de módulo foram descontinuados. Documentos não devem criar links ou rodapés para `docs/00-governanca/areas/`, e a validação de links não deve esperar que esses arquivos existam.

## Hierarquia documental

```text
Visão do Produto
└── Overview do módulo
    └── Feature Spec
        └── Fluxo do Usuário
            └── Especificação de UX/UI
                └── Task de Desenvolvimento
```

Regras de negócio, requisitos funcionais, Design System, guia de conteúdo, OpenAPI, ADRs e resultados de validação e testes de usabilidade funcionam como referências laterais dessa hierarquia. O HLD continua sendo a referência arquitetural do sistema ou do módulo.

> **PENDENTE:** conciliar a hierarquia documental. Este README e o [Guia para agentes de IA](00-governanca/guia-para-agentes-de-ia.md) partem da Visão do Produto e incluem Fluxo do Usuário e Especificação de UX/UI; o [AGENTS.md](../AGENTS.md) parte do HLD e vai direto da Feature Spec à Task. A decisão deve ser registrada nos três documentos.

## Organização dos módulos

Cada módulo deve seguir, quando aplicável, a estrutura abaixo:

```text
docs/03-modulos/<modulo>/
├── README.md
├── hld-do-modulo.md
├── requisitos-funcionais.md
├── regras-de-negocio.md
└── features/
```

O `README.md` do módulo funciona como seu Overview e deve oferecer uma visão rápida do objetivo, entidades, relações, funcionalidades e documentos relacionados.

As Tasks do módulo não ficam dentro dele: todas as tasks do SURA são mantidas em [`docs/09-tasks/`](09-tasks/), separadas por categoria de execução. O Overview do módulo e a Feature Spec devem apontar para as tasks correspondentes por link relativo.

## Tipos de documento

| Documento | Finalidade | Local principal |
|---|---|---|
| Visão e estratégia do produto | Registrar problema, objetivos, escopo e direcionamento do produto | `docs/01-produto/visao-e-estrategia/` |
| Perfis de usuário | Registrar perfis relevantes para as decisões de produto | `docs/01-produto/perfis-de-usuario/` |
| Jornadas do usuário | Registrar a experiência ponta a ponta em relação a um objetivo | `docs/01-produto/jornadas-do-usuario/` |
| Discovery e pesquisas de produto | Registrar evidências usadas para compreender problemas e oportunidades | `docs/01-produto/discovery-e-pesquisas/` |
| Métricas e instrumentação | Registrar indicadores de sucesso e necessidades de medição do produto | `docs/01-produto/metricas-e-instrumentacao/` |
| Validações de produto | Registrar resultados de validações de hipóteses e soluções | `docs/01-produto/validacoes-de-produto/` |
| HLD geral | Apresentar a arquitetura de alto nível do SURA | `docs/02-arquitetura/hld/` |
| ADR | Registrar uma decisão arquitetural relevante | `docs/02-arquitetura/adrs/` |
| Overview do módulo | Resumir objetivo, entidades, relações e funcionalidades | `docs/03-modulos/<modulo>/README.md` |
| HLD do módulo | Apresentar a arquitetura de alto nível do módulo | `docs/03-modulos/<modulo>/` |
| Requisitos funcionais | Registrar capacidades rastreáveis do sistema | Dentro do módulo correspondente |
| Regras de negócio | Registrar regras pequenas, independentes e identificáveis | Dentro do módulo correspondente |
| Feature Spec | Definir o comportamento de uma funcionalidade | `docs/03-modulos/<modulo>/features/` |
| Task | Orientar uma implementação executável | `docs/09-tasks/<categoria>/` |
| OpenAPI | Definir o contrato de integração HTTP | `docs/04-contratos/openapi/` |
| Contrato WebSocket | Definir eventos e mensagens em tempo real | `docs/04-contratos/websocket/` |
| Pesquisa de UX | Registrar evidências sobre contexto, necessidades e usabilidade | `docs/05-experiencia-do-usuario/pesquisas/` |
| Fluxo do usuário | Registrar o fluxo principal, caminhos alternativos, decisões e bloqueios | `docs/05-experiencia-do-usuario/userflows/` |
| Wireframe | Representar estrutura e hierarquia da interface | `docs/05-experiencia-do-usuario/wireframes/` |
| Especificação de UX/UI | Registrar comportamento, estados, validações, acessibilidade e referências visuais | `docs/05-experiencia-do-usuario/especificacoes/` |
| Teste de usabilidade | Planejar ou registrar validações de usabilidade | `docs/05-experiencia-do-usuario/testes-de-usabilidade/` |
| Conteúdo e mensagens | Registrar orientações de conteúdo e mensagens da interface | `docs/05-experiencia-do-usuario/conteudo-e-mensagens/` |
| Design System | Manter a referência compartilhada de componentes e padrões | `docs/05-experiencia-do-usuario/design-system/` |
| Figma | Organizar referências e entregáveis editáveis do Figma | `docs/05-experiencia-do-usuario/figma/` |
| Task transversal de UX/UI | Orientar a preparação de documentação ou ativos compartilhados de UX/UI | `docs/09-tasks/ux-ui/` |
| Task transversal de documentação técnica | Orientar a preparação e validação de documentação técnica compartilhada | `docs/09-tasks/documentacao/` |
| Testes | Registrar estratégias, cenários e rastreabilidade | `docs/07-qualidade/` |
| Operação | Documentar ambientes, entrega, monitoramento e suporte | `docs/08-operacao/` |

## Responsabilidades de Produto e UX/UI

Produto documenta principalmente problema ou oportunidade, objetivo, usuários envolvidos, escopo, itens fora do escopo, comportamento esperado, regras relacionadas, critérios de aceite e indicadores de sucesso, quando aplicáveis. Feature Specs e requisitos funcionais não devem incluir detalhes técnicos de implementação.

UX/UI Design documenta principalmente contexto de uso, fluxo principal, caminhos alternativos, decisões e bloqueios, interações, estados da interface, validações visuais, mensagens, responsividade, acessibilidade, referências do Figma e componentes do Design System utilizados. Conforme a funcionalidade, considere os estados inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline. Propriedades visuais mantidas no Figma ou no Design System devem ser referenciadas, não reproduzidas.

Desenvolvimento registra decisões arquiteturais, contratos e requisitos técnicos nas respectivas áreas e concentra as instruções executáveis nas Tasks. Produto, UX/UI e Desenvolvimento compartilham o Overview do módulo, requisitos funcionais, regras de negócio, critérios de aceite, OpenAPI, HLD, ADRs, Design System e Tasks sem duplicar seu conteúdo.

## Rastreabilidade de uma feature

Para localizar os documentos relacionados, comece em `docs/03-modulos/<modulo>/README.md`, encontre a Feature Spec em `features/` e siga suas referências para fluxo, especificação de UX/UI e Tasks. Cada documento deve apontar, conforme aplicável, para:

- requisitos funcionais e regras de negócio por identificador, como `RF-...` e `RN-...`;
- arquivos internos, incluindo OpenAPI e Tasks, por link relativo;
- o frame, a página ou o protótipo específico do Figma por link, sem copiar suas propriedades visuais;
- ADRs por identificador e link relativo;
- componentes do Design System e orientações de conteúdo pelo nome registrado na fonte correspondente.

Mantenha na Feature Spec o problema, o objetivo, o escopo, o comportamento esperado e os critérios de aceite da funcionalidade. Crie documento separado quando a informação tiver ciclo de vida próprio, for reutilizada por várias features ou exigir detalhamento especializado, como pesquisa, jornada, fluxo, especificação de UX/UI, contrato, ADR ou relatório de validação. Documentos extensos que misturem objetivos de Produto, UX/UI, arquitetura e implementação devem ser divididos e conectados por referências.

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

Tasks seguem o padrão `TASK-<MODULO-OU-AREA>-<NNN>`: o prefixo pode ser um módulo, como `AUTH` e `ORG`, ou uma área, como `DOC`, `INFRA` e `UX`. Os prefixos em uso e a próxima numeração estão nas [Tasks do SURA](09-tasks/README.md).

Não reutilize o identificador de um item removido. Quando necessário, marque o item como descontinuado e preserve seu histórico no Git.

### Nomes de arquivos

Utilize letras minúsculas, sem acentos e separadas por hífen:

```text
recuperacao-de-senha.md
cadastro-de-propriedade.md
estrategia-de-testes.md
ADR-001-persistencia-por-microsservico.md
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

O caminho completo — branch, PR em rascunho, revisão e merge — está no [Fluxo de alteração do acervo](00-governanca/fluxo-de-alteracao-do-acervo.md). A execução de specs, Tasks em andamento e Retoques está no [Guia de execução de tasks](00-governanca/guia-de-execucao-de-tasks.md).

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
- Ambos devem seguir o [Guia para agentes de IA](00-governanca/guia-para-agentes-de-ia.md) como referência compartilhada.

As respostas de IA devem ser revisadas por uma pessoa responsável antes da aprovação. Decisões não confirmadas não devem ser apresentadas como definições oficiais do projeto.

## Pull requests

Cada pull request deve, preferencialmente:

- tratar um único objetivo documental;
- explicar quais documentos foram criados ou alterados;
- informar requisitos, regras, features, tasks ou ADRs afetados;
- indicar decisões pendentes;
- evitar alterações de formatação sem relação com o objetivo principal.

Todo pull request deve:

- ser aberto em rascunho no primeiro commit, com os documentos no caminho final em `docs/`;
- não criar arquivos em `rascunhos/`;
- quando entregar uma Task, trazer a evidência de cada critério de aceite na descrição, sem marcar os critérios no arquivo da Task;
- receber 1 aprovação de alguém que não é o autor e, depois dela, o merge do próprio autor, em até 1 dia útil, conforme o [ADR-032](02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## Responsabilidade

A documentação é parte do produto. Quem altera uma funcionalidade também deve avaliar os impactos sobre requisitos, regras de negócio, contratos, testes, ADRs e documentos operacionais relacionados.
