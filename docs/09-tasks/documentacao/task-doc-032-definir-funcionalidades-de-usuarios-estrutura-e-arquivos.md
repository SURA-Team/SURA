---
tipo: task
status: aprovado
identificador: TASK-DOC-032
execucao: concluida
modulo:
  - usuarios
  - estrutura-organizacional
  - arquivos
area: documentacao
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - modulo/arquivos
  - execucao/concluida
---

# TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca

## Objetivo

Produzir o inventário das funcionalidades dos módulos de Usuários, Estrutura Organizacional e Arquivos. O inventário deve tratar a busca como capacidade transversal aos três módulos, classificar cada funcionalidade quanto ao recorte de entrega e à cobertura documental, e listar as Feature Specs que precisam ser criadas.

## Contexto

Categoria: documentação de Produto. Módulos: Usuários, Estrutura Organizacional e Arquivos, que compõem a área de Produto Gestão de Cadastros, Acessos e Arquivos.

As Tasks aprovadas desses módulos (`TASK-ORG-001` a `TASK-ORG-007`, `TASK-USER-001`, `TASK-ARQ-001` e `TASK-ARQ-002`) decorrem de ADRs e tratam de decisões pontuais de arquitetura. Nenhuma delas parte de uma definição de quais funcionalidades cada módulo oferece. Hoje:

- o módulo de Usuários não tem Overview, Feature Spec nem requisitos em `docs/03-modulos/usuarios/`. A única Task do módulo, a `TASK-USER-001`, expõe uma consulta e deixa fora do escopo as demais operações;
- o módulo de Arquivos não tem documentação própria. O item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md) mantém em aberto a definição de tipos, tamanhos e retenção para usos de arquivo além de fotos;
- Estrutura Organizacional tem casos de uso, regras de negócio e matriz de permissões, todos `em-revisao`, mas nenhuma Feature Spec;
- a busca não tem Task nem Feature Spec. Ela aparece de forma isolada, como a busca por trecho do nome na [TASK-ORG-004](../../09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md) e o parâmetro `search` do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml). O [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) prevê a área Consultas, com consultas por entidade e filtros avançados.

