# Guia de validação: Histórico de propriedades, setores e cargos

Como conferir a entrega de ponta a ponta. Ambiente local: [README da raiz](../../README.md) e [ADR-022 — Ambiente de desenvolvimento local](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md). A correspondência entre cenário e teste está em [Casos de teste](contracts/casos-de-teste.md).

## Verificações automáticas

```bash
python -m ruff check services/org-api/src services/org-api/tests
python -m pytest services/org-api
ORG_TEST_POSTGRES_URL=<banco de teste> python -m pytest services/org-api/tests/integration
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml
```

Os testes de integração apagam e recriam o esquema do banco informado: use um banco só de teste.

## Passo a passo com a API

Com o Administrador e os dados do `seed_local`:

1. Edite o telefone e os responsáveis de uma propriedade. O histórico da propriedade traz `updated` e `managersChanged`, com o mesmo instante e os nomes.
2. Edite de novo com um `If-Match` antigo. A resposta é 412, e o histórico não muda.
3. Troque os responsáveis de um setor na propriedade. O item aparece no histórico do setor naquela propriedade, e não no do setor.
4. Retire um setor de um tipo de propriedade. Cada propriedade do tipo e o setor ganham `linksChanged`; os responsáveis encerrados vêm com `origin` `sectorRemovedFromType`.
5. Transfira um responsável para outra propriedade. O encerramento aparece com `origin` `userTransferred`.
6. Pare o `users-api` e edite o nome de um cargo com um usuário de permissão sem escopo. A edição conclui, e o item fica com `actor.name` nulo.
7. No banco, com o usuário da aplicação, tente `UPDATE`, `DELETE` e `TRUNCATE` em `structure_history_entries`. Os três são recusados.
8. Exporte o histórico do setor na propriedade com filtro de ação. O CSV abre em planilha, com uma linha por campo alterado, e o log traz `PropertySectorHistoryExported`.

## Passo a passo no aplicativo

1. Com o Administrador, abra o detalhe de uma propriedade, de um setor e de um cargo: o bloco mostra até 5 alterações e leva ao histórico completo.
2. Filtre por período e ação, limpe o filtro e toque em "Mostrar mais".
3. Digite o período com o fim antes do início: o erro aparece, e nenhuma consulta sai.
4. Com Recursos Humanos, abra os mesmos detalhes: o bloco e "Ver histórico" não aparecem.
5. Edite a mesma propriedade em dois aparelhos: no segundo, "Ver alterações" mostra os campos, o descarte pede confirmação e a revisão destaca os campos em conflito.

Cada tela é conferida com o frame da spec antes de pedir a revisão do PR, e o resultado vai na descrição do PR.
