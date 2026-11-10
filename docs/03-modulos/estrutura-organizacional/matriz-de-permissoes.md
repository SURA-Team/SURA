---
tipo: referencia
aliases:
  - Matriz de Permissões — Estrutura Organizacional
status: em-revisao
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-09
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-21
tags:
  - tipo/referencia
  - status/em-revisao
  - modulo/estrutura-organizacional
  - area/produto
---

# Matriz de Permissões — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

> **Fontes originais:** [Google Docs](https://docs.google.com/document/d/1AvUDMx7QjofdBHtA9J0vERHFLKkSHZT0EOAB7UanBBA/edit) e [PDF](https://drive.google.com/file/d/1mEUfE4DBCP-s87lsUGQi5lTrDPrfSG-L/view)
>
> Este arquivo é uma conversão das fontes originais para Markdown. O conteúdo e os valores da matriz foram preservados; espaçamentos e paginação dos documentos originais foram removidos.

- **Documento:** Matriz de Permissões - Estrutura Organizacional
- **Versão:** 1.0
- **Status:** Preenchida com base nos casos de uso e fluxos documentados
- **Base:** Casos de uso e fluxos principais da Estrutura Organizacional

## Finalidade

Consolidar as permissões previstas para os fluxos da área de Estrutura Organizacional, indicando quais perfis podem executar cada ação, quais dependem de escopo ou regra, quais são executadas pelo sistema e quais ainda não possuem definição no material.

## Observação de leitura

Célula em branco indica permissão ainda não definida no material. Isso não deve ser interpretado como negação definitiva sem validação funcional.

## 1. Legenda da matriz

| Código | Significado | Como interpretar | Cor | Observação |
| --- | --- | --- | --- | --- |
| P | Permitido | O caso de uso/fluxo permite a ação para o perfil. | Verde | Usado principalmente em RH e Administrador ou permissões explícitas. |
| C | Condicional | A ação é permitida, mas depende de escopo/regra. | Laranja | Ex.: próprio usuário, equipe, setor, propriedade, cadeia de gestão. |
| S | Sistema | Ação automática ou validação executada pelo sistema. | Roxo | Não deve ser tratada como perfil humano. |
|  | Em branco | O material ainda não define a permissão. | Sem cor | Não significa negação definitiva. |

## 2. Perfis avaliados

A matriz considera os seguintes perfis/atores: Recursos Humanos, Administrador, Usuário, Suporte, Gestor, Sistema, Coordenação, Direção.

> **Nota de 2026-10-02:** pela revisão de 2026-10-02 do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e do [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), ainda não aprovada, os perfis acima não formam uma lista fechada. Perfis são cadastrados no Serviço de Usuários, e apenas o perfil `admin` existe desde a instalação. As colunas desta matriz indicam perfis avaliados no material de origem, e não perfis fixos do sistema.

## 3. Critério de interpretação

A leitura deve combinar a permissão funcional com as regras e observações de cada ação. Quando a permissão estiver marcada como condicional, à execução depende de escopo, vínculo, responsabilidade ou regra específica validada no fluxo.

## 4. Matriz de permissões por área

As tabelas abaixo agrupam as permissões por área funcional da Estrutura Organizacional.

### Propriedades

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Propriedades | Listar Propriedades | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Propriedades | Consultar Propriedade | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Propriedades | Cadastrar Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Propriedades | Editar Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Propriedades | Ativar/Inativar Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Propriedades | Excluir Propriedade | - | P | - | - | - | - | - | - | Exclusão: validar regra final de permissão. |
| Propriedades | Consultar Usuários da Propriedade | P | P | C | C | C | S | C | C | Definir escopo da consulta. |

### Setores

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Setores | Listar Setores | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Setores | Consultar Setor | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Setores | Cadastrar Setor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Setores | Editar Setor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Setores | Ativar/Inativar Setor | - | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Setores | Excluir Setor | - | P | - | - | - | - | - | - | Exclusão: validar regra final de permissão. |
| Setores | Consultar Usuários do Setor | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Setores | Vincular Setor à Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Setores | Definir Responsável pelo Setor | P | P | - | - | - | - | - | - |  |

> **Nota de 2026-10-06:** pela revisão de 2026-10-05 do [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), "Vincular Setor à Propriedade" passa a ser feito pelo **tipo de propriedade**: os setores são vinculados a `hotel` ou `headquarters`, e todas as propriedades do tipo assumem os mesmos setores. A ação exige a permissão própria `structures.propertyTypeSectors.update`, separada da edição de propriedade e da edição de setor, porque atinge todas as propriedades do tipo de uma só vez. Os perfis marcados acima continuam sendo os do material de origem.

### Cargos

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cargos | Listar Cargos | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Cargos | Consultar Cargo | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Cargos | Cadastrar Cargo | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Cargos | Editar Cargo | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Cargos | Ativar/Inativar Cargo | - | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Cargos | Excluir Cargo | - | P | - | - | - | - | - | - | Exclusão: validar regra final de permissão. |
| Cargos | Consultar Ocupantes do Cargo | P | P | C | C | C | S | C | C | Definir escopo da consulta. |
| Cargos | Vincular Cargo ao Setor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |

### Hierarquia

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarquia | Visualizar Hierarquia Geral | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Hierarquia | Visualizar Hierarquia por Propriedade | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Hierarquia | Visualizar Hierarquia por Cargo | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Hierarquia | Visualizar Subordinados de um Gestor | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Hierarquia | Validar Hierarquia | C | C | - | - | - | S | - | - | Validação: execução do Sistema; RH/Admin conforme regra. |
| Hierarquia | Exportar Organograma | P | P | - | - | - | - | - | - | Exportação: controlar separadamente da visualização. |
| Hierarquia | Visualizar Hierarquia por Setor | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Hierarquia | Consultar Cadeia de Gestão | P | P | - | C | C | - | C | C | Definir escopo da consulta. |

### Vínculos Organizacionais

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Vínculos Organizacionais | Vincular Usuário à Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Transferir Usuário de Propriedade | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Transferir Usuário de Setor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Vincular Usuário ao Cargo | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Vincular Usuário ao Gestor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Alterar Gestor do Usuário | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Vincular Usuário ao Setor | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Alterar Cargo do Usuário | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Encerrar Vínculo Organizacional | P | P | - | - | - | - | - | - | Ação sensível: confirmação e histórico/auditoria. |
| Vínculos Organizacionais | Consultar Vínculo do Usuário | P | P | C | C | C | - | C | C | Definir escopo da consulta. |
| Vínculos Organizacionais | Gerenciar Múltiplos Vínculos | P | P | - | - | - | - | - | - | Regra de múltiplos vínculos pendente. |
| Vínculos Organizacionais | Validar Compatibilidade dos Vínculos | - | - | - | - | - | S | - | - | Validação automática do Sistema. |

> **Nota de 2026-10-06 — onde as operações de usuário acontecem:** "Transferir Usuário de Propriedade", "Transferir Usuário de Setor" e "Encerrar Vínculo Organizacional" estão agrupadas nesta matriz pela função de negócio, na área de Estrutura Organizacional, mas são **executadas pelo Serviço de Usuários**, dono do dado, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md): as transferências por `POST /users/{id}/transfer` e o encerramento por `POST /users/{id}/inactivate`. As permissões continuam sendo as desta matriz; o serviço que as verifica é o de Usuários. Estrutura Organizacional apenas consulta vínculos e contagens e não expõe rotas de mutação sobre usuários.