O solicitante, Eduardo Kipper, informou em 2026-10-02 o prazo de 23/10/2026 para a entrega de Estrutura Organizacional, Arquivos, Gestão de Usuários e Buscas. Esta Task define o que compõe essa entrega. Ela não redefine o prazo.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/funcionalidades-de-cadastros-acessos-e-arquivos`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Levantar as funcionalidades de Usuários, Estrutura Organizacional, Perfis e Permissões, Arquivos e Consultas a partir das fontes listadas em "Regras e referências";
- atribuir cada funcionalidade ao módulo dono, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e o [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- classificar cada funcionalidade quanto ao recorte, como `entrega de 23/10`, `posterior` ou `fora do produto`, e quanto à cobertura, como `coberta por Task existente`, `precisa de Feature Spec` ou `depende de decisão`;
- para a busca, registrar em cada módulo:
  - as entidades pesquisáveis;
  - os campos de busca;
  - os filtros;
  - a ordenação;
  - a paginação;
  - a permissão e o escopo que limitam o resultado;
- registrar se a busca é feita por módulo ou se existe uma consulta global entre módulos;
- registrar os conflitos entre o Mapa do Módulo e as decisões vigentes;
- listar as Feature Specs a criar para as funcionalidades do recorte que ainda não têm cobertura, com identificador proposto, título e módulo.

## O que não deve ser feito (fora do escopo)

- Escrever as Feature Specs, que serão Tasks próprias depois deste inventário;
- escrever ou alterar contratos OpenAPI, que estão nas [TASK-DOC-022](../../09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md), [TASK-DOC-033](task-doc-033-elaborar-contrato-openapi-de-arquivos.md), [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md);
- criar Overview ou HLD dos módulos de Usuários e de Arquivos;
- decidir arquitetura de busca, como índice compartilhado ou mecanismo de pesquisa. Se for necessária, a decisão vira ADR próprio;
- alterar Tasks já aprovadas.

## Regras e referências

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), em especial as seções 6.4 (Consultas), 11 e 13 (status: em revisão; usar somente como contexto não validado);
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (status: em revisão);
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), seção 23 (status: em revisão);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [Fluxos principais do usuário de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md);
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md), quanto aos módulos e ao recorte de 2026;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), que limita uma busca global entre bancos;
- ADR-007, ADR-015, ADR-016, [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) e [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- Tasks existentes dos módulos: `TASK-ORG-001` a `TASK-ORG-007`, `TASK-USER-001`, `TASK-ARQ-001` e `TASK-ARQ-002`.

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia: as Tasks de Feature Spec que o inventário listar, e a criação de Tasks de busca para cada módulo.

## Entregáveis

Inventário de funcionalidades em `rascunhos/01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md`, com destino em `docs/01-produto/visao-e-estrategia/`. O inventário contém:

1. uma tabela por módulo com:
   - funcionalidade;
   - módulo dono;
   - fonte;
   - recorte;
   - cobertura;
   - Task ou Feature Spec relacionada;
2. uma seção de busca com a tabela por módulo descrita no escopo;
3. a lista de conflitos entre fontes;
4. a lista de Feature Specs a criar.

## Critérios de aceite

- [x] Toda funcionalidade da seção 13 do Mapa do Módulo para Usuários, Estrutura Organizacional, Perfis e Permissões, Arquivos e Consultas aparece no inventário ou é registrada como descartada, com o motivo.
- [x] Cada funcionalidade tem um único módulo dono, coerente com o ADR-007, o ADR-015 e o ADR-016.
- [x] Cada funcionalidade tem recorte e cobertura preenchidos com um dos valores definidos no escopo.
- [x] Cada funcionalidade com cobertura `coberta por Task existente` cita o identificador da Task.
- [x] Cada funcionalidade cita ao menos uma fonte, por link relativo e identificador quando houver.
- [x] A seção de busca preenche, para cada um dos três módulos, entidades, campos, filtros, ordenação, paginação e permissão, ou marca o item como `PENDENTE`.
- [x] A decisão entre busca por módulo e consulta global está registrada com quem decidiu e quando, ou consta como `PENDENTE`.
- [x] Os conflitos entre o Mapa do Módulo e as decisões vigentes estão listados, incluindo ao menos:
  - os múltiplos vínculos e o gestor derivado, da seção 23.4 das Regras de negócio de Estrutura Organizacional;
  - o termo "cargo" e o termo `role`, do ADR-020.
- [x] Toda funcionalidade com recorte `entrega de 23/10` e cobertura `precisa de Feature Spec` aparece na lista de Feature Specs a criar, com identificador proposto, título e módulo.
- [x] O recorte foi validado pelo solicitante, com nome e data registrados no inventário.
- [x] Nenhum documento fora de `rascunhos/` e do índice das Tasks foi alterado.

## Pendências

> **PENDENTE:** definir se a busca é feita dentro de cada módulo ou se existe uma consulta global entre módulos, como prevê a área Consultas do Mapa do Módulo. Pelo ADR-001, cada serviço tem banco próprio, e uma consulta global exigiria agregação entre serviços ou um índice compartilhado. Essa decisão é de arquitetura e, se adotada, precisa de ADR próprio.

> **PENDENTE:** definir quais etapas de Gestão de Usuários entram na entrega de 23/10. O Mapa do Módulo prevê pré-cadastro, aprovação pelo RH e cadastro efetivo, e nenhum documento aprovado detalha essas etapas.
>
> Referência histórica: essas etapas foram substituídas pelo cadastro de funcionários por convite, decidido por Eduardo Kipper em 2026-10-06 e aplicado pela [TASK-DOC-041](task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). O recorte atual está no Inventário de funcionalidades.

> **PENDENTE:** as principais fontes desta Task estão `em-revisao`. O inventário pode usá-las como contexto, mas cada funcionalidade do recorte de 23/10 precisa de validação humana antes de virar Feature Spec.
