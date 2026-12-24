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

1. **Veja se o grupo fechou:** `python3 scripts/sura_proximo.py qa`. Se faltam partes e a versão vai sair antes, a jornada cobre só o que já dá para usar. Diga o que ficou de fora.
2. **Veja se o QA já tem uma jornada aberta:** `buscar_tarefas` com `busca: "Jornada"` e `somente_abertas: true`. Se tem, a próxima é do Tech Lead.
3. **Leia** as histórias e os cenários do `spec.md` de cada spec do grupo, a coluna "Risco" do `tasks.md` e a parte "Como conferir" dos PRs que entraram.
4. **Escreva uma história só**, com começo, meio e fim, como a pessoa usaria o app num dia de trabalho. Cada história de cada spec aparece pelo menos uma vez. Prefira um passo que prove duas coisas a dois passos.
5. **De 15 a 20 passos.** Se passar disso, tire o que um teste automático já cobre, a começar pelo que tem menos risco. Se ainda passar, divida em duas jornadas.
6. **Detalhe o risco alto** num bloco à parte, dentro do total: login, permissão, dado pessoal e exclusão. Teste também o que **não** pode acontecer: quem não tem a permissão não vê.

Use este formato, sem termo técnico:

```markdown
# Jornada: <grupo>

**Specs**: SPEC-042 e SPEC-044 · **Tempo**: cerca de 30 minutos
**Antes de começar**: como abrir o app e que usuários de teste usar, pelo papel (gerente, recepcionista)

| Nº | Quem | Faça | Deve aparecer |
| --- | --- | --- | --- |

## Risco alto

| Nº | Quem | Faça | Deve aparecer |
| --- | --- | --- | --- |

**Não precisa testar**: o que os testes automáticos já cobrem, em uma linha.
**Achou algo?** Anote o número do passo, o que apareceu e uma foto.
```

Nunca escreva senha, e-mail nem dado de pessoa real no roteiro. Diga onde o QA encontra o acesso.

7. **Mostre o roteiro** a quem pediu e, com um ok só, crie a tarefa no Suricato, na lista Specs, com o título `Jornada — <grupo>`, o roteiro na descrição e o QA como responsável. Sem a conexão, entregue o texto para a pessoa colar.

## Fechar a jornada

1. Pergunte o resultado, se a pessoa não disse: quais passos falharam e o que apareceu.
2. **Cada problema vira um ajuste.** Antes, veja se já existe um igual. A tarefa diz o quê, onde e pronto quando, com o número do passo e a foto. Se o problema mexe em contrato, dado salvo ou permissão nova, é spec, e não ajuste.
3. **Diga se segura a versão.** Só segura se atingir login, permissão ou perda de dado, ou se impedir a jornada. O resto entra depois.
4. **Nada segurando?** Com um ok só, conclua a tarefa da jornada e as specs do grupo no Suricato. **Algo segurando?** Elas continuam em "Em validação", e a pessoa repete só os passos que falharam depois da correção.
5. O ajuste que corrige um problema leva o teste automático que o teria pegado. Escreva isso no "pronto quando" dele.

## O que esta skill não faz

- Não aprova no lugar do QA nem conclui spec sem o resultado dele.
- Não pede ao QA para revisar código.
- Não altera tarefa de outra pessoa sem o ok.
