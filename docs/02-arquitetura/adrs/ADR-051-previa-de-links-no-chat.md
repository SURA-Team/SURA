---
tipo: adr
status: aprovado
identificador: ADR-051
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-051 — Prévia de links no Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-017` (q6, confirmada em reunião em 2026-11-27), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

A SPEC-032 (formatação em markdown e prévia de links, PR #169) mostra, para o link de uma mensagem, uma prévia com título, descrição curta e imagem da página. Para isso, alguém precisa acessar o endereço que o colaborador escreveu. Se o aparelho fizer a busca, o site de destino recebe o endereço de rede e os dados do aparelho de cada participante. Se o servidor buscar sem proteção, um link para um endereço interno faz o SURA acessar a própria rede a pedido de quem escreveu a mensagem.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md) e pelo princípio IV da [constituição do SURA](../../../.specify/memory/constitution.md), porque toca em segurança. Pela DEC-017 q6, até este ADR a prévia fica fora, e a formatação em markdown segue sem ela.

## Decisão

1. **Só o servidor busca a prévia.** O aparelho nunca acessa o endereço do link para montar a prévia.
2. **Proteções da busca.** A busca tem tempo limite, tamanho máximo de resposta e limite de redirecionamentos. Ela não envia cookies nem dados do colaborador e bloqueia os endereços internos da rede e os do próprio SURA, inclusive quando são alcançados por redirecionamento.
3. **Só o primeiro link.** Numa mensagem com vários links, só o primeiro ganha prévia.
4. **A falha não impede o envio.** Se a página não responde a tempo, não oferece os dados ou é bloqueada, a mensagem aparece só com o link, sem erro.

## Consequências

- O serviço do Chat passa a fazer requisições de saída para a internet. É uma superfície de ataque nova, que exige testes para os endereços bloqueados e para os redirecionamentos.
- Os valores do tempo limite, do tamanho máximo e do limite de redirecionamentos e a forma de bloquear os endereços internos ficam no `plan.md` da SPEC-032, a cargo do Tech Lead.
- A imagem da prévia também precisa chegar ao aparelho sem que ele acesse o site de destino, conforme o item 1. Como servir a imagem, e se a prévia é guardada para outros envios do mesmo link, fica no mesmo `plan.md`.
- Para desfazer, basta desligar a prévia: a mensagem continua com o link, sem migração de dados.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| O aparelho buscar a prévia | Expõe ao site de destino o endereço de rede e os dados do aparelho de cada participante (DEC-017 q6) |
| Prévia de todos os links da mensagem | Multiplica as requisições de saída sem ganho claro; a DEC-017 q6 limita ao primeiro |
| Lançar a formatação já com a prévia, sem ADR | A busca de endereços externos é assunto de segurança e precisa de ADR antes do código |

## Referências

- SPEC-032 — Formatação em markdown e prévia de links, no PR #169;
- [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md).
