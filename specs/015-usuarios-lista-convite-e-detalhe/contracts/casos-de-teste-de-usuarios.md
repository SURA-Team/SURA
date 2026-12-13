# Casos de teste: Usuários — lista, convite, detalhe e inativação

Esta tabela não substitui o contrato oficial, que é o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml). Ela liga cada cenário de aceite do [spec.md](../spec.md) à camada que o testa (constituição, princípio VI). As tarefas do [tasks.md](../tasks.md) citam o cenário pelo número.

Camadas: **U** unitário (`tests/unit`), **C** contrato (`tests/contract`), **I** integração (`tests/integration`), **J** Jest no aplicativo. Os mocks do aplicativo seguem o contrato (ADR-021).

## Massa

| Nome | Situação |
| --- | --- |
| Adriana | Ativa, Sede Curitiba, com CPF `52998224725`, celular `41999998888` e endereço |
| Bruno | Ativo, Hotel Batel, telefone fixo `4133334444` |
| João | `invited`, `joao.pereira@exemplo.com`, sem nome |
| Bia | `invitation_expired`, sem nome |
| Caio | `registration_pending`, sem nome |
| Davi | `invitation_cancelled` |
| Elisa | `blocked` |
| Fábio | `inactive`, com motivo |
| `leitor` | `users.users.read` sem escopo, sem `users.personalData.read` |
| `leitor-completo` | `users.users.read` e `users.personalData.read` |
| `gerente` | Permissões com escopo `property` no Hotel Batel |

## História 1: lista

| Cenário | Caso | Camada |
| --- | --- | --- |
| 1.1 | Cabeçalho, busca, "Filtros", total, ordem, cards e barra fixa; convidados com o e-mail no lugar do nome e iniciais do e-mail (FR-025) | J |
| 1.2 | "Mostrar mais": 10 por vez, sem repetir, com a contagem; falha mantém os cards e repete só a página (USR 15.05 e 15.14); servidor pagina com `sortBy` e `sortOrder` | J |
| 1.3 | Cada filtro e a combinação; "Convite pendente" numa só consulta com `pendingInvitation`; total exato com João e Bia, inclusive em mais de uma página; contagem prévia em "Ver N usuários"; chips | U, C, I, J |
| 1.4 | Período invertido: mensagem, bordas e nenhuma consulta; 400 no servidor | C, J |
| 1.5 | Sem `status`: Davi e Elisa aparecem e Fábio não; `status=inactive`: só Fábio | C, I, J |
| 1.6 | `gerente` com busca, com cada filtro e com `pendingInvitation`: ninguém fora do Hotel Batel, e o total também não conta | C, I |
| 1.7 | Carregando, vazio, nenhum resultado, erro, sem internet e sem permissão, com a ação de cada um e sem nome técnico | J |
| 1.8 | `leitor` busca `pereira@`: nenhum resultado e total 0; `leitor-completo` encontra João. O e-mail do próprio solicitante também não é comparado | U, C, I, J |
| FR-026 | Itens com `maskedCpf`, `maskedEmail` e `maskedPhone` e sem `cpf`, `email` e `phone` para `leitor`; o contrário para `leitor-completo`; o próprio item sempre completo | U, C |

## História 2: convite

| Cenário | Caso | Camada |
| --- | --- | --- |
| 2.1 | Etapa única, cinco campos e barra fixa, sem "Rascunho salvo" (DEC-099) | J |
| 2.2 | Escopo `property`: propriedade travada; `sector`: propriedade e setor travados; sem escopo: nada; concessões somadas; aviso | J |
| 2.3 | Folha do cargo só com os ativos do setor; "Confirmar" aplica, e fechar não muda | J |
| 2.4 | Cada erro junto ao campo, nada enviado; recusa do servidor em `details.field` | J |
| 2.5 | Ano diferente: pop-up; "Confirmar e enviar" envia uma vez; "Revisar data" não envia | J |
| 2.6 | Os três 409 com a mensagem, os dados mantidos e "Ver convites pendentes"; sem ação de reativar | J |
| 2.7 | "Enviando convite…", campos e botões bloqueados, sem segundo envio | J |
| 2.8 | 503: alerta com "Tentar novamente"; sem internet: faixa, "Enviar convite" desabilitado; a repetição envia os mesmos dados uma vez | J |
| 2.9 | Resumo e as duas saídas só depois do 201 | J |
| 2.10 | Sair com alterações (espera a DEC A) | J |
| 2.11 | Sem permissão e 403 do servidor: pop-up sem nome técnico | J |

