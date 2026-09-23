---
tipo: indice
status: em-revisao
area: contratos
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/contratos
---

# Área — Contratos

Reúne os contratos de integração entre clientes e serviços: OpenAPI, WebSocket e eventos.

Busca sempre atualizada: `tag:#area/contratos`

## Convenções

- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) — organização, situação de cada operação e convenções compartilhadas

## Contratos publicados

| Contrato | Módulo |
| --- | --- |
| [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) | [Autenticação e Acessos](modulo-autenticacao-e-acessos.md) |
| [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) | [Estrutura Organizacional](modulo-estrutura-organizacional.md) |

Os arquivos `.yaml` não aparecem no grafo do Obsidian, que indexa apenas notas Markdown, e também não carregam bloco de propriedades: eles não têm `area` nem `modulo`. Chegue até eles por este mapa, pelo mapa do módulo ou pelas [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

## Ainda não publicados

- Contratos WebSocket, previstos para o módulo de Chat
- Contrato de eventos de auditoria

## Áreas vizinhas

- [Área — Arquitetura](area-arquitetura.md), que decide as convenções dos contratos
- [Área — Backend](area-backend.md), que os implementa
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** reconciliar o contrato de Autenticação e Acessos com a implementação.

> **PENDENTE:** definir a pessoa ou equipe responsável pelos contratos, hoje registrada como pendência dentro do próprio arquivo.
