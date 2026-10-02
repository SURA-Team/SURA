---
tipo: referencia
aliases:
  - Matriz de Permissões — Estrutura Organizacional
status: em-revisao
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-02
aprovado_por:
aprovado_em:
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

### Histórico e Auditoria

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Histórico e Auditoria | Consultar Histórico do Cargo | P | P | - | C | - | - | - | C | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Consultar Histórico Organizacional do Usuário | P | P | - | C | C | - | - | - | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Consultar Histórico do Setor | P | P | - | C | - | - | - | C | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Auditar Alterações de Vínculo | P | P | - | C | - | - | - | C | Consulta sensível: definir escopo e filtros. |
| Histórico e Auditoria | Consultar Histórico da Propriedade | P | P | - | C | C | - | - | - | Consulta sensível: definir escopo e filtros. |

### Relatório e Consultas

| Área | Ação | RH | Admin. | Usuário | Suporte | Gestor | Sistema | Coord. | Direção | Observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Relatório e Consultas | Gerar Relatório por Propriedade | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório por Setor | P | P | - | C | - | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório por Cargo | P | P | - | C | - | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Gerar Relatório de Gestores | P | P | - | C | C | - | C | C | Definir escopo da consulta. |
| Relatório e Consultas | Consultar Vínculos Inconsistentes | C | C | - | C | - | S | C | C | Consulta depende da regra de inconsistência e do escopo. |
| Relatório e Consultas | Exportar Dados Organizacionais | P | P | - | - | - | - | - | - | Exportação: controlar separadamente da visualização. |

## Referências

- [Regras de negócio de Estrutura Organizacional](regras-de-negocio.md)
- [Casos de uso de Estrutura Organizacional](casos-de-uso.md)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), que avalia esta matriz
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
