---
tipo: adr
status: aprovado
identificador: ADR-044
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-044 — Provedor de nuvem em avaliação

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |

## Contexto

Os ADRs de infraestrutura, o [HLD geral do SURA](../hld/hld-geral-sura.md) e as restrições técnicas da [constituição do SURA](../../../.specify/memory/constitution.md) foram escritos com a AWS como provedor de nuvem, nomeando produtos dela: banco, cache, contêineres, armazenamento de arquivos, gateway, segredos, logs e contas.

Na prática, o provedor ainda não foi contratado. O time está comparando provedores e custos para os ambientes, e a escolha depende de aprovação fora do time. Enquanto o acervo nomear um provedor, quem planeja uma spec e os agentes de IA tratam essa escolha como decidida, e o plano, as tarefas e o código passam a depender dela.

Mudar as restrições técnicas é decisão de mão única, conforme a constituição.

## Decisão

1. **O provedor de nuvem do SURA não está escolhido.** A escolha será registrada num ADR próprio, que substituirá este.
2. **Até lá, o acervo descreve a infraestrutura pelas capacidades que ela precisa ter, e não pelo produto de um provedor.** As capacidades, e o ADR em que cada uma está decidida, são:

   | Capacidade | O que se exige | Onde está decidida |
   | --- | --- | --- |
   | Execução | Contêineres gerenciados, sem servidor operado pelo time, com escala horizontal e conexões WebSocket longas | [ADR-002](ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) |
   | Banco | PostgreSQL gerenciado por ambiente, com banco lógico por serviço, criptografia, backups automáticos, restauração para um ponto no tempo e alta disponibilidade entre zonas em produção | [ADR-001](ADR-001-persistencia-por-microsservico.md) |
   | Cache | Redis gerenciado, ou serviço compatível com o protocolo do Redis, uma instância por ambiente | [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) |
   | Arquivos | Armazenamento de objetos em buckets privados, com URL assinada de validade curta | [ADR-003](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) |
   | Auditoria | Logs centralizados e arquivamento com retenção imutável (WORM), que nem a conta administrativa remove antes do prazo | [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md) |
   | Entrada | Gateway de API com WAF, com interfaces REST e WebSocket sob `/api/v1` | [ADR-012](ADR-012-versionamento-publico-api-v1.md) |
   | Segredos | Gerenciador de segredos com rotação | [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) |
   | Ambientes | Produção isolada dos demais ambientes, em conta, projeto ou assinatura própria | [ADR-004](ADR-004-isolamento-dos-ambientes-na-nuvem.md) |
   | Infraestrutura como código | Terraform | [ADR-024](ADR-024-infraestrutura-como-codigo-com-terraform.md) |

3. **"Compatível com a API do S3" continua onde descreve o protocolo** que o código e o ambiente local usam para o armazenamento de objetos. A expressão não indica provedor.
4. **Os identificadores não mudam; os nomes de arquivo com produto no nome mudam junto com o título.** O ADR-002, o ADR-003, o ADR-004 e as TASK-INFRA-001, 002, 005, 009 e 014 ganham nomes de arquivo sem o produto, e os links do acervo acompanham. Quem cita pelo identificador não é afetado.

## Consequências

- O ADR-001 a ADR-005, o ADR-007 a ADR-009, o ADR-012, o ADR-015, o ADR-021 a ADR-024, o ADR-027, o ADR-029, o ADR-031 e o ADR-033 são revistos no próprio arquivo, com uma nota que aponta para este ADR. A decisão de cada um continua valendo, descrita pela capacidade.
- A constituição passa a listar as restrições técnicas sem nomes de produto.
- As Tasks de infraestrutura passam a descrever a capacidade. Os detalhes de cada produto voltam a elas quando o provedor for escolhido.
- O código atual tem adaptadores escritos para um provedor, como o leitor de segredos do `auth-api`, atrás da porta `secret_reader`. Eles continuam como estão até a escolha, e a troca, se houver, é trabalho de uma tarefa.
- Escolhas que só existem com o provedor definido ficam em aberto até o ADR da escolha: a região, o registro de imagens, a rede privada e o plano de suporte.
- As specs em branches abertas que nomeiam o provedor são ajustadas na própria branch, por quem responde por elas, inclusive os links para os arquivos renomeados.
- Os links para o repositório `docs-sura`, que está arquivado, continuam com os nomes antigos e deixam de acompanhar o acervo.

## Alternativas consideradas

- **Manter o acervo com a AWS até a escolha:** rejeitada porque o acervo é a fonte de verdade, e as specs planejadas enquanto isso nasceriam presas a um provedor não contratado.
- **Reescrever o acervo para o provedor recomendado na avaliação de custos:** rejeitada porque a recomendação ainda não foi aprovada, e trocaria uma amarra por outra.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Constituição do SURA](../../../.specify/memory/constitution.md)
- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
