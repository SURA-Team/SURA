---
tipo: task
status: aprovado
identificador: TASK-DOC-036
execucao: concluida
modulo: arquivos
area: documentacao
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/arquivos
  - execucao/concluida
---

# TASK-DOC-036 — Elaborar o Overview de Arquivos

## Objetivo

Criar o `README.md` do módulo de Arquivos, que funciona como seu Overview, para que qualquer pessoa entenda o objetivo, os limites, os conceitos, as funcionalidades e as integrações do módulo antes de ler ADRs, contratos e Tasks.

## Contexto

Categoria: documentação de Produto. Módulo: Arquivos.

Hoje `docs/03-modulos/arquivos/` tem apenas a pasta `features/`, vazia. O módulo não tem Overview, HLD, requisitos nem regras de negócio. A [TASK-ARQ-001](../../09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) registra essa ausência como pendência, e a [TASK-DOC-033](../../09-tasks/documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md) deixa o Overview e o HLD fora do escopo. Nenhuma Task assumiu essa entrega.

As decisões aprovadas sobre o módulo estão em três ADRs:

- o [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) mantém metadados, vínculos e permissões no banco do Serviço de Arquivos e o conteúdo em buckets privados;
- o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) define o envio em duas etapas e o vínculo por `fileId`;
- o [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) define a quarentena e as etapas de verificação.

O item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md) mantém em aberto a definição de tipos, tamanhos e retenção para usos de arquivo além de fotos, "até existir documentação própria do módulo de Arquivos".

A lista de funcionalidades vem do inventário produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). Por isso esta Task só começa depois que o inventário estiver aprovado.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/overview-de-arquivos`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Criar o Overview a partir do [Template — Overview do módulo](../../../templates/overview-do-modulo.md), com todas as seções do template;
- registrar objetivo, responsabilidades e itens fora dos limites do módulo, nomeando o módulo dono de cada item excluído;
- registrar os conceitos principais, como arquivo, `fileId`, URL assinada, vínculo e quarentena, cada um com a fonte que o sustenta ou `PENDENTE`;
- agrupar as funcionalidades conforme o inventário da TASK-DOC-032;
- listar as Feature Specs previstas pelo inventário para o módulo;
- listar as integrações com Estrutura Organizacional, Usuários, o armazenamento de objetos e o serviço de varredura antimalware, com a situação de cada uma;
- registrar o item `INV-001` como pendência do Overview, sem decidir tipos, tamanhos ou retenção;
- levar para a seção de pendências os conflitos e as pendências do inventário que afetam o módulo.

## O que não deve ser feito (fora do escopo)

- Criar o HLD do módulo;
- criar requisitos funcionais ou regras de negócio do módulo;
- escrever Feature Specs, que dependem de Tasks próprias listadas no inventário;
- escrever o contrato OpenAPI do Serviço de Arquivos, tratado na TASK-DOC-033;
- definir tipos, tamanhos e retenção para usos de arquivo além de fotos;
- escolher o serviço de varredura antimalware, tratado na [TASK-INFRA-006](../../09-tasks/infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md);
- alterar Tasks aprovadas ou o Inventário de anotações da TASK-DOC-027.

## Regras e referências

- Inventário de funcionalidades da TASK-DOC-032, em `docs/01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md` depois da promoção;
- [Template — Overview do módulo](../../../templates/overview-do-modulo.md);
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md), como exemplo de Overview aprovado;
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md);
- ADR-003, ADR-015 e ADR-023;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3 e 9.4 (status: em revisão);
- Tasks relacionadas: `TASK-ARQ-001`, [TASK-ARQ-002](../../09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md), `TASK-DOC-033`, [TASK-ORG-001](../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md), `TASK-INFRA-006` e [TASK-INFRA-010](../../09-tasks/infraestrutura/task-infra-010-provisionar-buckets-de-arquivos.md);
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), seções 2 e 7.

## Dependências

Bloqueada por: [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), com o inventário aprovado e promovido.

Desbloqueia: nenhuma Task existente.

## Entregáveis

Overview em `rascunhos/03-modulos/arquivos/README.md`, com destino em `docs/03-modulos/arquivos/README.md`, e a linha desta Task atualizada no índice das [Tasks do SURA](../../09-tasks/README.md).

## Critérios de aceite

- [x] O Overview tem as seções do Template — Overview do módulo, na mesma ordem.
- [x] O bloco de propriedades tem `tipo: overview`, `modulo: arquivos`, `area: produto`, as tags correspondentes e `aliases` cujo primeiro valor é igual ao título H1.
- [x] Toda funcionalidade do inventário com módulo dono Arquivos e recorte `entrega de 23/10` ou `posterior` aparece na seção de funcionalidades; nenhuma com recorte `fora do produto` aparece.
- [x] A guarda de metadados, vínculos e permissões dos arquivos aparece como responsabilidade do módulo, com citação do ADR-003.
- [x] O envio em duas etapas e a quarentena aparecem nas funcionalidades, com citação do ADR-015 e do ADR-023.
- [x] Os dados da entidade que usa o arquivo, como a propriedade que recebe a foto, aparecem fora dos limites, nomeando o módulo dono.
- [x] Cada conceito principal cita um identificador de fonte ou está marcado como `PENDENTE`.
- [x] Toda afirmação apoiada apenas em fonte `em-revisao` informa esse status.
- [x] A tabela de Feature Specs lista as previstas pelo inventário para o módulo, com identificador e título; enquanto o arquivo não existir, a linha não tem link.
- [x] A seção de integrações lista Estrutura Organizacional, Usuários, o armazenamento de objetos e o serviço de varredura antimalware, cada um com a situação e o identificador da Task que o trata.
- [x] O item `INV-001` aparece como `PENDENTE`, com o identificador citado.
- [x] O Overview não tem link para `docs/00-governanca/areas/` nem rodapé de área ou módulo.
- [x] Todos os links relativos do Overview apontam para arquivos existentes.
- [x] Nenhum documento fora de `rascunhos/`, do caminho de destino do Overview e do índice das Tasks foi alterado.

## Pendências

> **PENDENTE:** o [Template — Overview do módulo](../../../templates/overview-do-modulo.md) indica `status: em-revisao` para o Overview, enquanto o [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md) prevê criação com `status: rascunho` e promoção com `status: aprovado`. Esta Task segue o fluxo; o template precisa ser conciliado em Task própria.

> **PENDENTE:** o Mapa do Módulo coloca Arquivos dentro da área de Produto Gestão de Cadastros, Acessos e Arquivos, enquanto o ADR-003 trata o armazenamento de arquivos como decisão de todo o SURA, sem módulo. Confirmar com Produto se o Overview descreve o Serviço de Arquivos como serviço compartilhado do SURA ou apenas como parte dessa área.
