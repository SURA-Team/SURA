# Guia de validação: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04, revista em 2026-12-07 (DEC-045) em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`) e em 2026-12-13 (frames VINC 08.xx e DEC-064)

Este guia mostra como conferir que a funcionalidade está pronta. As regras e os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); o estado das telas, no [modelo de dados](data-model.md).

## Pré-requisitos

- Dependências do aplicativo instaladas em `apps/mobile/`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md).
- Modo de mock do aplicativo, conforme [`apps/mobile/docs/mocks.md`](../../apps/mobile/docs/mocks.md), para todos os cenários.
- Para o modo API dos bloqueios de retirada (cenário 7 da história 1 e cenário 5 da história 2): merge da SPEC-010 na `dev`, novo merge da `dev` nesta branch e o ambiente local do [README.md](../../README.md) com o `org-api` e o `users-api` (ADR-022).
- Para os cenários 1 e 2 da história 4: merge da SPEC-006, da SPEC-007 e da SPEC-014 na `dev` e novo merge nesta branch.

## 1. Testes automatizados

Em `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

Resultado esperado: tudo verde, incluindo os testes de `src/features/links/__tests__/` com as tabelas das seções 1 a 5 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), e os testes do cadastro de setor e de cargo com o parâmetro `origin=links`.

Não há mudança no `org-api`; a suíte dele não precisa rodar por esta spec.

## 2. Roteiro no aplicativo (modo de mock)

Entre com um usuário `admin` do mock e abra **Vínculos**.

| # | Passo | Resultado esperado | Frame |
| --- | --- | --- | --- |
| 1 | **Propriedades** | Sede e Hotéis com "N setores" e "Pode editar", sem quantidade de propriedades | VINC 08.01 |
| 2 | Abrir **Hotéis** | Todos os setores ativos, cada um com "Hotéis", "Sede" ou "Hotéis e Sede", com os do tipo marcados; "X de Y selecionados"; **+ Adicionar setor** no fim da lista | VINC 08.06 |
| 3 | Marcar **Qualidade** e **Tecnologia** | Selo "Adicionado" nas duas; "X+2 de Y selecionados"; **Salvar alterações (2)**; nada gravado ainda | VINC 08.07 |
| 4 | Tocar em **+ Adicionar setor** e cancelar o cadastro | Volta à seleção com as duas marcas e sem nada novo marcado | — |
| 5 | Tocar em **+ Adicionar setor** e cadastrar um setor | Volta à seleção com o setor novo marcado, com os selos "Adicionado" e "Novo", "Setor cadastrado e marcado. Salve para aplicar." e **Salvar alterações (3)**; nada gravado ainda | VINC 08.13 |
| 6 | Tocar em **Cancelar** | **Descartar alterações?**; **Continuar editando** mantém a seleção | VINC 08.18 |
| 7 | **Limpar seleção** e salvar | "0 de Y"; selo "Retirado" nos setores que eram do tipo; "Marque pelo menos um setor para salvar."; nada enviado | VINC 08.11 |
| 8 | Remarcar os setores do tipo e **Qualidade**, e salvar | "A mudança vale para todas as propriedades deste tipo", com **Salvar alterações** e **Voltar** | VINC 08.08 |
| 9 | **Salvar alterações** no aviso | "Salvando…" no botão; "Alterações salvas." num aviso acima da barra, que some sozinho; nenhum selo; **Salvar alterações** desabilitado | VINC 08.09 e 08.10 |
| 10 | Mudar uma marca e tocar em **Voltar** do cabeçalho | **Descartar alterações?** com **Sim, descartar** | VINC 08.18 |
| 11 | Retirar **Recepção** de Hotéis e salvar | "Não é possível retirar o setor", com as propriedades e "N pessoas" em linhas, "Convites pendentes não impedem: eles serão cancelados ao retirar." e só **Entendi**; lista sem mudança | VINC 08.20 |
| 12 | Abrir **Sede**, marcar **Qualidade** e salvar (o mock simula outra pessoa incluindo Qualidade antes) | "Esta lista foi alterada" e **Atualizar e revisar**; atualizada, a lista já traz Qualidade marcada, e a nova tentativa grava | VINC 08.19 |
| 13 | Em **Sede**, retirar **Jurídico** e salvar (o mock responde 503) | "Serviço indisponível", com **Tentar novamente**, que repete a gravação sem mostrar de novo o aviso de alcance; seleção mantida | VINC 08.21 |
| 14 | Nenhum setor ativo cadastrado: não reproduzível no modo de mock; coberto por `link-property-type-sectors.test.js` | "Nenhum setor ativo cadastrado" com **Adicionar setor** | VINC 08.15 |
| 15 | **Setores**: rolar a lista, tocar em **Mostrar mais** e buscar um termo inexistente | 10 setores por vez; "Nenhum setor encontrado" com **Limpar busca**; **Adicionar setor** continua na barra fixa | VINC 08.23 e 08.26 |
| 16 | Abrir **Recepção** | Todos os cargos ativos do catálogo, só com o nome, com os do setor marcados, "X de Y selecionados", sem **Limpar seleção** | VINC 08.29 |
| 17 | Retirar **Recepcionista** e salvar | Selo "Retirado"; "Não é possível retirar o cargo", com "N pessoas ativas" em linhas, a nota dos convites e só **Entendi** | VINC 08.30 e 08.41 |
| 18 | **+ Adicionar cargo** e cadastrar um cargo com um perfil | Volta à seleção com o cargo marcado, com "Adicionado" e "Novo", e "Cargo cadastrado e marcado. Salve para aplicar." | VINC 08.34 |
| 19 | Abrir **Copa**, desmarcar todos os cargos e salvar | "O setor vai ficar sem cargos", com **Salvar mesmo assim** e **Voltar**; **Voltar** mantém a seleção sem gravar; **Salvar mesmo assim** recebe 503 do mock e mostra "Serviço indisponível" | VINC 08.31 |
| 20 | **Cargos**: abrir **Concierge** | "Cargo superior — Concierge"; "Árvore de cargos" com os cargos acima, "Este cargo" e os de baixo; o campo "Cargo superior" com a ajuda; a nota "Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais."; o bloco de perfis abaixo | VINC 08.50 |
| 21 | Tocar no campo "Cargo superior", escolher outro cargo e **Confirmar** | Folha "Escolha quem fica acima", sem o próprio cargo nem os de baixo e com "Sem cargo superior"; a árvore já mostra a escolha; **Salvar alterações (1)** | VINC 08.51 e 08.52 |
| 22 | Salvar e voltar à lista | "Alterações salvas." no aviso da tela; a lista mostra o novo cargo superior | VINC 08.54 |
| 23 | Ciclo no cargo superior: não reproduzível no modo de mock, porque a folha já esconde os cargos de baixo e o ciclo só acontece se outra pessoa mudar a árvore depois da carga. Coberto por `link-job-title-parent.test.js` (T043 e T107); registre assim na descrição do PR | Mensagem no campo; escolha mantida; salvar desabilitado | VINC 08.55 |
| 24 | Entrar com `gestor@sura.test` e abrir **Propriedades** → **Hotéis** | "Só ver" nos cards; "Você pode ver, mas não editar, os setores deste tipo."; caixas desabilitadas, sem barra, sem **Limpar seleção** e sem "+ Adicionar" | VINC 08.02 e 08.12 |
| 25 | Permissões parciais (edita sem poder cadastrar): as contas do mock não as reproduzem; cobertas por `link-property-type-sectors.test.js` e `link-sector-job-titles.test.js` | Seleção editável, sem "+ Adicionar" | VINC 08.06 e 08.29 |
| 26 | Sem internet na gravação: não reproduzível no modo de mock, que não usa a rede; coberto pelos testes das três telas e conferido no modo API (seção 3) | "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar.", com **Tentar novamente** | VINC 08.22, 08.43 e 08.61 |

## 3. Roteiro no modo API (depois da SPEC-010)

Repita os passos 9, 11, 12, 17 e 22 com o `org-api` e o `users-api` locais e confira:

- convite pendente sem usuário ativo não bloqueia a retirada;
- com o `users-api` parado, a retirada recebe 503 e a tela mostra "Serviço indisponível", sem perder a seleção;
- sem internet, a tela mostra "Sem internet. …" e, quando a internet volta, **Tentar novamente** grava.

## 4. Verificação manual dos detalhes visuais

Confira contra os frames do `spec.md` a barra fixa sobre a área segura inferior (Android e iOS), o "+ Adicionar" como botão de texto no fim da lista, a caixa de seleção à direita e os selos de cada linha (VINC 08.07 e 08.11), o aviso escuro acima da barra (VINC 08.10, 08.13 e 08.34), a posição de **Limpar seleção**, a barra fixa nos estados carregando, vazio e erro e a ausência dela no sem permissão (VINC 08.14 a 08.17), a árvore e a folha do cargo superior (VINC 08.50 e 08.51) e o erro no campo (VINC 08.55). Registre o resultado na descrição do PR, sem prints.
