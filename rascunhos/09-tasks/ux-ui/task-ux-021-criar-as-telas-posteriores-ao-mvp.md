---
tipo: task
status: rascunho
identificador: TASK-UX-021
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: ux-ui
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
  - execucao/concluida
---

# TASK-UX-021 — Criar as telas posteriores ao MVP

## Objetivo

Desenhar no Figma as telas das funcionalidades com recorte `posterior` ao MVP — perfis e permissões, organização de arquivos, históricos e os complementos de Estrutura e de Usuários —, para que as Tasks de especificação e de frontend dessas funcionalidades tenham frames como referência quando entrarem no planejamento.

## Contexto

Categoria: UX/UI. Módulos: Estrutura Organizacional, Usuários e Arquivos.

As Feature Specs marcam parte das funcionalidades como `posterior` ao MVP, e as Tasks de frontend do MVP as deixaram fora do escopo. Esta Task registra as telas dessas funcionalidades, desenhadas por Bianca Volpato no arquivo WIREFRAME do Figma, na página [PÓS-MVP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2572-4590), organizada por seção:

| Seção | Frames | Feature Specs |
| --- | --- | --- |
| [Perfis e permissões](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2572-4591) | PERF 00 a 05.3 e USR 09 a 09.7 | [FEAT-USER-009](../../../docs/03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md), [FEAT-USER-010](../../../docs/03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) e [FEAT-USER-011](../../../docs/03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md) |
| [Arquivos — pós-MVP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2572-4592) | ARQ 04 a 10.9 | [FEAT-ARQ-003](../../../docs/03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md), [FEAT-ARQ-004](../../../docs/03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) e [FEAT-ARQ-005](../../../docs/03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md) |
| [Históricos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2572-4593) | HIST 01.0 a 07.5 | [FEAT-ORG-006](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md), [FEAT-USER-007](../../../docs/03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) e [FEAT-ARQ-006](../../../docs/03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md) |
| [Estrutura e usuários — pós-MVP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2572-4594) | CARG 08 a 08.6, PROP 11 a 11.7 e USR 05.2 a 05.8 | [FEAT-ORG-005](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md), [FEAT-USER-006](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) e [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) |

Telas por seção:

- **Perfis e permissões:** o tipo Perfis em Vínculos; lista, busca e filtros de perfis; cadastro de perfil; detalhe com as permissões, com o administrador só para leitura; edição das permissões em matriz, com a escolha do escopo e o aviso de alcance; usuários de um perfil, em duas alternativas; e o vínculo de perfil ao usuário na tela do usuário, com a regra do mínimo de dois administradores;
- **Arquivos — pós-MVP:** pastas (início, conteúdo, nova, renomear e excluir); seleção múltipla, mover e copiar; etiquetas, com criação, cores, filtro e gerenciamento; detalhe do arquivo com alteração e nova versão; exclusão, com desfazer; e permissões da pasta e do arquivo;
- **Históricos:** os componentes da linha do tempo e dos filtros, a entrada nos detalhes e a linha do tempo com filtros de propriedade, setor, cargo, usuário, perfil e arquivo, e os estados comuns;
- **Estrutura e usuários — pós-MVP:** colaboradores do cargo; inativação de colaboradores a partir da propriedade; e os estados da edição de usuário, que complementam os frames USR 05 e 05.1 da página REVIEW TELAS.

Cada tela tem os estados aplicáveis: carregando, vazio, sem resultados, erro, sem permissão, confirmação, descartar alterações e aviso de sucesso.

## Repositório e branch

- **Arquivo de design:** Figma, arquivo WIREFRAME, página PÓS-MVP
- **Repositório da documentação:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-021-telas-pos-mvp`
- **Branch base:** `main`
- **Responsável:** Bianca Volpato

## O que deve ser feito (escopo)

- Desenhar as telas e os estados das quatro seções da tabela do contexto;
- reunir as telas na página PÓS-MVP, uma seção por tema, com frames nomeados pelo prefixo e pelo número da tela;
- marcar nos próprios frames, com notas `PENDENTE`, os pontos que dependem de decisão;
- usar os componentes do Design System e registrar os componentes novos da seção.

## O que não deve ser feito (fora do escopo)

- Decidir regras de negócio, permissões ou contratos das funcionalidades posteriores ao MVP;
- especificar as telas e implementá-las no aplicativo, que dependem de as funcionalidades entrarem no planejamento.

## Regras e referências

- Feature Specs listadas no contexto;
- [Design System do SURA](../../../docs/05-experiencia-do-usuario/design-system/design-system-do-sura.md);
- [Referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md) e [Inventário de wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md);
- [TASK-UX-020 — Atualizar as telas para cumprirem as leis de UX](../../../docs/09-tasks/ux-ui/task-ux-020-aplicar-as-leis-de-ux-nas-telas.md), para o padrão das telas revisadas.

## Dependências

Nenhuma Task bloqueante identificada.

## Entregáveis

- Telas no Figma, na página PÓS-MVP, uma seção por tema.

## Critérios de aceite

- [x] A página PÓS-MVP tem as seções de perfis e permissões, arquivos, históricos e estrutura e usuários.
- [x] Cada funcionalidade das Feature Specs listadas no contexto tem ao menos um frame do fluxo principal.
- [x] As listas e os detalhes têm os estados de carregando, erro de carregamento e sem permissão, e as listas têm vazio ou sem resultados.
- [x] As ações destrutivas e as que alteram muitos itens pedem confirmação ou mostram aviso de alcance.
- [x] Os pontos que dependem de decisão estão marcados nos frames com nota `PENDENTE`.
- [x] As telas usam os componentes do Design System, e os componentes novos estão reunidos na própria seção.

> **Registro — Task criada depois da execução.** As telas foram desenhadas por Bianca Volpato antes da criação desta Task, que foi aberta em 2026-10-28 para registrar o trabalho. Os critérios foram marcados a partir dos frames da página PÓS-MVP.

## Pendências

> **PENDENTE:** registrar os frames da página PÓS-MVP no [Inventário de wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e nas [Referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md), com links e `node-id`.

> **PENDENTE:** as notas `PENDENTE` dos frames precisam de decisão de Produto antes da especificação, entre elas a forma de consultar os usuários de um perfil (PERF 05, alternativas A e B).
