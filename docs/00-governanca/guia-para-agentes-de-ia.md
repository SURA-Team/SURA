---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-12-04
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia para agentes de IA

## 1. Objetivo

Este documento define como agentes de inteligência artificial devem criar, revisar e evoluir as documentações do SURA — Sistema Unificado Rede Andrade.

O objetivo é manter documentos objetivos, editáveis, rastreáveis e fáceis de consultar, evitando duplicações, decisões inventadas e documentos excessivamente extensos.

## 2. Público das documentações

Considere como público principal:

- desenvolvedores, inclusive profissionais Júnior;
- Tech Lead e responsáveis por arquitetura;
- profissionais de produto, design, qualidade e infraestrutura;
- pessoas responsáveis por homologação, operação e suporte.

Utilize linguagem técnica suficiente para orientar o trabalho, mas explique conceitos que não sejam evidentes para o público do documento.

## 3. Contexto do SURA

O SURA é um sistema interno da Rede Andrade. O contexto atualmente conhecido inclui:

- frontend em React e aplicativo em React Native;
- backend em Python;
- banco de dados PostgreSQL;
- arquitetura orientada a serviços, com definição arquitetural ainda em evolução;
- gateway de API central para acesso dos clientes;
- APIs REST para comunicação síncrona;
- WebSocket para mensagens em tempo real do Chat;
- autenticação própria baseada em JWT;
- ambientes de desenvolvimento, homologação e produção;
- hospedagem planejada em nuvem, com o provedor ainda em avaliação (ADR-044);
- exigência de auditoria e logs nos módulos;
- tratamento de dados com criticidade relacionada à LGPD;
- disponibilidade esperada de 24 horas;
- acesso pela internet mediante autenticação.

Módulos inicialmente previstos:

- Autenticação e Acessos;
- Estrutura Organizacional;
- Usuários;
- Arquivos;
- Chat;
- Gerenciamento de Tarefas.

Este contexto não autoriza o agente a completar decisões ainda não registradas. Antes de utilizar qualquer informação, confira se existe documento mais recente no repositório.

## 4. Fonte de verdade e precedência

Quando houver divergência, utilize a seguinte ordem de precedência:

1. solicitação atual e explícita do usuário;
2. decisão aprovada em ADR vigente;
3. contrato de API vigente;
4. documentação específica da feature ou módulo;
5. HLD geral;
6. este guia;
7. inferências do agente.

Inferências não podem substituir decisões do projeto. Quando fontes do mesmo nível entrarem em conflito, não escolha silenciosamente uma delas: apresente a inconsistência e indique os documentos envolvidos.

Antes de aplicar essa precedência, verifique o campo `status` do documento consultado. Só vale o que está em `docs/` na `dev` com `status: aprovado` e o que está em `specs/` na `dev`; um documento `obsoleto` não entra na precedência. Um documento antigo que ainda tenha `status: em-revisao` pode ser citado, mas sempre com a ressalva de que não foi validado.

## 5. Hierarquia documental

Utilize a seguinte hierarquia:

```text
Visão do Produto
└── Overview do módulo
    └── Feature Spec
        └── Fluxo do Usuário
            └── Especificação de UX/UI
                └── Task de Desenvolvimento
```

Regras de negócio, requisitos funcionais, Design System, guia de conteúdo, OpenAPI, ADRs e resultados de validação e testes de usabilidade são referências laterais. O HLD permanece como referência arquitetural do sistema ou do módulo.

O desenvolvedor deve compreender aproximadamente 80% do trabalho apenas pela Task. As referências devem aprofundar o assunto sem obrigá-lo a ler toda a documentação do projeto.

Essa hierarquia descreve o acervo existente. Em trabalho novo, a Feature Spec, a especificação de UX/UI da funcionalidade e a Task dão lugar ao `spec.md`, ao `plan.md` e ao `tasks.md` de `specs/`, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md) e a seção "Spec-Driven Development" do [AGENTS.md](../../AGENTS.md). Não crie Feature Spec nem Task em `docs/` para trabalho novo.

