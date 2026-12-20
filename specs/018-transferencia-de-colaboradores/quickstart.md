# Como validar: Transferência de colaboradores

Confere a entrega de ponta a ponta. As regras estão no [plan.md](plan.md), na [pesquisa](research.md) e no [modelo de dados](data-model.md).

## Preparação

1. Suba o ambiente local pelo [README da raiz](../../README.md) (ADR-022).
2. Tenha, no banco local:
   - uma propriedade de origem com 12 colaboradores ou mais, em mais de um setor, sendo um bloqueado e um em cadastro pendente;
   - 2 convites pendentes na origem;
   - uma propriedade de destino do mesmo tipo e outra de um tipo sem um dos setores da origem;
   - um colaborador que seja o principal da origem, com outro responsável, e outro sem responsabilidade.
3. Entre com um usuário `admin`. Para os cenários de alcance, use um perfil sem `admin` com `users.users.transfer`.

## Testes automatizados

```bash
python -m ruff check services/users-api/src services/users-api/tests services/org-api/src services/org-api/tests
python -m pytest services/users-api services/org-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/usuarios.openapi.yaml docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml
```

Em `apps/mobile/`, rode também `npx tsc --noEmit`.

## Roteiro

| # | Passo | Resultado esperado | Cobre |
| --- | --- | --- | --- |
| 1 | Tente inativar a origem e toque em **Ver colaboradores** | Abre "Colaboradores vinculados" da propriedade, e não a lista de usuários | DEC-075 q6 |
| 2 | Confira a lista | Nome e cargo, "0 de M selecionados", **Transferir** indisponível, aviso dos 2 convites fora do "M", sem "Selecionar todos" | 1.1, 1.2, 4.2 |
| 3 | Marque 2, busque um terceiro, marque, limpe a busca e carregue mais | "3 de M", com a seleção mantida | Casos de borda |
| 4 | Toque em **Transferir (3)** | Destinos com busca; a propriedade atual desabilitada | 1.3 |
| 5 | Escolha o destino compatível e confirme com dois toques rápidos | Confirmação, andamento e conclusão; uma transferência por pessoa na auditoria | 1.4, 1.5, 1.7 |
| 6 | Volte à lista | Os 3 saíram; cada um tem um vínculo no destino e o anterior no histórico | 1.6, SC-002 |
| 7 | Transfira um lote com o principal da origem e alguém de setor que o destino não tem | Os demais são transferidos; os dois aparecem com nome e motivo | 3.1, 5.1, SC-004 |
| 8 | Com a lista aberta, transfira um selecionado por outra sessão e confirme o lote | Ele aparece como recusado e não sai da propriedade nova | Casos de borda, D2 |
| 9 | Desligue a rede no meio do lote, religue e tente novamente | Transferidos e não processados separados; a nova tentativa não repete quem já foi | 3.2 |
| 10 | Escolha um destino incompatível com todos | Ninguém é transferido, e a tela explica | 5.2 |
| 11 | Repita com o perfil sem `admin`, incluindo alguém de cargo igual | Só esse é recusado | 2.1, SC-003 |
| 12 | Esvazie a origem e inative | Sem bloqueio por colaboradores; os convites são cancelados | SC-005, com a SPEC-010 |

## Medições

- **SC-001**: do detalhe da propriedade à conclusão, com 10 colaboradores, em menos de 2 minutos.
- **D1**: tempo do envio das 10 transferências. Acima de 60 s, leve ao Tech Lead a operação em lote.

Os dois resultados vão na descrição do PR.
