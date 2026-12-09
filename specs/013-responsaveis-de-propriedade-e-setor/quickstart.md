# Guia de validação: Responsáveis de propriedade e de setor

**Spec**: [spec.md](spec.md) | **Casos de teste**: [contracts/casos-de-teste-dos-responsaveis.md](contracts/casos-de-teste-dos-responsaveis.md)

Roteiro para conferir, de ponta a ponta, que a entrega atende aos cenários de aceite. As regras ficam nos contratos e no [modelo de dados](data-model.md); aqui só ficam os passos e o resultado esperado.

## Pré-requisitos

- Dependências locais no ar pelo Docker Compose, conforme o [README](../../README.md) e o ADR-022.
- `org-api` e `users-api` rodando localmente, com as migrações aplicadas (`alembic upgrade head` em cada serviço).
- Um usuário com o perfil `admin` e pelo menos três candidatos a responsável (`structures.properties.manage`).

## Verificações automáticas

```bash
python -m ruff check services/org-api/src services/org-api/tests services/users-api/src services/users-api/tests
python -m pytest services/org-api
python -m pytest services/users-api
npm --prefix apps/mobile test
```

Todos verdes. Os casos de cada cenário estão na tabela de casos de teste.

## Roteiro manual

| Passo | Ação | Resultado esperado |
| --- | --- | --- |
| 1 | Migrar uma base com propriedades já cadastradas | Cada propriedade ativa tem um responsável principal, igual ao antigo `managerId`; as inativas ficam sem responsáveis |
| 2 | Cadastrar uma propriedade com dois responsáveis, um principal | Detalhe com os dois e o principal em destaque; card da lista com o principal |
| 3 | Tentar cadastrar com 6 responsáveis, sem principal ou com um não candidato | 400 em `managers`, nada gravado |
| 4 | Editar: trocar o principal e manter o anterior como adicional | Uma só edição. O `managersChanged` no histórico aparece com a SPEC-012 (T033) |
| 5 | Editar com a versão antiga aberta em outra tela | Conflito de edição (412) |
| 6 | Inativar e reativar a propriedade com dois responsáveis novos | Inativa sem responsáveis; reativada com os novos, os antigos não voltam |
| 7 | Transferir um adicional da propriedade X para Y | Sai de X e aparece como adicional em Y |
| 8 | Transferir o principal de X, que tem outro responsável, sem escolher o novo | 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` com os responsáveis que ficam; repetir com `primaryManagers` conclui |
| 9 | Transferir o único responsável de X | 409 `USER_IS_LAST_PROPERTY_MANAGER`, nada muda |
| 10 | Transferir para uma propriedade com 5 responsáveis | Transferência concluída, aviso `PROPERTY_MANAGERS_LIMIT_REACHED`, sem entrar no destino |
| 11 | Transferir um usuário da sede que responde por dois hotéis | Os dois hotéis continuam com ele |
| 12 | Inativar um usuário que é adicional em duas propriedades | Inativação concluída; ele sai das duas |
| 13 | Derrubar o `org-api` e transferir | 503, vínculo inalterado |
| 14 | Consultar o detalhe do usuário transferido | O gestor derivado é o principal da propriedade de destino |
