@AGENTS.md
@.specify/memory/constitution.md

# Instruções específicas do Claude Code

O `AGENTS.md` e a constituição do SURA, importados acima, são as instruções oficiais deste repositório e valem em todas as tarefas: o `AGENTS.md` traz as regras de processo, e a constituição, os princípios de engenharia.

## Regras em destaque

- **A aprovação é o merge do PR.** Escreva direto no caminho final em `docs/`, numa branch própria, com PR em rascunho. Não existem mais `rascunhos/` nem os campos `aprovado_por` e `aprovado_em`. Vale como decisão o que está em `docs/` na `dev` e a resposta decidida na aba Decisões do Suricato, citada pelo id.
- **A IA não altera `main` nem `dev`** sem pedido explícito na conversa para aquela ação específica.
- A IA não faz merge.
- Não substitua decisões ausentes por inferências próprias: leve a quem executa a tarefa uma proposta com recomendação, nunca uma pergunta aberta, e não leve ao Tech Lead o que é decisão de quem executa. Tela, fluxo e layout são a exceção: viram pedido ou decisão para UX/UI. Também é exceção a tarefa ou funcionalidade nova, a partir da instalação do Spec Kit: as decisões técnicas ficam no `plan.md`, escrito pelo Tech Lead, conforme o item 4 do [ADR-039 — Spec-Driven Development com o Spec Kit](docs/02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).

## Comportamento

- Use o modo de planejamento quando um pedido afetar vários tipos documentais, módulos ou contratos, e mantenha o plano curto.

## Verificação do carregamento

Em caso de dúvida, use `/context` e confirme que este `CLAUDE.md` aparece entre os arquivos de memória carregados. Os imports devem ser interpretados como conteúdo, e não apenas como referências de leitura.
