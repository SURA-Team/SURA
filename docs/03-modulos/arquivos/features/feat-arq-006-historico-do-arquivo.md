---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-006
modulo: arquivos
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-006 — Histórico do arquivo

## Objetivo

Permitir que um colaborador autorizado consulte as ações realizadas sobre um arquivo: quem fez, o quê e quando.

## Atores

- Colaborador autenticado com permissão de consultar o histórico.
- Serviço de Arquivos.

## Pré-condições

- O arquivo existe.

## Fluxo principal

1. O colaborador abre o detalhe do arquivo e acessa o histórico.
2. O sistema exibe as ações em ordem cronológica, com responsável, data e hora.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão de consultar o histórico | O histórico não é exibido, e o colaborador é informado da falta de permissão |
| Arquivo sem ações além do envio | O histórico mostra apenas o envio |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-008 | Envio, alteração, movimentação e exclusão entram na categoria "Alterações de cadastro"; a reprovação antimalware entra em "Segurança"; consultar a auditoria exige permissão própria, e a consulta também é registrada |
| ADR-023 | O evento de segurança nunca guarda o conteúdo do arquivo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Item do histórico | Ação, responsável, data e hora, situação anterior e posterior e motivo, quando houver, conforme o Modelo de Dados Conceitual Inicial (status: em revisão) |
| Acesso | O histórico fica acessível no detalhe do arquivo, como prevê a seção 16 do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] O histórico de um arquivo mostra o envio, com responsável, data e hora.
- [ ] Alteração, movimentação, alteração de permissão e exclusão aparecem no histórico do arquivo.
- [ ] Os itens aparecem em ordem cronológica.
- [ ] Um colaborador sem permissão não consegue consultar o histórico.

## Referências

- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)
- [Modelo de Dados Conceitual Inicial](../../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), seção 6.13 (status: em revisão)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3, 11.6 e 16 (status: em revisão)

## Pendências

> **PENDENTE:** definir se o histórico exibido na tela é uma consulta à trilha de auditoria do ADR-008 ou um registro próprio do Serviço de Arquivos. É o conflito C7 do inventário da TASK-DOC-032.

> **PENDENTE:** definir se visualizar e baixar o arquivo geram item no histórico.
