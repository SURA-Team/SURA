# Guia de validação: Usuários — lista, convite, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Casos de teste**: [contracts/casos-de-teste-de-usuarios.md](contracts/casos-de-teste-de-usuarios.md)

Roteiro para conferir, de ponta a ponta, que a entrega atende aos cenários de aceite. As regras ficam no contrato e no [modelo de dados](data-model.md).

## Pré-requisitos

- Dependências locais no ar pelo Docker Compose, conforme o [README](../../README.md) e o ADR-022; `auth-api`, `users-api` e `org-api` rodando. Não há migração.
- Pessoas de teste: um `admin`; uma pessoa com `users.users.read` e sem `users.personalData.read`; uma com `users.users.read`, `users.invitations.create` e as leituras de Estrutura Organizacional no escopo `property`; uma com `users.users.inactivate`. No MVP só existe o perfil `admin`: crie os outros perfis em `createRole`, no ambiente local.
- Um usuário em cada situação, com celular, com telefone fixo e sem telefone.

## Verificações automáticas

```bash
python -m ruff check services/users-api/src services/users-api/tests
python -m pytest services/users-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
npx --yes @redocly/cli@latest lint usuarios autenticacao-e-acessos
```

O contrato de Autenticação e Acessos já tinha dois avisos de componente sem uso antes desta spec.

## Roteiro manual

| Passo | Ação | Resultado esperado |
| --- | --- | --- |
| 1 | Abrir a lista como `admin` e tocar em "Mostrar mais 10" | Mais 10 cards e contagem atualizada (USR 15.01 e 15.05) |
| 2 | Filtrar por "Convite pendente" | Convidados e expirados juntos, com o total exato, numa só requisição |
| 3 | Filtrar por "Todos" e depois por "Inativo" | Sem inativos, com convite cancelado e bloqueado; depois, só inativos |
| 4 | Informar "De" maior que "Até" | "A data inicial não pode ser depois da final", sem filtrar |
| 5 | Como a pessoa sem `users.personalData.read`, buscar um trecho do e-mail de outra | Nenhum resultado. No corpo da resposta da lista e do detalhe não há `email`, `cpf` nem `phone` de outra pessoa |
| 6 | A mesma pessoa abre o próprio detalhe | Dados completos |
| 7 | Abrir o convite com escopo `property` e com escopo `sector` | Campos travados e preenchidos, com o aviso |
| 8 | Enviar com cada erro do cenário 2.4 e com cada e-mail já usado do 2.6 | Mensagem no campo, dados mantidos |
| 9 | Derrubar o `users-api` e enviar; depois, desligar a internet do aparelho e enviar | USR 15.34 e USR 15.35; ao repetir, um convite só |
| 10 | Abrir um usuário ativo, um inativo e um identificador inexistente | USR 15.36, 15.38 e 15.42 |
| 11 | Inativar com motivo | Confirmação, "Inativando…" e resultado, com "Voltar para usuários" |
| 12 | Inativar o principal de duas propriedades | Depois do primeiro envio, dois blocos "Novo principal"; com a escolha, conclui |
| 13 | Inativar o último responsável, um administrador com só dois ativos e alguém com cargo igual ou acima | Bloqueios com "Entendi", nada muda |
| 14 | Comparar cada tela com o frame, em 390 px | Uma linha por frame na descrição do PR |
| 15 | Achar um usuário pelo nome e por filtro | Até 3 interações (SC-006). Cronometrar um convite válido: até 2 minutos (SC-002) |