## História 3: detalhe

| Cenário | Caso | Camada |
| --- | --- | --- |
| 3.1 | Resumo, grupos, "Inativar usuário" no fim; sem gestor, a linha não aparece; `phone` na resposta | C, J |
| 3.2 | Adriana e Bruno para `leitor`: os três mascarados, sem `address`, `cpf`, `email` nem `phone` em nenhum ponto do corpo, nem em `invitation.invitedBy` | U, C, J |
| 3.3 | Fábio: aviso, contato e motivo, sem vínculo, sem endereço e sem ações; sem botão de reativar | C, J |
| 3.4 | Inexistente e fora do escopo: a mesma tela; 403 igual nos dois casos para `gerente` | C, J |
| 3.5 | Carregando, erro e sem internet, com "Tentar novamente" | J |
| 3.6 | Nenhuma ação de editar; "Transferir usuário" conforme a permissão e a situação | J |
| 3.7 | A própria pessoa sem a permissão: completos | U, C, J |
| Regressão | `getMyProfile`, `inviteUser`, `listInvitations`, `resendInvitation`, `cancelInvitation` e `transferUser` continuam com `email` | C |

## História 4: inativação

| Cenário | Caso | Camada |
| --- | --- | --- |
| 4.1 | Resumo, motivo e barra fixa | J |
| 4.2 | Motivo vazio ou só espaços: campo indicado, sem pop-up e sem envio | J |
| 4.3 | Pop-up com "Sim, inativar usuário" e "Manter ativo"; nada enviado antes | J |
| 4.4 | "Inativando…" e tela bloqueada | J |
| 4.5 | Pop-up de concluído e "Voltar para usuários" só depois do 200 | J |
| 4.6 | `USER_IS_LAST_PROPERTY_MANAGER`: bloqueio com o nome da propriedade | J |
| 4.7 | 503: "A inativação não foi concluída", com repetição; sem internet: faixa; a repetição não pede nova confirmação | J |
| 4.8 | `USER_ALREADY_INACTIVE`: "Voltar aos detalhes" | J |
| 4.9 | Sair com motivo ou escolha de principal: descartar | J |
| 4.10 | Sem permissão: pop-up sem nome técnico | J |
| 4.11 | `USER_IS_PRIMARY_PROPERTY_MANAGER`: um bloco por propriedade só depois do primeiro envio; escolha obrigatória; reenvio com `primaryManagers` | J |
| 4.12 | `USER_ADMIN_MINIMUM` e 403 com a permissão: textos do FR-028 e "Entendi"; permissões recarregadas no 403 | J |
| FR-026 (D5) | Resposta de `inactivateUser` para quem não tem `users.personalData.read`: `maskedEmail` e sem `email` (espera o complemento do ADR-055) | C |

As recusas 4.6, 4.8, 4.11 e 4.12 já têm teste de contrato e de integração no `users-api` (`test_inactivation_contract.py`, `test_PostgresInactivationPropertyManagers.py` e `test_PostgresAdminMinimum.py`): o servidor não muda nelas. O mesmo vale para o caso de borda do convite cancelado, que é aceito de novo (`test_novo_convite_para_convite_cancelado_reaproveita_o_registro`, em `test_invitation_contract.py`).
