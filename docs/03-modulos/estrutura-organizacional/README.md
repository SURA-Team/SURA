---
tipo: overview
aliases:
  - Estrutura Organizacional
  - Overview de Estrutura Organizacional
status: aprovado
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-16
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-16
tags:
  - tipo/overview
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# Estrutura Organizacional

## Objetivo

O módulo de Estrutura Organizacional registra como a Rede Andrade se organiza: as propriedades, como hotéis e sede, os setores presentes em cada propriedade e os cargos de cada setor. Essa estrutura é a base para lotar os colaboradores, derivar o gestor de cada um e resolver a cadeia de gestão usada nas permissões condicionais.

As regras de negócio, os casos de uso e a matriz de permissões do módulo estão **em revisão**. Toda afirmação apoiada só nesses documentos traz essa ressalva.

## Limites e responsabilidades

### Responsabilidades do módulo

- cadastrar, consultar, editar e inativar propriedades;
- cadastrar, consultar, editar e inativar setores, e vinculá-los às propriedades, com a presença derivada dos vínculos, conforme o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- manter o catálogo de cargos em rota própria, conforme o [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- vincular cargos aos setores;
- manter os responsáveis de propriedades e setores e a hierarquia que deles decorre (regras em revisão);
- resolver quais registros pertencem à cadeia de gestão de um usuário (`managementChain`), conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- exportar o relatório de setores em CSV, conforme o [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- emitir eventos de auditoria das alterações de cadastro, conforme o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### Fora dos limites do módulo

- transferir e inativar colaboradores, responsabilidade do módulo de Usuários, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). As ações podem aparecer nas telas de propriedade, mas são executadas pelo Serviço de Usuários;
- manter dados cadastrais, situação e vínculo oficial do usuário, responsabilidade do módulo de Usuários;
- perfis de acesso e permissões, responsabilidade do módulo de Usuários, conforme o ADR-007;
- guardar a foto da propriedade, responsabilidade do módulo de Arquivos, conforme o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Propriedade | Unidade da Rede Andrade, como hotel ou sede, com situação própria | `RN-ORG-01` e `RN-ORG-03` das [Regras de negócio de Estrutura Organizacional](regras-de-negocio.md) (em revisão) |
| Setor | Área global, disponível numa propriedade pelo vínculo Setor × Propriedade | Seção 4.2 das Regras de negócio (em revisão); ADR-017 |
| Presença | Lista derivada dos vínculos do setor, em hotéis ou na sede | ADR-017 |
| Cargo (`jobTitle`) | Posição organizacional do catálogo de cargos, que pode constar da lista de cargos de vários setores. Não é perfil de acesso e não se chama `role` | ADR-020; `RN-ORG-201` (em revisão) |
| Código interno | Identificador gerado pelo sistema para propriedade (`PRO-0001`), setor (`SET-0001`) e cargo (`CAR-0001`), único, permanente e não exibido nas telas | `RN-ORG-02`, `RN-ORG-66` e `RN-ORG-88` (em revisão) |
| Vínculo oficial | Propriedade, setor e cargo do colaborador, sempre um único e completo | `RN-USER-01`, `RN-USER-07`, `RN-USER-10` e `RN-USER-11` das Regras de negócio (em revisão). O dado pertence ao módulo de Usuários |
| Responsável | Pessoa responsável por uma propriedade ou por um setor numa propriedade, com um principal | `RN-ORG-31` e `RN-ORG-41` (em revisão) |
| Gestor | Derivado do responsável principal, e não cadastrado | `RN-ORG-113` (em revisão) |
| Cadeia de gestão | Registros abaixo de um usuário na hierarquia, usada no escopo `managementChain` | ADR-007 |

## Funcionalidades

O módulo não tem requisitos funcionais próprios. As funcionalidades vêm da lista informada por Eduardo Kipper e Bianca Volpato em 2026-10-02, organizada no [Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). O recorte do MVP é o registrado nesse inventário.

| Grupo | Funcionalidades | Recorte |
| --- | --- | --- |
| Propriedades | Cadastrar com foto, detalhar, editar, listar, inativar, vincular setores e buscar | MVP |
| Propriedades | Histórico | Posterior |
| Setores | Cadastrar, detalhar, editar, listar, vincular cargos, gerar relatório e buscar | MVP |
| Setores | Histórico | Posterior |
| Cargos | Listar, cadastrar, detalhar, editar, inativar e buscar | MVP |
| Cargos | Histórico e visualizar colaboradores do cargo | Posterior |

Hierarquia, responsáveis e cadeia de gestão têm regras em revisão, mas ainda não aparecem no inventário como funcionalidades de tela.

A busca é feita dentro de cada módulo, conforme o recorte do MVP feito por Bianca Volpato em 2026-10-02. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

### Feature Specs

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| Cadastro e manutenção de propriedades | Não implementada; backend previsto na [TASK-ORG-008](../../09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) | [FEAT-ORG-001](features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) |
| Vínculo de setores à propriedade | Não implementada; backend previsto na [TASK-ORG-002](../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) | [FEAT-ORG-002](features/feat-org-002-vinculo-de-setores-a-propriedade.md) |
| Cadastro e manutenção de setores e relatório do setor | Não implementada; relatório na [TASK-ORG-003](../../09-tasks/backend/task-org-003-exportacao-csv-localizada.md) e manutenção na [TASK-ORG-009](../../09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md) | [FEAT-ORG-003](features/feat-org-003-cadastro-e-manutencao-de-setores.md) |
| Vínculo de cargos ao setor | Não implementada; prevista na [TASK-ORG-010](../../09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) | [FEAT-ORG-004](features/feat-org-004-vinculo-de-cargos-ao-setor.md) |
| Catálogo de cargos e colaboradores do cargo | Não implementada; catálogo na [TASK-ORG-004](../../09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md) | [FEAT-ORG-005](features/feat-org-005-catalogo-de-cargos.md) |
| Histórico de propriedades, setores e cargos | Fora do MVP | [FEAT-ORG-006](features/feat-org-006-historico-da-estrutura-organizacional.md) |
| Busca de propriedades, setores e cargos | Não implementada; prevista na [TASK-ORG-011](../../09-tasks/backend/task-org-011-implementar-busca-na-estrutura-organizacional.md) | [FEAT-ORG-007](features/feat-org-007-busca-na-estrutura-organizacional.md) |

As telas existem no aplicativo React Native sobre um mock e são ajustadas pela [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md).

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Módulo de Usuários | Obter vínculos e contagens de colaboradores por consulta síncrona, conforme o ADR-016 | [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) aprovado, elaborado na [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md); consumo na [TASK-ORG-005](../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) |
| Módulo de Arquivos | Guardar e servir a foto da propriedade, conforme o ADR-015 | [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) aprovado, elaborado na [TASK-DOC-033](../../09-tasks/documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md); vínculo na [TASK-ORG-001](../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md) |
| Autenticação e Acessos | Verificar as permissões de cada operação pela Auth API, conforme o ADR-007 | [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) com status "Autorizado"; resolução de permissões na [TASK-AUTH-018](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) |
| Contrato público do módulo | Expor as operações aos clientes | [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) aprovado, completado na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md); a TASK-DOC-022 está obsoleta |

No ambiente local, as dependências ainda não implementadas são consumidas pelo mock de dependência do [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

## Documentos relacionados

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- [Casos de uso de Estrutura Organizacional](casos-de-uso.md) (em revisão)
- [Matriz de permissões de Estrutura Organizacional](matriz-de-permissoes.md) (em revisão)
- [Fluxos principais do usuário de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (em revisão)
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)

## Pendências

A situação da propriedade (sem a suspensão temporária), os campos obrigatórios, a situação na criação, o código interno, o modelo do vínculo de cargos e a exclusão de cargo estão decididos e registrados na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

> **PENDENTE:** conciliar as regras com o contrato: vários responsáveis com um principal, motivo na inativação e reativação existem nas regras e não no contrato.

> **PENDENTE:** concluir as regras de hierarquia, conforme a seção 23.1 das Regras de negócio, e revisar os casos de uso de múltiplos vínculos e de gestor, conforme a seção 23.4. É o conflito C3 do inventário da TASK-DOC-032.

> **PENDENTE:** definir se o histórico exibido é a trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032.

> **PENDENTE:** o serviço de Estrutura Organizacional ainda não existe no repositório de backend, e as Tasks não informam o repositório.
