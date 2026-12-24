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

1. **Reúna os frames.** O link de cada tela fica na lista do `tasks.md`, na parte 3. Compare a lista com o Figma: `get_metadata` sem `nodeId` mostra as páginas do arquivo WIREFRAME, apontado nas [referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md), e cada spec tem a sua. A resposta de uma página é grande: procure nela só os nomes dos frames.
   - Outro estado de uma tela da lista, como o primeiro acesso, entra junto. Ponha no `tasks.md` o link que faltar.
   - Tela que nenhuma parte entrega vai para o Tech Lead.
2. **Leia cada frame pelo MCP do Figma**, depois do `create_session`:
   - `get_screenshot`, com `maxDimension` maior que a altura do frame. Baixe com `curl --create-dirs -o` para `.sura/telas/SPEC-042-5/`. O texto certo é o da imagem: o nome da camada pode ser antigo.
   - `get_metadata`, para a posição das camadas. Se a imagem mostra algo que ele não lista, chame de novo com o id da instância. Camada com `hidden="true"` não aparece na tela.
   - `get_comments`, com o id do frame.
3. **Diga de quem é cada peça.** Peça é um bloco com função própria, como um botão, um campo, um selo ou uma lista. Da que se repete, marque só a primeira. Nome de pessoa, texto de mensagem e número de exemplo não são peças. A dona é a spec que **entrega** a peça, e não a que só cita. Procure nesta ordem:
   1. a tabela "Quem cuida de quê" do mapa do grupo, em `specs/mapas/`, se houver;
   2. as histórias e os requisitos desta spec, com as premissas e o que fica de fora. Estar na lista de telas não basta: a tela pode ser de outra spec, e esta só muda uma peça. O título, o voltar e as outras peças comuns são da spec que criou a tela;
   3. o `spec.md` e o `plan.md` das outras specs. Procure pelo que a peça faz: o nome pode ser outro;
   4. os nomes das páginas do Figma, para a spec que ainda não tem pasta.

   Se a dona não é esta spec, veja em `apps/mobile/src/` (`.jsx`) se a peça já funciona no app. O componente genérico que serviria para ela não conta.

   | Situação | Quando |
   | --- | --- |
   | `desta` | Uma história desta spec cria ou muda a peça |
   | `na-dev` | Já funciona no app, de outra spec ou de antes delas |
   | `fora` | É de outra spec, ou de outra parte desta, e ainda não existe no app |
   | `desconhecida` | Nenhuma spec diz o que ela faz, e ela não existe no app |

4. **Confira as peças `desta`.** Procure em todos os contratos de `docs/04-contratos/`, e não só no do módulo. Cada dado tem um campo, e ele conta a mesma coisa que a tela? Cada ação tem uma rota, e a tela que ela abre está em alguma parte? Que permissão mostra a peça? Carregando, vazio, erro, sem conexão e sem permissão usam os componentes que já existem: não são falta. Peça que espera uma resposta diz isso na `nota`.
5. **Gere a página.** Escreva `.sura/telas/SPEC-042-5/telas.json` e rode `python3 scripts/telas.py .sura/telas/SPEC-042-5/telas.json`. Em `em`, liste a posição de cada camada, do frame até a peça, e o script soma. Se o filho não cabe dentro do pai, o pai é um grupo: pule-o na soma. Confira, numa foto da página, se cada caixa cai sobre a peça.

   ```json
   {"spec": "SPEC-042-5", "telas": [{"nome": "CHAT 42.01", "imagem": "42-01.png", "tamanho": [390, 844], "link": "https://...",
     "pecas": [{"nome": "Reações", "em": [[0, 189], [0, 126], [12, 61], [40, 109]], "tamanho": [107, 27], "situacao": "fora", "dona": "SPEC-030", "nota": ""}]}]}
   ```

6. **Responda com o caminho da página e estes quatro blocos**, cada um com até 5 itens de uma frase:
   - **Construir:** as peças desta spec, por tela, com o componente que já existe para cada uma. Junte o que o desenho não mostra e um cenário pede, como abrir a tela pelo aviso.
   - **Para o Tech Lead:** o campo, a rota, a regra ou a parte que falta, com a recomendação.
   - **Para a designer:** só o que nenhum frame mostra: uma tela, um fluxo, o que um botão abre ou uma peça sem dona. Escreva uma mensagem só, pronta para enviar, com o que você recomenda, e diga que imagem anexar. Peça a resposta num comentário no Figma. Se não há nada, diga "nada para a designer".
   - **Anotar no PR:** cor, texto, posição ou componente que faltou, com a recomendação que você vai seguir. Não vira pergunta.

Siga com o que não depende da resposta.

## Depois do código

1. Peça uma foto por frame do `telas.json`, no mesmo estado dele e com um usuário de teste. Se houver um aparelho ou emulador ligado, ofereça tirar com `adb exec-out screencap -p`. Guarde ao lado do frame, como `42-01-app.png`: a que veio em outra pasta do repositório sai de lá. Se faltar alguma, compare as que chegaram e peça as outras na mesma resposta.
2. Compare **só as peças `desta`**, com o `telas.json` de antes. Se ele não existe, faça os passos 1 a 3 de "Antes do código". A peça que espera uma resposta, segundo a `nota`, não é diferença.
3. Ponha a foto na largura do frame e olhe, nesta ordem: a peça está lá? O texto é o mesmo? O ícone é o mesmo? A ordem e o alinhamento batem? A cor e o espaço batem? Aponte só o que se nota sem medir. Dado igual ao do exemplo pode estar fixo no código: confira se ele vem do servidor.
4. Das outras peças, veja só se este PR criou alguma `fora` ou `desconhecida`. Ela sai do PR: é de outra parte ou espera uma resposta. A que veio da `dev` está certa.
5. Mostre uma tabela curta: tela, peça, o que o frame tem, o que o app tem e o que fazer. Diferença que vem de uma regra ou do contrato fica como está, e vai para "Decisões" no PR.
6. Corrija o resto, com um ok só, e peça uma foto nova do que mudou.
7. Com tudo conferido, diga que as telas estão prontas para o merge, que é da pessoa, e lembre-a de pôr as fotos na descrição do PR. Ela arrasta a imagem para o texto no GitHub: o `gh` não envia imagem.

## O que esta skill não faz

- Não aponta como erro a peça de outra spec, nem quando está diferente do frame.
- Não leva imagem para o Git: o repositório é público, e `.sura/` fica só nesta máquina. Foto com dado de pessoa real não entra no PR.
- Não altera nem comenta o Figma, e não usa o `send_feedback`, que manda texto para fora.
