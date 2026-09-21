@AGENTS.md
@docs/00-governanca/guia-para-agentes-de-ia.md

# Instruções específicas do Claude Code

Os arquivos importados acima constituem as instruções oficiais deste repositório e devem ser aplicados em todas as tarefas.

## Comportamento

- Antes de alterar uma documentação, examine os arquivos relacionados no repositório.
- Não substitua decisões ausentes por inferências próprias.
- Utilize modo de planejamento quando uma solicitação afetar vários tipos documentais, módulos ou contratos.
- Mantenha o plano curto e não transforme tarefas documentais simples em processos desnecessariamente extensos.
- Ao concluir, informe de forma breve os arquivos alterados, as validações realizadas e as pendências encontradas.

## Verificação do carregamento

Em caso de dúvida, utilize `/context` e confirme que este `CLAUDE.md` aparece entre os arquivos de memória carregados. Os imports devem ser interpretados como conteúdo, e não apenas como referências de leitura.
