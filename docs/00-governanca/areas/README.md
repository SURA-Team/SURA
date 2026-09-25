---
tipo: indice
aliases:
  - Mapa das áreas
status: em-revisao
area: governanca
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
---

# Mapa das áreas

A documentação é agrupada por dois eixos independentes, e um documento pode pertencer aos dois:

| Eixo | Pergunta | Propriedade | Arquivos |
| --- | --- | --- | --- |
| **Área** | De qual disciplina é o documento? | `area` | `area-<disciplina>.md` |
| **Sub-área** | De qual módulo do produto ele é? | `modulo` | `modulo-<modulo>.md` |

Os mapas existem para a leitura: todo documento aponta, no rodapé, para o mapa da sua área e para o mapa do seu módulo. No grafo do Obsidian eles ficam ocultos, e quem agrupa os documentos são as tags `area/` e `modulo/`, conforme a [seção 3 da Configuração do Obsidian](../configuracao-do-obsidian.md#3-colorir-o-grafo).

## Áreas

| Área | Documentos | Mapa |
| --- | --- | --- |
| Arquitetura | 24 | [Área — Arquitetura](area-arquitetura.md) |
| Produto | 14 | [Área — Produto](area-produto.md) |
| Governança | 7 | [Área — Governança](area-governanca.md) |
| UX/UI | 2 | [Área — UX/UI](area-ux-ui.md) |
| Contratos | 1 | [Área — Contratos](area-contratos.md) |
| Backend | 0 | [Área — Backend](area-backend.md) |
| Documentação | 0 | [Área — Documentação](area-documentacao.md) |
| Frontend | 0 | [Área — Frontend](area-frontend.md) |
| Infraestrutura | 0 | [Área — Infraestrutura](area-infraestrutura.md) |

A contagem é de documentos de `docs/` que declaram a área, sem incluir o próprio mapa. Backend, Documentação, Frontend e Infraestrutura estão zeradas porque reúnem apenas tasks, hoje em elaboração em `rascunhos/`. Os mapas de Frontend e de Infraestrutura foram criados em 2026-09-23, junto com as primeiras tasks dessas áreas, e já as listam.

A área `testes` faz parte do vocabulário e ainda não possui documentos. Seu mapa será criado quando o primeiro documento surgir.

## Sub-áreas

| Módulo | Documentos | Mapa |
| --- | --- | --- |
| Autenticação e Acessos | 19 | [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md) |
| Estrutura Organizacional | 9 | [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md) |
| Usuários | 1 | [Módulo — Usuários](modulo-usuarios.md) |
| Arquivos | 1 | [Módulo — Arquivos](modulo-arquivos.md) |

O mapa de Usuários foi criado em 2026-09-23, quando o [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) passou a atribuir responsabilidades ao módulo. Ele registra como `PENDENTE` toda a documentação que falta: o módulo ainda não possui Overview, HLD, requisitos, regras nem contrato.

O mapa de Arquivos foi criado em 2026-09-23, quando o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) passou a definir o comportamento do serviço. Ele também registra como `PENDENTE` toda a documentação que falta.

Os módulos Chat e Gerenciamento de Tarefas ainda não possuem documentação. O mapa de cada um deve ser criado junto com o primeiro documento do módulo, já listando como `PENDENTE` o que falta.

## Como usar

- **Navegar por disciplina**: abra o mapa da área e siga os links.
- **Navegar por módulo**: abra o mapa do módulo, que reúne o que está espalhado por arquitetura, contratos, experiência do usuário e tasks.
- **Ver o todo**: abra o grafo; as tags são os nós em índigo escuro, cada uma puxando os documentos que a usam, e a cor de cada documento diz a que grupo ele pertence.
- **Buscar**: use `tag:#area/<nome>` ou `tag:#modulo/<nome>` para a lista sempre atualizada, que não depende da manutenção destes mapas.

A lista dentro de cada mapa é uma conveniência de leitura e pode ficar desatualizada. A fonte confiável é sempre a busca por tag, e o painel de backlinks do mapa mostra tudo que aponta para ele.

## Referências

- [Convenções do vault Obsidian](../convencoes-do-vault-obsidian.md)
- [Configuração do Obsidian](../configuracao-do-obsidian.md)