### 5.1 Responsabilidades documentais

Produto é responsável principalmente por registrar problema ou oportunidade, objetivo, usuários envolvidos, escopo, itens fora do escopo, comportamento esperado, regras relacionadas, critérios de aceite e indicadores de sucesso, quando aplicáveis. Não inclua detalhes técnicos de implementação em Feature Specs ou requisitos funcionais.

UX/UI Design é responsável principalmente por registrar contexto de uso, fluxo principal, caminhos alternativos, decisões e bloqueios, comportamento das interações, estados da interface, validações visuais, mensagens, responsividade, acessibilidade, referências do Figma e componentes do Design System utilizados. Considere, quando aplicáveis, os estados inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline. Não replique propriedades visuais que pertençam ao Figma ou ao Design System.

Desenvolvimento é responsável pelos detalhes técnicos, decisões arquiteturais, contratos e instruções executáveis. A Task deve reunir aproximadamente 80% das informações necessárias à implementação e apontar para as fontes complementares.

### 5.2 Localização e separação

- documentos de visão, estratégia, perfis, jornadas, discovery, métricas e validações de produto ficam em `docs/01-produto/`;
- Feature Specs ficam em `docs/03-modulos/<modulo>/features/`;
- fluxos, wireframes, especificações de UX/UI, pesquisas, testes de usabilidade, conteúdo, Design System e referências do Figma ficam nas categorias correspondentes de `docs/05-experiencia-do-usuario/`;
- todas as tasks ficam em `docs/09-tasks/`, separadas por categoria de execução: `backend/`, `frontend/`, `testes/`, `infraestrutura/`, `ux-ui/` e `documentacao/`. Isso vale tanto para as tasks vinculadas a uma feature quanto para as transversais de UX/UI e de documentação técnica. Consulte as [Tasks do SURA](../09-tasks/README.md) antes de criar uma;
- requisitos funcionais e regras de negócio permanecem no módulo; contratos, HLDs e ADRs permanecem em suas áreas atuais.

Mantenha na Feature Spec o contexto funcional, o escopo, o comportamento esperado e os critérios de aceite específicos da feature. Crie documento separado quando o conteúdo tiver ciclo de vida próprio, for compartilhado por várias features ou exigir aprofundamento especializado. Se uma solicitação misturar Produto, UX/UI, arquitetura e implementação ou tornar o documento excessivamente extenso, proponha a divisão e conecte os documentos por referências.

Para rastrear uma feature, comece no `README.md` do módulo, localize a Feature Spec e siga seus links para fluxo, especificação de UX/UI e Tasks. Para localizar documentos do módulo fora de `docs/03-modulos/` — ADRs, contratos, requisitos não funcionais e documentos de UX —, pesquise a propriedade `modulo`, a tag `modulo/<modulo>` e os identificadores relacionados. Referencie requisitos e regras por identificador; OpenAPI, ADRs e Tasks por identificador e link relativo; o frame, página ou protótipo específico do Figma por link; e os componentes do Design System pelo nome usado na fonte correspondente. Os mapas de área e de módulo foram descontinuados e não devem ser recriados nem usados como destinos de links.

### 5.3 Acervo, elaboração e propriedades

A aprovação é o merge do PR, conforme o [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md):

- vale como decisão o que está em `docs/` e em `specs/` na `dev` e a resposta decidida na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), citada pelo id. PR aberto e branch são propostas e não valem como fonte;
- documento novo ou alterado é escrito direto no caminho final em `docs/`, em branch própria, com PR em rascunho;
- a pasta `rascunhos/` foi descontinuada, e os campos `aprovado_por` e `aprovado_em` deixam de existir. O agente nunca os preenche;
- todo PR precisa de 1 aprovação de alguém que não seja o autor, e depois dela o autor faz o merge e resolve os conflitos, em até 1 dia útil; o PR de um ADR é revisado como qualquer outro, conferindo se a decisão contradiz outro ADR, um contrato ou uma regra vigente. O agente não faz merge.

