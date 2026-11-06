@AGENTS.md
@docs/00-governanca/guia-para-agentes-de-ia.md

# Instruções específicas do Claude Code

Os arquivos importados acima são as instruções oficiais deste repositório e valem em todas as tarefas.

## Regras em destaque

- **A aprovação é o merge do PR.** Escreva direto no caminho final em `docs/`, numa branch própria, com PR em rascunho. Não existem mais `rascunhos/` nem os campos `aprovado_por` e `aprovado_em`. Vale como decisão o que está em `docs/` na `main`.
- **A IA não altera `main` nem `dev`** sem pedido explícito na conversa para aquela ação específica.
- A IA não faz merge.
- Não substitua decisões ausentes por inferências próprias. Para classificar uma decisão (mão única ou mão dupla) e saber quem decide, use a skill `classificar-decisao`.

> **PENDENTE:** a skill `classificar-decisao` ainda não existe no repositório. Até ela ser criada, aplique o teste de mão única e a tabela "Quem decide" do `AGENTS.md`.

## Comportamento

- Use o modo de planejamento quando um pedido afetar vários tipos documentais, módulos ou contratos, e mantenha o plano curto.

## Verificação do carregamento

Em caso de dúvida, use `/context` e confirme que este `CLAUDE.md` aparece entre os arquivos de memória carregados. Os imports devem ser interpretados como conteúdo, e não apenas como referências de leitura.
