---
name: "sura-homologar"
description: "Prepara e fecha a homologação de um grupo de specs do SURA: monta o roteiro da jornada em 15 a 20 passos, cria a tarefa do QA, transforma problema em ajuste e conclui as specs. Use quando a última parte do grupo entrar na dev, ou quando o QA terminar uma jornada."
argument-hint: "O grupo, como chat. Para fechar: o grupo e o resultado"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# Homologar a jornada do grupo

O QA é uma pessoa só. Ela percorre **uma jornada por vez**, de ponta a ponta, e detalha só o que é risco alto. O que os testes automáticos já provam não volta para ela. As regras estão em "Homologação", no `AGENTS.md`.

## Montar o roteiro

1. **Veja se o grupo fechou:** `python3 scripts/sura_proximo.py qa`. As specs dele estão em `specs/mapas/<grupo>.md`; sem mapa, confirme a lista com o Tech Lead. Se faltam partes e a versão vai sair antes, a jornada cobre só o que já dá para usar. As specs 001 a 041 não aparecem no script nem têm a coluna "Risco": elas fecharam quando o PR entrou na `dev`, e o `quickstart.md` delas ajuda a montar os passos.
2. **Veja se o QA já tem uma jornada aberta:** `buscar_tarefas` com `busca: "Jornada"` e `somente_abertas: true`. Se tem, esta fica com o Tech Lead.
3. **Leia** as histórias e os cenários do `spec.md` de cada spec, a coluna "Risco" do `tasks.md` e "Como conferir" nos PRs que entraram. Copie os nomes dos botões e as mensagens do código do app, para o roteiro dizer o que a pessoa vai ver. Texto certo não garante passo certo: veja também no código quando a lista se atualiza, para onde o voltar leva e quando o aviso não aparece.
4. **Escreva um roteiro só**, com começo, meio e fim, como um dia de trabalho. Cada história que tem tela aparece pelo menos uma vez, pelo caminho principal.
5. **Fica o que só uma pessoa vê:** o caminho principal, o aviso que chega ao celular, a troca de conta e, uma vez, duas pessoas mudando o mesmo item, se a spec fala disso. **Sai** o que o teste automático cobre melhor: variação, limite de campo, erro do servidor e falta de internet.
6. **De 15 a 20 passos, com até 3 ações em cada um, e até 45 minutos, contando as esperas.** Ação é cada toque, texto digitado ou troca de conta. Para estimar, conte 30 segundos por passo, 15 por ação e 2 minutos por troca de conta. Passou disso, divida as histórias em duas jornadas, e as specs só fecham depois das duas. Se um passo depende da hora, diga quanto esperar e ponha outros passos na espera.
7. **Detalhe o risco alto** num bloco no fim, dentro do total e com a numeração seguida. O que é risco alto está em "Branches e pull requests", no `AGENTS.md`. Teste também o que **não** pode acontecer. Busca vazia pode ser só busca quebrada: mostre que a mesma ação acha o que a pessoa pode ver.

Use este formato, sem termo técnico:

```markdown
# Jornada: <grupo>

**Specs**: SPEC-042 e SPEC-044 · **Tempo**: cerca de 40 minutos, com as esperas
**Antes de começar**: quantos celulares, onde está o app, que contas usar, pelo papel, e o que já precisa existir

| Nº | Quem | Faça | Deve aparecer |
| --- | --- | --- | --- |
| 1 | Recepcionista | Em Conversas, toque em Nova conversa e escolha a camareira. | A conversa abre vazia, com o nome dela no alto. |

## Risco alto

| Nº | Quem | Faça | Deve aparecer |
| --- | --- | --- | --- |

**Não precisa testar**: o que os testes automáticos cobrem e o que não tem tela, em uma linha.
**Achou algo?** Comente nesta tarefa o número do passo, o que apareceu e uma foto, sem dado de pessoa real. Passou tudo? Comente "passou".
```

8. **Mostre ao Tech Lead**, antes do roteiro e em até 10 linhas:
   - o que ele precisa deixar pronto: o app de teste, as contas e os dados. Se você não sabe onde ficam, pergunte. Nunca escreva senha nem e-mail no roteiro;
   - o defeito que você já achou lendo o código, com a recomendação. Ele vira ajuste antes da jornada, ou entra no passo com "já sabemos, não anote";
   - a história que ficou de fora e o motivo;
   - o item ainda aberto no `tasks.md` das specs: sem ele resolvido, elas não fecham;
   - o que você só leu no código e pode ser diferente no celular.
9. **Sem lacuna no roteiro e com um ok só**, crie a tarefa no Suricato, na lista Specs, com o título `Jornada — <grupo>`, o roteiro na descrição e o QA como responsável, ou o Tech Lead, se for o caso do passo 2. Sem a conexão, entregue o texto para a pessoa colar.

## Fechar a jornada

1. **Leia os comentários da tarefa** (`ver_tarefa`) e pergunte só o que faltar: qual passo falhou e o que apareceu.
2. **Cada problema vira um ajuste.** Antes, veja se já existe um igual. A tarefa diz o quê, onde e pronto quando, com o passo e a foto, e pede o teste automático que o teria pegado. Só é spec se a correção muda o contrato ou o dado salvo, ou se cria uma permissão.
3. **Diga se segura a versão.** Só segura se atingir login, permissão ou perda de dado, ou se impedir a jornada. O resto entra depois.
4. **Algo segurando?** As specs continuam em "Em validação". Depois da correção, diga a partir de que passo repetir, porque um depende do outro.
5. **Nada segurando?** Confira se o `tasks.md` de cada spec não tem item aberto e, com um ok só, conclua a tarefa da jornada e as specs do grupo no Suricato.

## O que esta skill não faz

- Não aprova no lugar do QA nem conclui spec sem o resultado dele.
- Não pede ao QA para revisar código.
- Não altera tarefa de outra pessoa sem o ok.
