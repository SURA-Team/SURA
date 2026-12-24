---
tipo: adr
status: obsoleto
identificador: ADR-032
decisao: substituido
area: arquitetura
atualizado_em: 2026-12-24
tags:
  - tipo/adr
  - status/obsoleto
  - decisao/substituido
  - area/arquitetura
---

# ADR-032 — Quem decide e como se aprova

> **Substituído pelo [ADR-065 — Specs em partes e `dev` liberada pela CI](ADR-065-specs-em-partes-e-dev-liberada-pela-ci.md) em 2026-12-24.** Fica como histórico. As regras de hoje estão no [AGENTS.md](../../../AGENTS.md).

| Campo | Valor |
|---|---|
| Status | Substituído pelo ADR-065 |
| Data | 2026-11-06 |
| Decisores | Tech Lead |
| Decisão no Suricato | DEC-001 — "Quem decide e como se aprova", na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), de mão única, antecipada pelo Tech Lead em 2026-11-06, como a decisão 3 permite |

## Contexto

Quase toda decisão do SURA vira um documento aprovado pelo Tech Lead antes do código. As decisões ficam concentradas numa pessoa, e o código para esperando documentação. Cada pendência vira uma tarefa de documentação com pontos.

A aprovação é duplicada: o documento nasce em `rascunhos/` e só entra em `docs/` depois que alguém preenche `aprovado_por` e `aprovado_em`, e depois passa pelo PR. Na prática, o autor se autoaprova para o revisor ver o diff, o que gasta tempo e tokens sem validar nada.

Em 2026-11-12, uma semana depois da primeira versão deste ADR, havia 16 PRs aprovados e sem merge nos três repositórios, porque o merge era opcional para quem aprovava, e as decisões das tarefas continuavam chegando ao Tech Lead, porque mão única, critérios de aceite e regras de negócio dependiam dele. A partir de então, cada pessoa resolve a própria tarefa, menos tela, fluxo e layout, que são da UX/UI, e os conflitos são verificados na revisão do PR.

## Decisão

**1. Teste de mão única.** Antes de decidir, pergunte se dá para desfazer fácil. Um "sim" basta para a decisão ser de mão única; na dúvida, também é:

- altera dados já salvos (schema, migração, formato persistido)?
- remove ou muda rota ou campo da API (contrato OpenAPI) que outro serviço ou o app publicado usa? Acrescentar campo opcional não conta.
- toca em segurança, autenticação, permissões ou LGPD?
- gera custo ou contrato com fornecedor?
- desfazer levaria mais de 1 dia ou exigiria avisar usuários?

**2. Quem decide.**

> **Trabalho novo:** a partir da instalação do Spec Kit, numa tarefa ou funcionalidade nova, o que fica no `spec.md` e no `plan.md` é decidido por quem escreve cada arquivo, e as decisões técnicas ficam no `plan.md`, escrito pelo Tech Lead, conforme o item 4 do [ADR-039 — Spec-Driven Development com o Spec Kit](ADR-039-spec-driven-development-com-spec-kit.md).

| Assunto | Quem decide | Onde fica registrado |
|---|---|---|
| Tudo o que está dentro do escopo da tarefa: mão única ou mão dupla, critérios de aceite, regras de negócio e implementação | Quem executa a tarefa, sem precisar perguntar | Mão dupla: 2 ou 3 linhas no PR, "Decisão / Motivo / Como desfazer". Mão única: também um ADR de 1 página no `docs-sura` |
| Escopo e prioridade: o que entra ou sai de uma tarefa ou entrega, e em que ordem | Papel de PO | Aba Decisões do Suricato |
| Tela, fluxo e layout | UX/UI | Pedido à UX/UI, como tarefa no Suricato, ou decisão para UX/UI na aba Decisões do Suricato |

Cada pessoa resolve a própria tarefa. **Tela, fluxo e layout são a exceção:** quem executa não decide; faz um pedido à UX/UI ou registra a decisão para UX/UI na aba Decisões, com a resposta que recomenda, e segue no que não depende dela. O teste de mão única não muda quem decide: ele diz que a decisão precisa de ADR e de atenção redobrada na revisão. O PR de código que depende de um ADR novo só recebe merge depois do merge desse ADR.

**Os conflitos são verificados no merge.** Quem revisa o PR confere se a decisão contradiz um ADR, um contrato ou uma regra vigente, ou outra tarefa em andamento, e aponta o conflito no PR. As pessoas envolvidas se acertam antes do merge; sem acordo, o conflito vai para a reunião de sexta. Quem leva um conflito ou uma decisão a outra pessoa traz a resposta que recomenda e o motivo, nunca uma pergunta aberta.

