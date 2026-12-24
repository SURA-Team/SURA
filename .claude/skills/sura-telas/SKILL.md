---
name: "sura-telas"
description: "Compara as telas do SURA peça por peça: antes do código, os frames do Figma com o mapa e o contrato; depois, a foto do app com o frame. Use quando a designer terminar as telas de uma spec, antes de programar uma parte do app e antes de pedir o merge dela."
argument-hint: "A spec ou a parte do app, como SPEC-042-5. Com a foto do app, confere a tela pronta"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# Telas, peça por peça

O frame pode mostrar a tela completa, com peças de outras specs. Comparar a tela inteira já fez o time adiantar trabalho dos outros e tratar como erro o que estava certo. Aqui a pergunta é outra: **de que spec é cada peça?** A regra está na seção "Telas" do `AGENTS.md`.

Sem foto do app, siga "Antes do código". Com foto, vá para "Depois do código".

## Antes do código

1. **Reúna os frames da parte.** O link fica na lista de telas do `tasks.md`, na parte 3. Se ainda não está lá, procure no arquivo WIREFRAME, apontado nas [referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md): a página tem o número da spec no nome. Ponha o link no `tasks.md`.
2. **Leia cada frame pelo MCP do Figma:** `get_metadata` (nome e posição das camadas), `get_screenshot` (baixe com `curl` para `.sura/telas/SPEC-042/`) e `get_comments` com o id do frame.
3. **Diga de quem é cada peça.** Peça é um bloco com função própria, como um botão, um campo, um selo ou uma lista. Nome de pessoa, texto de mensagem e número de exemplo não são peças. Procure a dona nesta ordem e pare na primeira que responder:
   1. a tabela "Quem cuida de quê" do mapa do grupo;
   2. as histórias e a lista de telas desta spec;
   3. o `spec.md` das outras specs, procurando pelo nome da peça;
   4. o componente que já existe em `apps/mobile/src/`.

   | Situação | Quando |
   | --- | --- |
   | `desta` | Uma história desta spec entrega a peça |
   | `na-dev` | É de outra spec, e o componente já existe no app |
   | `fora` | É de outra spec, e o componente ainda não existe |
   | `desconhecida` | Nenhuma das quatro fontes responde |

4. **Confira os dados das peças `desta`.** Cada dado mostrado tem um campo no contrato? Cada ação tem uma rota? Carregando, vazio, erro, sem conexão e sem permissão usam os componentes que já existem: não são falta.
5. **Gere a página.** Escreva `.sura/telas/SPEC-042/telas.json` e rode `python3 scripts/telas.py .sura/telas/SPEC-042/telas.json`. No Figma, a posição é relativa ao grupo da camada: em `em`, liste a posição de cada grupo, do frame até a peça, e o script soma.

   ```json
   {"spec": "SPEC-042", "telas": [{"nome": "CHAT 42.01", "imagem": "42-01.png", "tamanho": [390, 844], "link": "https://...",
     "pecas": [{"nome": "Reações", "em": [[0, 189], [12, 61], [0, 109]], "tamanho": [107, 27], "situacao": "fora", "dona": "SPEC-030", "nota": ""}]}]}
   ```

6. **Responda em até 10 linhas**, com o caminho da página:
   - **O que construir:** as peças desta spec, por tela, e os componentes que já existem para elas.
   - **Para o Tech Lead:** o dado que falta no contrato.
   - **Para a designer:** só tela, fluxo ou peça sem dona que não dá para resolver com uma recomendação. Até 5 itens, numa mensagem só, pronta para enviar, com a imagem e o que você recomenda. Peça a resposta num comentário no Figma. Se não há nada, diga "nada para a designer".
   - Cor, texto, posição ou componente que faltou: siga a recomendação e anote no PR. Não vira pergunta.

Siga com o que não depende da resposta.

## Depois do código

1. Peça a foto de cada tela, no mesmo estado do frame e com um usuário de teste. Se houver um aparelho ou emulador ligado, ofereça tirar com `adb exec-out screencap -p`. Guarde em `.sura/telas/`.
2. Compare **só as peças `desta`**, com o `telas.json` de antes. Se ele não existe, faça os passos 1 a 3 de "Antes do código".
3. Olhe, nesta ordem: a peça está lá? O texto é o mesmo? O ícone é o mesmo? A ordem e o alinhamento batem? A cor e o espaço batem?
4. Mostre uma tabela curta: tela, peça, o que o frame tem, o que o app tem e o que fazer. Diferença que vem de uma regra ou do contrato fica como está, e vai para "Decisões" no PR.
5. Corrija o resto, com um ok só, e peça uma foto nova do que mudou.
6. Lembre a pessoa de pôr as fotos na descrição do PR. Ela arrasta a imagem para o texto no GitHub: o `gh` não envia imagem.

## O que esta skill não faz

- Não aponta como erro a peça de outra spec, nem quando está diferente do frame.
- Não leva imagem para o Git: o repositório é público, e `.sura/` fica só nesta máquina. Foto com dado de pessoa real não entra no PR.
- Não altera nem comenta o Figma.