O caminho completo está no [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md), e o ciclo das Tasks, inclusive em repositórios externos, no [Guia de execução de tasks](guia-de-execucao-de-tasks.md).

Todo documento Markdown começa com um bloco de propriedades contendo, no mínimo, `tipo`, `status`, `area`, `atualizado_em` e `tags`. As tags repetem essas propriedades em cinco famílias — `status/`, `tipo/`, `area/`, `modulo/` e `decisao/` — que agrupam os documentos para leitura e busca. O `status` é `aprovado` ou `obsoleto`; a execução das Tasks fica no Suricato.

Dois eixos classificam cada documento: a `area` diz de qual disciplina ele é, e o `modulo` diz de qual parte do produto — a sub-área. Documentos cujo nome de arquivo se repete entre módulos, como `hld-do-modulo.md` e `regras-de-negocio.md`, recebem também `aliases`. As regras de links, identificadores e âncoras estão na [seção 7 das Convenções do vault Obsidian](convencoes-do-vault-obsidian.md#7-links-e-referências). O vocabulário completo, as tags e suas cores estão em [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md), e o passo a passo de configuração está em [Configuração do Obsidian](configuracao-do-obsidian.md).

## 6. Processo obrigatório

Antes de criar ou editar um documento:

1. identifique o objetivo e o público;
2. determine o tipo documental correto;
3. localize o módulo e leia seu `README.md`, quando existir;
4. pesquise documentos, identificadores e termos relacionados;
5. verifique se existe template aplicável;
6. identifique possíveis conflitos, duplicações e impactos;
7. limite a alteração ao escopo solicitado.

Durante a edição:

1. preserve o conteúdo não solicitado;
2. mantenha títulos, identificadores, termos e links existentes;
3. escreva em português do Brasil;
4. utilize texto completo e editável;
5. prefira parágrafos curtos, listas, tabelas e checklists;
6. referencie informações existentes em vez de duplicá-las;
7. marque como `PENDENTE` aquilo que exigir decisão humana.

Antes de concluir:

1. verifique se o documento atende ao seu objetivo;
2. revise critérios de aceite e rastreabilidade;
3. verifique links relativos;
4. procure contradições introduzidas pela alteração;
5. informe resumidamente os arquivos alterados e as pendências.

## 7. Limites de tamanho

- Documentos operacionais e de desenvolvimento: preferencialmente entre 1 e 5 páginas.
- Documentos estruturais ou arquiteturais: preferencialmente até 10 páginas.

Quando o conteúdo ultrapassar esses limites, identifique se assuntos diferentes estão sendo misturados. Proponha a divisão antes de continuar. Se o usuário solicitar explicitamente a manutenção de um documento único, respeite a decisão.

## 8. Regras por tipo documental

A estrutura de cada tipo está no modelo correspondente em `templates/`. Esta seção não repete os modelos: traz só as regras de uso.

| Tipo | Modelo |
| --- | --- |
| Retoque | [`templates/retoque.md`](../../templates/retoque.md) |
| Task | [`templates/task.md`](../../templates/task.md) |
| Feature Spec | [`templates/feature-spec.md`](../../templates/feature-spec.md) |
| Regra de negócio | [`templates/regra-de-negocio.md`](../../templates/regra-de-negocio.md) |
| Requisito funcional | [`templates/requisito-funcional.md`](../../templates/requisito-funcional.md) |
| Requisito não funcional | [`templates/requisito-nao-funcional.md`](../../templates/requisito-nao-funcional.md) |
| HLD do módulo | [`templates/hld-do-modulo.md`](../../templates/hld-do-modulo.md) |
| ADR | [`templates/adr.md`](../../templates/adr.md) |
| Overview do módulo | [`templates/overview-do-modulo.md`](../../templates/overview-do-modulo.md) |

Quando o modelo e o texto desta seção divergirem, vale o modelo.

### 8.1 Task ou Especificação de Desenvolvimento

Deve ser curta, executável e suficiente para orientar a implementação. O arquivo fica no subdiretório da categoria correspondente em `docs/09-tasks/`, conforme as [Tasks do SURA](../09-tasks/README.md). Segue as [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md). Vale para as Tasks de `docs/09-tasks/` já em andamento; as não iniciadas viram specs, e trabalho novo usa o `tasks.md` da spec, conforme o ADR-039.

Inclua somente requisitos técnicos confirmados. Não transforme preferências ou sugestões em obrigações.

Tasks transversais de UX/UI podem substituir requisitos técnicos por dependências e entregáveis. Elas devem orientar a preparação dos documentos ou ativos sem antecipar decisões de Produto, conteúdo da pesquisa ou propriedades visuais ainda não confirmadas.

### 8.2 Feature Spec

Deve descrever uma funcionalidade específica sem incorporar todo o conteúdo do módulo. Em trabalho novo, o `spec.md` substitui a Feature Spec, conforme o ADR-039.

Concentre o documento no problema, objetivo, usuários, escopo, comportamento esperado, regras relacionadas, critérios de aceite e indicadores aplicáveis. Não o transforme em um documento técnico extenso: detalhes de arquitetura, contrato e implementação devem permanecer no HLD, ADR, OpenAPI ou Task correspondente.

### 8.3 Regras de negócio

Cada regra deve ser pequena, independente, verificável e identificável.

Não repita a regra completa em features e tasks. Referencie o identificador da regra, como `RN-PROP-01`, e acrescente somente o contexto necessário.

### 8.4 Requisitos funcionais

Registre capacidades do sistema sem definir detalhes desnecessários de implementação.

### 8.5 OpenAPI e contratos

O contrato deve definir claramente:

- endpoint e método;
- autenticação e autorização;
- parâmetros;
- payload de entrada;
- respostas de sucesso;
- status HTTP e erros;
- validações relevantes;
- exemplos que estejam consistentes com o schema.

Não descreva um endpoint somente em Markdown se o contrato OpenAPI correspondente puder ser atualizado. Use Markdown para contexto e comportamento que não pertençam ao schema.

### 8.6 HLD

Mantenha o HLD enxuto e concentrado em arquitetura de alto nível:

- contexto e objetivos arquiteturais;
- componentes e responsabilidades;
- integrações principais;
- dados em alto nível;
- segurança, observabilidade e disponibilidade;
- decisões e riscos relevantes;
- referências para ADRs.

Não inclua regras detalhadas de features, payloads completos ou tarefas de implementação.

### 8.7 ADR

Só as decisões de mão única viram ADR, de 1 página, conforme o [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). O ADR nasce com `decisao: aceito` no PR: quem executa a tarefa decide, e o merge, depois da revisão, é a aceitação.

### 8.8 Overview do módulo

O `README.md` de cada módulo deve apresentar rapidamente:

- objetivo;
- limites e responsabilidades;
- entidades principais;
- relações;
- funcionalidades;
- integrações;
- documentos e contratos relacionados;
- decisões e pendências relevantes.

Priorize diagramas pequenos, tabelas e links. Não replique o conteúdo integral das features.

### 8.9 Documentos de Produto

Use as categorias de `docs/01-produto/` para visão e estratégia, perfis de usuário, jornadas, discovery e pesquisas, métricas e instrumentação e validações de produto. Não crie uma segunda Feature Spec nessa área: a especificação da funcionalidade permanece no módulo correspondente.

Documentos de Produto devem registrar decisões e evidências sob a perspectiva do valor e do comportamento esperado. Regras de negócio e requisitos funcionais compartilhados devem ser referenciados por seus identificadores, sem reprodução integral.

### 8.10 Documentos de UX/UI

Use as categorias de `docs/05-experiencia-do-usuario/` para pesquisas de UX, sitemap, fluxos de usuário, wireframes, especificações de UX/UI, testes de usabilidade, conteúdo e mensagens, Design System e referências do Figma.

Fluxos de usuário registram sequência, alternativas, decisões e bloqueios. Especificações de UX/UI registram comportamento, estados, validações, responsividade, acessibilidade e as referências necessárias para implementação. O arquivo do Figma e o Design System continuam sendo as fontes das propriedades visuais; registre links específicos e nomes de componentes em vez de copiar valores.

Em trabalho novo, a UX/UI registra o comportamento das telas, os estados e os links dos frames do Figma no `spec.md` da funcionalidade, conforme o ADR-039. Esta pasta continua guardando o que é compartilhado entre funcionalidades, como o Design System e as referências do Figma. Para consultar as telas, use o MCP do Figma no Claude.

## 9. Critérios de aceite

Critérios de aceite devem:

- ser escritos em formato de checklist;
- ser objetivos e verificáveis;
- estar diretamente relacionados ao escopo;
- cobrir fluxos de sucesso e erros relevantes;
- evitar detalhes de implementação não confirmados;
- permanecer independentes de interpretação subjetiva.

Exemplo adequado:

```markdown
- [ ] Uma solicitação sem token retorna HTTP 401.
```

Exemplo inadequado:

```markdown
- [ ] A autenticação funciona corretamente.
```

## 10. Identificadores e rastreabilidade

Padrões iniciais:

| Tipo | Padrão | Exemplo |
|---|---|---|
| Requisito funcional | `RF-<MODULO>-<NN>` | `RF-AUTH-01` |
| Regra de negócio | `RN-<MODULO>-<NN>` | `RN-PROP-01` |
| Feature | `FEAT-<MODULO>-<NNN>` | `FEAT-AUTH-001` |
| Task | `TASK-<MODULO-OU-AREA>-<NNN>` | `TASK-USER-001`, `TASK-UX-001` |
| ADR | `ADR-<NNN>` | `ADR-001` |

Antes de gerar um identificador:

1. pesquise ocorrências do prefixo no repositório;
2. identifique a maior sequência válida;
3. não reutilize números removidos;
4. preserve identificadores durante renomeações editoriais.

## 11. Informações pendentes

Não invente uma solução para preencher lacunas. Use o padrão:

```markdown
> **PENDENTE:** definir a estratégia de isolamento dos ambientes na nuvem.
```

Quando possível, informe o impacto da pendência e quem decide, conforme o [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). A decisão pendente não vira tarefa com pontos nem ADR `Proposto`: peça à pessoa que a registre na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), com título, contexto e perguntas redigidos pelo agente.