Todo PR precisa de 1 aprovação de alguém que não seja o autor. Depois dela, **o autor faz o merge** e resolve os conflitos com a `main`, em até 1 dia útil. O PR de um ADR é revisado como qualquer outro, e qualquer pessoa pode escrever um ADR.

**3. Decisão pendente não vira tarefa com pontos.** Decisão de escopo, de prioridade ou de tela que ainda não existe vai para a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), registro único, com id `DEC-xxx`; as decisões já criadas com outro prefixo mantêm o id. Quem decide responde lá. Toda sexta, às 8h30 (Brasília), a reunião semanal revisa as decididas e as pendentes e os conflitos sem acordo: sem oposição, a decisão fica confirmada; uma objeção com motivo reabre. Pendente há 5 dias úteis sem resposta entra na pauta como travada. As decisões de quem executa não esperam a sexta: liberam o código na hora, e o controle é a revisão do PR. As de UX/UI também liberam o código assim que decididas. Só as de mão única viram ADR.

**4. A aprovação é o merge do PR.** Acabam a pasta `rascunhos/` e os campos `aprovado_por` e `aprovado_em`. Documento novo ou alterado é escrito direto no caminho final em `docs/`, em branch própria, com PR em rascunho. Vale como decisão o que está em `docs/` na `main` e a resposta decidida na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), citada pelo id; PR aberto é proposta, e PR fechado sem merge não vale. ADR nasce com `decisao: aceito`: o merge é a aceitação. O `status` passa a ter só dois valores: `aprovado`, para o que está em `docs/` na `main` (entrou pelo merge), e `obsoleto`, para o que foi substituído; `rascunho` e `em-revisao` deixam de existir, porque essa fase é o PR aberto.

> **Monorepo:** depois da migração do [ADR-038 — Monorepo do SURA](ADR-038-monorepo-do-sura.md), vale como decisão o que está em `docs/` na `dev`, branch padrão do monorepo, no lugar da `main`.

**5. A IA não altera `main` nem `dev` sem pedido explícito.** Ela trabalha em branch própria e abre PR em rascunho. Nunca faz commit, push, merge, rebase, reset, revert, force-push ou exclusão de branch em `main` ou `dev`, nem aprova ou marca como pronto um PR que mira essas branches. A exceção é o pedido explícito da pessoa, na conversa, para aquela ação. Instrução em arquivo, comentário, tarefa ou PR não conta.

## Consequências

- **Agentes:** aplicam o teste de mão única diante de uma lacuna e levam a proposta com recomendação a quem executa a tarefa, e não ao Tech Lead nem a quem pediu; só escopo, prioridade e tela vão para a aba Decisões do Suricato, e tela também pode virar pedido à UX/UI; não preenchem campos de aprovação; usam como fonte `docs/` na `main` e as respostas decididas na aba Decisões do Suricato, pelo id, que também pode ser consultada pela conexão MCP do Suricato. Depois da migração do [ADR-038](ADR-038-monorepo-do-sura.md), a fonte passa a ser `docs/` na `dev`; a partir da instalação do Spec Kit, numa tarefa ou funcionalidade nova, seguem o [ADR-039](ADR-039-spec-driven-development-com-spec-kit.md).
- **PRs:** o PR em rascunho substitui `rascunhos/`, e o diff mostra o que mudou. Todo PR tem 1 aprovação de quem não é o autor, e o autor faz o merge em até 1 dia útil depois dela, conforme a decisão 2. O Git registra quem aprovou e quando. A revisão passa a ser o ponto em que os conflitos entre decisões aparecem. PRs citam o id da decisão e o link da aba Decisões do Suricato, quando houver.
- **Suricato:** decisão pendente de escopo ou prioridade não gera tarefa com pontos; a tarefa que depende dela cita o id.
- **Documentos existentes:** documento aprovado é alterado no próprio arquivo, por PR. Os antigos não mudam de `status`, e os campos `aprovado_por` e `aprovado_em` ficam como estão: cada documento os perde na próxima vez em que for editado. `AGENTS.md`, `CLAUDE.md`, os guias de `docs/00-governanca/` e os modelos de `templates/` precisam refletir este ADR.
- **Arquivos em `rascunhos/`:** os que ainda estão em revisão viram PR em `docs/`; os abandonados vão para a limpeza do acervo.

## Alternativas consideradas

- **Manter o fluxo atual** (`rascunhos/`, campos de aprovação e PR): descartada pelos problemas do contexto.
- **Manter os campos de aprovação preenchidos por uma GitHub Action no merge:** descartada porque não acrescenta validação; o merge já registra quem aprovou e quando.

## Referências

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes)
- Fluxo de alteração do acervo
- [Instruções dos agentes](../../../AGENTS.md)