### Convites de funcionários

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Convites | Convidar Funcionário | - | P | - | - | C | - | - | C | `users.invitations.create`, com escopo de propriedade ou de setor. O escopo trava os campos do vínculo no convite. |
| Convites | Reenviar ou Cancelar Convite | - | C | - | - | C | - | - | C | Somente quem enviou o convite. |
| Convites | Consultar Convites Pendentes | - | C | - | - | C | - | - | C | Somente os convites enviados pelo próprio colaborador. |

> **Nota de 2026-10-07 — convites:** por decisão de Eduardo Kipper de 2026-10-06, o RH deixou de participar do cadastro de funcionários, que passou a ser feito por convite, conforme a [FEAT-USER-012 — Convite de funcionário](../usuarios/features/feat-user-012-convite-de-funcionario.md). As colunas mostram a indicação inicial para os exemplos de perfil citados na decisão (gestor de hotel ou de setor, direção e administrador). Os perfis são configuráveis, e só o `admin` existe por padrão (ADR-007 e ADR-013): quem pode convidar é quem recebe `users.invitations.create`. As ações são executadas pelo Serviço de Usuários, como as da nota anterior. Convites pendentes vinculados a uma propriedade, um setor ou um cargo impedem a inativação deles (`RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100`).

> **PENDENTE:** confirmar se Coordenação e Suporte também recebem `users.invitations.create`.

