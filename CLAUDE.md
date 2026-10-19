@AGENTS.md
@docs/00-governanca/guia-para-agentes-de-ia.md

# Instruções específicas do Claude Code

Os arquivos importados acima constituem as instruções oficiais deste repositório e devem ser aplicados em todas as tarefas.

## Acervo e elaboração

- Use como contexto apenas documentos de `docs/`, conferindo o campo `status` de cada um: somente `aprovado` vale como decisão.
- Nunca use documentos de `rascunhos/` como fonte de requisito, regra, contrato ou decisão.
- Crie todo documento novo em `rascunhos/`, espelhando o caminho pretendido dentro de `docs/`.
- Não promova documentos para `docs/` nem preencha `aprovado_por`, `aprovado_em` ou `status: aprovado`. A validação é humana.
- Preencha o bloco de propriedades de todo documento criado, conforme `docs/00-governanca/convencoes-do-vault-obsidian.md`.

## Comportamento

- Antes de alterar uma documentação, examine os arquivos relacionados no repositório.
- Não substitua decisões ausentes por inferências próprias.
- Utilize modo de planejamento quando uma solicitação afetar vários tipos documentais, módulos ou contratos.
- Mantenha o plano curto e não transforme tarefas documentais simples em processos desnecessariamente extensos.
- Ao concluir, informe de forma breve os arquivos alterados, as validações realizadas e as pendências encontradas.

## Gestão de tarefas

- Para consultar as tarefas de uma pessoa, use o Suricato (ferramentas `mcp__Suricato__*`), e não o ClickUp.
- Para listar as tarefas da pessoa conectada, use `buscar_tarefas` com `minhas: true`.

## Verificação do carregamento

Em caso de dúvida, utilize `/context` e confirme que este `CLAUDE.md` aparece entre os arquivos de memória carregados. Os imports devem ser interpretados como conteúdo, e não apenas como referências de leitura.

## Link

[[AGENTS]]