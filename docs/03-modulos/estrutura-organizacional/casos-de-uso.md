---
tipo: referencia
aliases:
  - Casos de Uso — Estrutura Organizacional
status: aprovado
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-15
tags:
  - tipo/referencia
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# Casos de Uso — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

> **Fontes originais:** [Diagrama editável (.drawio)](https://drive.google.com/file/d/1u6Nmp9PKWk4h2sBrGs5s_hzyy-wlogfZ/view) e [PDF](https://drive.google.com/file/d/11YavsDjAk0ESfwUv6vqKidb82CD2AIZt/view)
>
> Este arquivo é uma conversão dos diagramas originais para Markdown. Os nomes dos atores, casos de uso e relacionamentos foram preservados; a disposição visual foi representada por tabelas e listas editáveis.

## 1. Objetivo

Registrar em formato textual e editável os casos de uso da área de Estrutura Organizacional e suas associações com os atores exibidos nos diagramas originais.

## 2. Convenções de leitura

- **Atores associados diretamente:** atores ligados ao caso de uso por uma linha no diagrama.
- **Relações entre atores:** conexões existentes entre os atores no diagrama, registradas sem inferir o significado ou a direção da relação, pois a fonte não apresenta uma legenda formal para essas setas.
- As associações descritas neste documento representam o conteúdo dos diagramas e não substituem a matriz de permissões nem as regras de negócio.
- Os atores são os do material de origem e não correspondem a perfis do sistema. Por decisão de Eduardo Kipper de 2026-10-28, registrada na [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), o servidor cria somente o perfil `admin`, e o administrador cria os demais perfis e atribui as permissões. Quem executa cada caso de uso é quem tem a permissão exigida pela operação, conforme a [Matriz de Permissões — Estrutura Organizacional](matriz-de-permissoes.md). Por exemplo, ativar, inativar e reativar uma propriedade, um setor ou um cargo exige a permissão de edição da entidade (`structures.properties.update`, `structures.sectors.update` ou `structures.jobTitles.update`).

## 3. Visão geral

| Área | Quantidade de casos de uso |
| --- | ---: |
| Propriedades | 7 |
| Setores | 9 |
| Cargos | 8 |
| Hierarquia | 8 |
| Histórico e Auditoria | 5 |
| Vínculos Organizacionais | 12 |
| Relatório e Consultas | 6 |

**Total:** 55 casos de uso.

## 4. Propriedades

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Listar Propriedades | Usuário; Sistema |
| Consultar Propriedade | Usuário; Sistema |
| Cadastrar Propriedade | Recursos Humanos; Administrador |
| Editar Propriedade | Recursos Humanos; Administrador |
| Ativar/Inativar Propriedade | Administrador |
| Excluir Propriedade | Administrador |
| Consultar Usuários da Propriedade | Usuário; Sistema |

### Relações entre atores

- Gestor — Usuário
- Direção — Gestor
- Recursos Humanos — Usuário
- Coordenação — Recursos Humanos
- Suporte — Sistema
- Administrador — Suporte

## 5. Setores

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Listar Setores | Usuário; Sistema |
| Consultar Setor | Usuário; Sistema |
| Cadastrar Setor | Recursos Humanos; Administrador |
| Editar Setor | Recursos Humanos; Administrador |
| Ativar/Inativar Setor | Administrador |
| Excluir Setor | Administrador |
| Consultar Usuários do Setor | Usuário; Sistema |
| Vincular Setor à Propriedade | Recursos Humanos; Administrador |
| Definir Responsável pelo Setor | Recursos Humanos; Administrador |

### Relações entre atores

- Gestor — Usuário
- Direção — Gestor
- Recursos Humanos — Usuário
- Coordenação — Recursos Humanos
- Suporte — Sistema
- Administrador — Suporte

## 6. Cargos

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Listar Cargos | Usuário; Sistema |
| Consultar Cargo | Usuário; Sistema |
| Cadastrar Cargo | Recursos Humanos; Administrador |
| Editar Cargo | Recursos Humanos; Administrador |
| Ativar/Inativar Cargo | Administrador |
| Excluir Cargo | Administrador |
| Consultar Ocupantes do Cargo | Usuário; Sistema |
| Vincular Cargo ao Setor | Recursos Humanos; Administrador |

### Relações entre atores

- Gestor — Usuário
- Direção — Gestor
- Recursos Humanos — Usuário
- Coordenação — Recursos Humanos
- Suporte — Sistema
- Administrador — Suporte

## 7. Hierarquia

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Visualizar Hierarquia Geral | Recursos Humanos; Administrador |
| Visualizar Hierarquia por Propriedade | Gestor; Administrador |
| Visualizar Hierarquia por Cargo | Gestor; Administrador |
| Visualizar Subordinados de um Gestor | Recursos Humanos; Administrador |
| Validar Hierarquia | Sistema |
| Exportar Organograma | Recursos Humanos; Administrador |
| Visualizar Hierarquia por Setor | Gestor; Administrador |
| Consultar Cadeia de Gestão | Recursos Humanos; Administrador |

### Relações entre atores

- Gestor — Recursos Humanos
- Direção — Recursos Humanos
- Coordenação — Recursos Humanos
- Administrador — Suporte
- Suporte — Sistema

## 8. Histórico e Auditoria

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Consultar Histórico do Cargo | Direção; Suporte |
| Consultar Histórico Organizacional do Usuário | Gestor; Suporte |
| Consultar Histórico do Setor | Direção; Suporte |
| Auditar Alterações de Vínculo | Direção; Suporte |
| Consultar Histórico da Propriedade | Gestor; Suporte |

> **Decisão:** por Eduardo Kipper em 2026-11-06, registrada na decisão DOC-064 do Suricato, na [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), consulta o histórico da propriedade, do setor e do cargo quem tem a permissão `structures.history.read`, e no MVP só o Administrador a recebe ([FEAT-ORG-006 — Histórico de propriedades, setores e cargos](features/feat-org-006-historico-da-estrutura-organizacional.md)). Nesses três casos de uso, os atores da tabela acima são os do diagrama original e não valem no MVP. "Consultar Histórico Organizacional do Usuário" e "Auditar Alterações de Vínculo" não fazem parte dessa decisão.

### Relações entre atores

- Direção — Gestor
- Recursos Humanos — Suporte
- Administrador — Suporte

## 9. Vínculos Organizacionais

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Vincular Usuário à Propriedade | Recursos Humanos; Administrador |
| Transferir Usuário de Propriedade | Recursos Humanos; Administrador |
| Transferir Usuário de Setor | Recursos Humanos; Administrador |
| Vincular Usuário ao Cargo | Recursos Humanos; Administrador |
| Vincular Usuário ao Gestor | Recursos Humanos; Administrador |
| Alterar Gestor do Usuário | Recursos Humanos; Administrador |
| Vincular Usuário ao Setor | Recursos Humanos; Administrador |
| Alterar Cargo do Usuário | Recursos Humanos; Administrador |
| Encerrar Vínculo Organizacional | Recursos Humanos; Administrador |
| Consultar Vínculo do Usuário | Usuário; Suporte |
| Gerenciar Múltiplos Vínculos | Recursos Humanos; Administrador |
| Validar Compatibilidade dos Vínculos | Sistema |

### Relações entre atores

- Direção — Usuário
- Gestor — Usuário
- Coordenação — Usuário
- Recursos Humanos — Usuário
- Administrador — Suporte
- Suporte — Sistema

## 10. Relatório e Consultas

### Casos de uso e atores associados diretamente

| Caso de uso | Atores associados diretamente |
| --- | --- |
| Gerar Relatório por Propriedade | Gestor; Suporte |
| Gerar Relatório por Setor | Recursos Humanos; Suporte |
| Gerar Relatório por Cargo | Recursos Humanos; Suporte |
| Gerar Relatório de Gestores | Gestor; Suporte |
| Consultar Vínculos Inconsistentes | Sistema |
| Exportar Dados Organizacionais | Recursos Humanos; Administrador |

### Relações entre atores

- Gestor — Recursos Humanos
- Direção — Recursos Humanos
- Coordenação — Recursos Humanos
- Suporte — Sistema
- Administrador — Sistema

## Referências

- [Regras de negócio de Estrutura Organizacional](regras-de-negocio.md)
- [Matriz de permissões de Estrutura Organizacional](matriz-de-permissoes.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