### Histórico e Auditoria

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Histórico e Auditoria | Consultar Histórico do Cargo | - | P | - | - | - | - | - | - | No MVP, só o Administrador: permissão `structures.history.read`, escopo `property` (decisão de Eduardo Kipper de 2026-11-06, TASK-DOC-064). |
| Histórico e Auditoria | Consultar Histórico Organizacional do Usuário | P | P | - | C | C | - | - | - | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Consultar Histórico do Setor | - | P | - | - | - | - | - | - | No MVP, só o Administrador: permissão `structures.history.read`, escopo `property` (decisão de Eduardo Kipper de 2026-11-06, TASK-DOC-064). |
| Histórico e Auditoria | Auditar Alterações de Vínculo | P | P | - | C | - | - | - | C | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Consultar Histórico da Propriedade | - | P | - | - | - | - | - | - | No MVP, só o Administrador: permissão `structures.history.read`, escopo `property` (decisão de Eduardo Kipper de 2026-11-06, TASK-DOC-064). |

### Relatório e Consultas

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Relatório e Consultas | Gerar Relatório por Propriedade | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório por Setor | P | P | - | C | - | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório por Cargo | P | P | - | C | - | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório de Gestores | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Consultar Vínculos Inconsistentes | C | C | - | C | - | S | C | C | Consulta depende da regra de inconsistência e do escopo. |
| Relatório e Consultas | Exportar Dados Organizacionais | P | P | - | - | - | - | - | - | Exportação: controlar separadamente da visualização. |

## 5. Códigos de permissão de setores e cargos

A tabela registra os códigos de permissão das ações de setores e cargos que passam a ter operação no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), na revisão da [TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md). Os perfis de cada ação continuam os das tabelas da seção 4.

| Área | Ação | Código da permissão | Fonte |
| --- | --- | --- | --- |
| Setores | Consultar Setor | `structures.sectors.read` | Contrato vigente |
| Setores | Editar Setor | `structures.sectors.update` | Decisão de Eduardo Kipper, 2026-10-06 |
| Setores | Ativar/Inativar Setor (inativação) | `structures.sectors.update` | Decisão de Eduardo Kipper, 2026-10-06 |
| Setores | Vincular Setor à Propriedade, pelo tipo de propriedade | `structures.propertyTypeSectors.update` | Revisão de 2026-10-05 do ADR-017; nome de três partes pela revisão de 2026-10-20 (TASK-DOC-045) |
| Cargos | Listar Cargos e Consultar Cargo | `structures.jobTitles.read` | [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) |
| Cargos | Cadastrar Cargo | `structures.jobTitles.create` | Decisão de Eduardo Kipper, 2026-10-06 |
| Cargos | Editar Cargo | `structures.jobTitles.update` | Decisão de Eduardo Kipper, 2026-10-06 |
| Cargos | Ativar/Inativar Cargo | `structures.jobTitles.update` | Decisão de Eduardo Kipper, 2026-10-06 |
| Cargos | Excluir Cargo | `structures.jobTitles.delete` | Decisão de Eduardo Kipper, 2026-10-06 |
| Cargos | Vincular Cargo ao Setor | `structures.sectorJobTitles.update` | Decisão de Eduardo Kipper, 2026-10-06; nome de três partes pela decisão de 2026-10-20 (TASK-DOC-045) |
| Propriedades | Ser escolhido como responsável de propriedade | `structures.properties.manage` | Decisão de Eduardo Kipper, 2026-10-19 (TASK-ORG-020) |
| Histórico e Auditoria | Consultar Histórico da Propriedade, do Setor e do Cargo | `structures.history.read`, escopo `property` | Decisão de Eduardo Kipper, 2026-11-06 ([TASK-DOC-064](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md)) |

