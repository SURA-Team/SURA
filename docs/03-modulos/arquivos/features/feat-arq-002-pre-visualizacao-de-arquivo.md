---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-002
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

# FEAT-ARQ-002 — Pré-visualização de arquivo

## Objetivo

Permitir que um colaborador autorizado veja o conteúdo de um arquivo liberado sem precisar baixá-lo.

## Atores

- Colaborador autenticado com permissão de visualização do arquivo.
- Serviço de Arquivos, que autoriza e fornece o acesso temporário ao conteúdo.

## Pré-condições

- O arquivo está liberado, conforme a [FEAT-ARQ-001 — Envio de arquivo com detalhes](feat-arq-001-envio-de-arquivo.md).
- O colaborador tem permissão de visualização do arquivo, conforme a [FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos](feat-arq-005-permissoes-de-visualizacao.md).

## Fluxo principal

1. O colaborador abre o arquivo.
2. O sistema verifica a permissão de visualização.
3. O sistema fornece um acesso temporário ao conteúdo, com a validade definida no [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).
4. O conteúdo é exibido ao colaborador.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Arquivo em verificação | A pré-visualização não é oferecida, e o colaborador é informado de que o arquivo ainda está em verificação |
| Colaborador sem permissão de visualização | O conteúdo não é exibido, e o colaborador é informado da falta de permissão |
| Acesso temporário expirado | O conteúdo deixa de ser exibido, e um novo acesso precisa ser solicitado |
| Tipo de arquivo sem pré-visualização | Ver pendência |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-015 | Leitura por acesso temporário com validade de 15 minutos |
| ADR-023 | Arquivo em quarentena não tem acesso de leitura emitido |
| ADR-019 | Falta de permissão é informada como acesso negado |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Validade do acesso | 15 minutos, conforme o ADR-015. O aplicativo não guarda o acesso além desse prazo |
| Arquivo em verificação | Sem pré-visualização |
| Sem permissão | Estado "Sem permissão" do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] Um colaborador com permissão abre a pré-visualização de um arquivo liberado.
- [ ] Um arquivo em verificação não tem pré-visualização.
- [ ] Um colaborador sem permissão de visualização não recebe acesso ao conteúdo e vê a indicação de falta de permissão.
- [ ] O acesso fornecido para a pré-visualização deixa de funcionar depois de 15 minutos.

## Referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)
- [ADR-019 — Respostas e erros de autorização](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](../../../09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 11.6 e 17 (status: em revisão)

## Pendências

> **PENDENTE:** definir quais tipos de arquivo têm pré-visualização, como imagens e PDF, e o comportamento para os demais.

> **PENDENTE:** definir se visualizar e baixar são permissões distintas. O Mapa do Módulo prevê "Baixar arquivo, se permitido", e nenhuma fonte aprovada trata do download.
