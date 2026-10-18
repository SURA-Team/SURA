---
tipo: task
status: aprovado
identificador: TASK-DOC-034
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-16
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-DOC-034 — Elaborar o Overview de Estrutura Organizacional

## Objetivo

Criar o `README.md` do módulo de Estrutura Organizacional, que funciona como seu Overview, para que qualquer pessoa entenda o objetivo, os limites, os conceitos, as funcionalidades e as integrações do módulo sem precisar percorrer casos de uso, regras, ADRs e Tasks.

## Contexto

Categoria: documentação de Produto. Módulo: Estrutura Organizacional.

Hoje `docs/03-modulos/estrutura-organizacional/` tem casos de uso, regras de negócio e matriz de permissões, todos `em-revisao`, e uma pasta `features/` vazia, mas não tem `README.md`. A [TASK-DOC-019](../../09-tasks/documentacao/task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md) registrou que o Overview e o HLD do módulo "constituem entrega própria", e nenhuma Task assumiu essa entrega.

O módulo concentra decisões já aprovadas: o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), na revisão de 2026-10-02, atribui perfis e permissões ao módulo de Usuários e mantém neste módulo a resolução da cadeia de gestão (`managementChain`); o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), o [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) e o [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) definem seus limites com Arquivos, Usuários e Autenticação e Acessos.

A lista de funcionalidades vem do inventário produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). Por isso esta Task só começa depois que o inventário estiver aprovado.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/overview-de-estrutura-organizacional`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Criar o Overview a partir do [Template — Overview do módulo](../../../templates/overview-do-modulo.md), com todas as seções do template;
- registrar objetivo, responsabilidades e itens fora dos limites do módulo, nomeando o módulo dono de cada item excluído;
- registrar os conceitos principais, como propriedade, setor, cargo e vínculo, cada um com a fonte que o sustenta ou `PENDENTE`;
- agrupar as funcionalidades conforme o inventário da TASK-DOC-032 e citar as regras e os casos de uso por identificador;
- listar as Feature Specs previstas pelo inventário para o módulo;
- listar as integrações com Usuários, Arquivos e Autenticação e Acessos, com a situação de cada contrato;
- levar para a seção de pendências os conflitos e as pendências do inventário que afetam o módulo.

## O que não deve ser feito (fora do escopo)

- Criar o HLD do módulo;
- criar ou alterar requisitos funcionais, regras de negócio, casos de uso ou matriz de permissões;
- escrever Feature Specs, que dependem de Tasks próprias listadas no inventário;
- alterar o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), tratado na [TASK-DOC-022](../../09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md);
- resolver os conflitos registrados no inventário, como os múltiplos vínculos e o gestor derivado ou o uso dos termos "cargo" e `role`;
- alterar Tasks aprovadas ou o [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md).

## Regras e referências

- Inventário de funcionalidades da TASK-DOC-032, em `docs/01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md` depois da promoção;
- [Template — Overview do módulo](../../../templates/overview-do-modulo.md);
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md), como exemplo de Overview aprovado;
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md), [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) e [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md);
- ADR-007, [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), ADR-015, ADR-016, ADR-017, ADR-018 e ADR-020;
- Tasks do módulo: `TASK-ORG-001` a `TASK-ORG-006`; a `TASK-ORG-007` está obsoleta e foi substituída pela [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md);
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), seções 2 e 7.

## Dependências

Bloqueada por: [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), com o inventário aprovado e promovido.

Desbloqueia: nenhuma Task existente.

## Entregáveis

Overview em `rascunhos/03-modulos/estrutura-organizacional/README.md`, com destino em `docs/03-modulos/estrutura-organizacional/README.md`, e a linha desta Task atualizada no índice das [Tasks do SURA](../../09-tasks/README.md).

## Critérios de aceite

- [x] O Overview tem as seções do Template — Overview do módulo, na mesma ordem.
- [x] O bloco de propriedades tem `tipo: overview`, `modulo: estrutura-organizacional`, `area: produto`, as tags correspondentes e `aliases` cujo primeiro valor é igual ao título H1.
- [x] Toda funcionalidade do inventário com módulo dono Estrutura Organizacional e recorte `entrega de 23/10` ou `posterior` aparece na seção de funcionalidades; nenhuma com recorte `fora do produto` aparece.
- [x] Perfis e permissões aparecem fora dos limites, como responsabilidade do módulo de Usuários, com citação do ADR-007.
- [x] A resolução da cadeia de gestão (managementChain) aparece como responsabilidade do módulo, com citação do ADR-007.
- [x] Cada item de "Fora dos limites do módulo" nomeia o módulo dono, coerente com o ADR-007, o ADR-015, o ADR-016 e o ADR-020.
- [x] Cada conceito principal cita um identificador de fonte ou está marcado como `PENDENTE`.
- [x] Toda afirmação apoiada apenas em fonte `em-revisao` informa esse status.
- [x] A tabela de Feature Specs lista as previstas pelo inventário para o módulo, com identificador e título; enquanto o arquivo não existir, a linha não tem link.
- [x] A seção de integrações lista Usuários, Arquivos e Autenticação e Acessos, cada um com a situação do contrato e o identificador da Task que o trata.
- [x] Os conflitos do inventário que envolvem o módulo aparecem como `PENDENTE`, com o identificador da fonte.
- [x] O Overview não tem link para `docs/00-governanca/areas/` nem rodapé de área ou módulo.
- [x] Todos os links relativos do Overview apontam para arquivos existentes.
- [x] Nenhum documento fora de `rascunhos/`, do caminho de destino do Overview e do índice das Tasks foi alterado.

## Pendências

> **PENDENTE:** o [Template — Overview do módulo](../../../templates/overview-do-modulo.md) indica `status: em-revisao` para o Overview, enquanto o [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md) prevê criação com `status: aprovado` e promoção com `status: aprovado`. Esta Task segue o fluxo; o template precisa ser conciliado em Task própria.