Observação: `structures.properties.manage` não autoriza nenhuma operação. Ela marca os usuários que aparecem na busca de responsáveis (`listPropertyManagers`), conforme a proposta de alteração do contrato de Estrutura Organizacional da TASK-ORG-020, ainda sem aprovação.

Observação: na seção 4, "Ativar/Inativar Setor" e "Ativar/Inativar Cargo" marcam apenas o Administrador, enquanto "Editar Setor" e "Editar Cargo" marcam também Recursos Humanos. Com a mesma permissão para editar e inativar, essa distinção entre perfis não pode ser expressa pelo código da permissão.

Observação: por decisão de Eduardo Kipper de 2026-11-06, registrada na [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), a consulta ao histórico de propriedade, setor e cargo exige `structures.history.read`, e no MVP só o Administrador a recebe. Por isso, na seção 4, Recursos Humanos, Suporte, Gestor e Direção deixaram de constar nessas três ações. "Consultar Histórico Organizacional do Usuário" e "Auditar Alterações de Vínculo" não fazem parte dessa decisão e continuam como estavam.

> **PENDENTE:** definir como o escopo `property` de `structures.history.read` se aplica ao histórico do setor, presente em várias propriedades (ADR-017), e ao do cargo, que é um catálogo sem propriedade (`RN-ORG-201`).

## 6. Menu Vínculos

Por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os vínculos de Estrutura Organizacional e de perfis são mantidos no menu **Vínculos**, descrito na [FEAT-ORG-008 — Vínculos](features/feat-org-008-vinculos.md). O menu aparece para quem tem ao menos uma das permissões da tabela abaixo, e só mostra os tipos de vínculo que a pessoa pode ver ou editar.

As permissões são as das operações dos contratos; o menu não cria permissões novas. Os perfis que recebem cada uma são configuráveis, como nas demais ações (ADR-007), e não constam do material de origem da seção 4.

| Tipo de vínculo | Ação | Código da permissão | Operação |
| --- | --- | --- | --- |
| Propriedades | Ver os setores do tipo de propriedade | `structures.sectors.read` | `getPropertyTypeSectors` |
| Propriedades | Alterar os setores do tipo de propriedade | `structures.propertyTypeSectors.update` | `replacePropertyTypeSectors` |
| Setores | Ver os cargos do setor | `structures.sectors.read` (desenho provisório no contrato) | `getSectorJobTitles` |
| Setores | Alterar os cargos do setor | `structures.sectorJobTitles.update` | `replaceSectorJobTitles` |
| Cargos | Ver os cargos e o cargo superior | `structures.jobTitles.read` | `listJobTitles` e `getJobTitle` |
| Cargos | Ver os perfis do cargo | `users.roles.read` | `getJobTitleRoles`, do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) |
| Cargos | Alterar os perfis do cargo | `users.jobTitleRoles.update` | `replaceJobTitleRoles`, do Contrato OpenAPI de Usuários |
| Cargos | Alterar o cargo superior na árvore de cargos | `structures.jobTitles.update` | `updateJobTitleParent`, conforme o [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) |
| Perfis | Ver os perfis e as permissões do perfil | `users.roles.read` | `listRoles`, `getRole` e `listPermissions`, do Contrato OpenAPI de Usuários |
| Perfis | Alterar as permissões do perfil | `users.roles.update` | `replaceRolePermissions`, do Contrato OpenAPI de Usuários |

O botão "adicionar" de cada tipo leva ao cadastro de setor, de cargo ou de perfil, que exige a permissão de cadastro correspondente: `structures.sectors.create`, `structures.jobTitles.create` ou `users.roles.create`. O cadastro do cargo lista os perfis por `listRoles` e grava os perfis na segunda etapa por `replaceJobTitleRoles` e, portanto, também depende de `users.roles.read` e de `users.jobTitleRoles.update` (ADR-030).

> **PENDENTE:** definir o que Vínculos → Cargos mostra a quem tem só uma das leituras do tipo, `structures.jobTitles.read` ou `users.roles.read`.

## Referências

- [Regras de negócio de Estrutura Organizacional](regras-de-negocio.md)
- [Casos de uso de Estrutura Organizacional](casos-de-uso.md)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), que avalia esta matriz
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
