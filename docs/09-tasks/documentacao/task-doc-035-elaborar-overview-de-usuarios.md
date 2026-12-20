---
tipo: task
status: aprovado
identificador: TASK-DOC-035
execucao: concluida
modulo: usuarios
area: documentacao
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - execucao/concluida
---

# TASK-DOC-035 — Elaborar o Overview de Usuários

## Objetivo

Criar o `README.md` do módulo de Usuários, que funciona como seu Overview, para que qualquer pessoa entenda o objetivo, os limites, os conceitos, as funcionalidades e as integrações do módulo antes de ler ADRs, contratos e Tasks.

## Contexto

Categoria: documentação de Produto. Módulo: Usuários.

Hoje `docs/03-modulos/usuarios/` tem apenas a pasta `features/`, vazia. O módulo não tem Overview, HLD, requisitos nem regras de negócio. A [TASK-USER-001](../../09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) e a [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) deixam o Overview e o HLD do módulo fora do escopo, e nenhuma Task assumiu essa entrega.

As responsabilidades do módulo já aprovadas estão em dois ADRs:

- o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) atribui ao Serviço de Usuários a movimentação e a inativação de colaboradores, e permite a Estrutura Organizacional apenas consultar vínculos e contagens;
- o [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) atribui ao Serviço de Usuários o e-mail e a situação do usuário, e mantém a credencial na Auth API.

A lista de funcionalidades vem do inventário produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). Por isso esta Task só começa depois que o inventário estiver aprovado.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/overview-de-usuarios`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Criar o Overview a partir do [Template — Overview do módulo](../../../templates/overview-do-modulo.md), com todas as seções do template;
- registrar objetivo, responsabilidades e itens fora dos limites do módulo, nomeando o módulo dono de cada item excluído;
- registrar os conceitos principais, como usuário, colaborador, situação, vínculo, perfil e permissão, cada um com a fonte que o sustenta ou `PENDENTE`;
- agrupar as funcionalidades conforme o inventário da TASK-DOC-032, incluindo as etapas de Gestão de Usuários que o inventário classificar e o braço de Perfis e Permissões;
- listar as Feature Specs previstas pelo inventário para o módulo;
- listar as integrações com Autenticação e Acessos, Estrutura Organizacional e Arquivos, com a situação de cada contrato;
- levar para a seção de pendências os conflitos e as pendências do inventário que afetam o módulo.

## O que não deve ser feito (fora do escopo)

- Criar o HLD do módulo;
- criar requisitos funcionais ou regras de negócio do módulo;
- escrever Feature Specs, que dependem de Tasks próprias listadas no inventário;
- escrever o contrato OpenAPI do Serviço de Usuários, tratado na TASK-DOC-030;
- definir as etapas de pré-cadastro, aprovação pelo RH e cadastro efetivo além do que o inventário registrar (referência histórica: essas etapas foram substituídas pelo cadastro por convite da [TASK-DOC-041](task-doc-041-atualizar-acervo-para-cadastro-por-convite.md));
- alterar Tasks aprovadas ou o [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md).

## Regras e referências

- Inventário de funcionalidades da TASK-DOC-032, em `docs/01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md` depois da promoção;
- [Template — Overview do módulo](../../../templates/overview-do-modulo.md);
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md), como exemplo de Overview aprovado;
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md);
- ADR-016, ADR-025, [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), cujas revisões de 2026-10-02 atribuem ao módulo o braço de Perfis e Permissões;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7 e 8 (status: em revisão);
- Tasks relacionadas: `TASK-USER-001`, [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), [TASK-USER-003](../../09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), `TASK-DOC-030`, [TASK-AUTH-029](../../09-tasks/backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md), [TASK-AUTH-030](../../09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md) e [TASK-ORG-005](../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md);
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), seções 2 e 7.

## Dependências

Bloqueada por: [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), com o inventário aprovado e promovido.

Desbloqueia: nenhuma Task existente.

## Entregáveis

Overview em `rascunhos/03-modulos/usuarios/README.md`, com destino em `docs/03-modulos/usuarios/README.md`, e a linha desta Task atualizada no índice das [Tasks do SURA](../../09-tasks/README.md).

## Critérios de aceite

- [x] O Overview tem as seções do Template — Overview do módulo, na mesma ordem.
- [x] O bloco de propriedades tem `tipo: overview`, `modulo: usuarios`, `area: produto`, as tags correspondentes e `aliases` cujo primeiro valor é igual ao título H1.
- [x] Toda funcionalidade do inventário com módulo dono Usuários e recorte `entrega de 23/10` ou `posterior` aparece na seção de funcionalidades; nenhuma com recorte `fora do produto` aparece.
- [x] A movimentação e a inativação de colaboradores aparecem como responsabilidade do módulo, com citação do ADR-016.
- [x] O e-mail e a situação do usuário aparecem como dados do módulo, e a credencial aparece fora dos limites, como responsabilidade de Autenticação e Acessos, com citação do ADR-025.
- [x] Perfis, vínculos entre perfil e permissão e vínculos entre usuário e perfil aparecem como responsabilidade do módulo, no braço de Perfis e Permissões, com citação do ADR-007.
- [x] A definição das permissões aparece fora dos limites, como responsabilidade de cada serviço que as registra, com citação do ADR-007.
- [x] Cada conceito principal cita um identificador de fonte ou está marcado como `PENDENTE`.
- [x] Toda afirmação apoiada apenas em fonte `em-revisao` informa esse status.
- [x] A tabela de Feature Specs lista as previstas pelo inventário para o módulo, com identificador e título; enquanto o arquivo não existir, a linha não tem link.
- [x] A seção de integrações lista Autenticação e Acessos, Estrutura Organizacional e Arquivos, cada um com a situação do contrato e o identificador da Task que o trata.
- [x] As pendências do inventário sobre as etapas de Gestão de Usuários aparecem como `PENDENTE`, quando não tiverem sido decididas.
- [x] O Overview não tem link para `docs/00-governanca/areas/` nem rodapé de área ou módulo.
- [x] Todos os links relativos do Overview apontam para arquivos existentes.
- [x] Nenhum documento fora de `rascunhos/`, do caminho de destino do Overview e do índice das Tasks foi alterado.

## Pendências

> **PENDENTE:** o [Template — Overview do módulo](../../../templates/overview-do-modulo.md) indica `status: em-revisao` para o Overview, enquanto o [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md) prevê criação com `status: rascunho` e promoção com `status: aprovado`. Esta Task segue o fluxo; o template precisa ser conciliado em Task própria.

> **PENDENTE:** o [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) registra a integração com o módulo de Usuários como "contrato ainda não documentado". Depois da promoção deste Overview, a referência pode ser atualizada em Task própria.