## 12. Alterações incrementais

Quando o usuário solicitar uma mudança localizada:

- altere somente a seção ou informação solicitada;
- preserve o restante do documento;
- atualize referências diretamente afetadas;
- não reescreva o arquivo inteiro apenas por preferência de estilo;
- não remova informações aparentemente antigas sem confirmar se foram substituídas.

Se a mudança produzir inconsistência em outro documento, informe o impacto e proponha a atualização relacionada. Não amplie automaticamente o escopo quando a atualização adicional exigir uma decisão.

## 13. Proibições

O agente não deve:

- apresentar suposições como decisões aprovadas;
- criar endpoints, regras, requisitos, usuários, métricas, decisões ou prazos sem fonte;
- duplicar a mesma regra em documentos diferentes;
- duplicar informações entre documentos de Produto, UX/UI e Desenvolvimento;
- incluir detalhes de implementação em requisitos funcionais ou Feature Specs;
- reproduzir nas especificações de UX/UI as propriedades visuais mantidas no Figma ou no Design System;
- misturar HLD, Feature Spec e Task em um único documento sem solicitação explícita;
- alterar identificadores existentes por preferência estética;
- renomear, mover ou excluir arquivos sem necessidade confirmada;
- criar documentos extensos apenas para parecerem completos;
- ocultar conflitos ou pendências encontrados;
- alterar documentos não relacionados para uniformizar escrita.

## 14. Resposta esperada do agente

Ao concluir uma alteração no repositório, apresente de forma breve:

- resultado produzido;
- arquivos criados ou alterados;
- validações realizadas;
- pendências ou conflitos que ainda dependem de decisão.

Não substitua a documentação solicitada por uma explicação sobre como ela deveria ser escrita. Quando o usuário pedir a criação do documento, gere o conteúdo propriamente dito.
