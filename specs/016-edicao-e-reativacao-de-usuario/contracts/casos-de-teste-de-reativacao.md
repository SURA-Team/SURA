# Casos de teste: Edição e reativação de usuário

Esta tabela não substitui os contratos oficiais, que são o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) (`reactivateUser`) e o [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) (`issueTemporaryPassword`, `login`, `forgotPassword` e `resetPassword`). Ela liga cada cenário de aceite do [spec.md](../spec.md) à camada que o testa (constituição, princípio VI). As tarefas do [tasks.md](../tasks.md) citam o cenário pelo número.

Camadas: **U** unitário, **C** contrato, **I** integração (`tests/unit`, `tests/contract` e `tests/integration` de cada serviço); **J** Jest no aplicativo. Os mocks do aplicativo seguem o contrato (ADR-021).

## Massa

| Nome | Situação |
| --- | --- |
| Fábio | `inactive`, inativado com o motivo "Desligamento", com o vínculo antigo Sede Curitiba · Recepção · Recepcionista ainda gravado, com o perfil `recepcao` e o `admin`, e com a senha definitiva na Auth API |
| Gil | `inactive`, ex-responsável principal do Hotel Batel (responsabilidade encerrada na inativação) |
| Bia | `inactive`, inativada antes de concluir o autocadastro: sem nome nem CPF |
| Adriana | `active` |
| `reativador` | `users.users.reactivate` e `users.users.read` sem escopo, sem `users.personalData.read` |
| `reativador-completo` | `users.users.reactivate`, `users.users.read` e `users.personalData.read`, sem escopo |
| `leitor` | `users.users.read` sem escopo, sem `users.users.reactivate` |
| Cargo `camareira` | Com o perfil `governanca` |
| Cargo `sem-perfil` | Sem perfil vinculado |

## História 1: reativar

| Cenário | Caso | Camada |
| --- | --- | --- |
| 1.1 | `reativador` reativa Fábio no Hotel Batel · Governança · Camareira: 200 com `ReactivationEnvelope` (`status` `active`, vínculo com nomes, sem `email`, `cpf`, `phone` e `address`); depois, `getUser` mostra `active` e só o vínculo novo; no aplicativo, USR 16.04, 16.05, 16.07, 16.08 e 16.09 nessa ordem | C, I, J |
| 1.2 | Fábio reativado com o mesmo vínculo de antes: a linha antiga vai para o histórico e a nova é outra; Gil reativado não volta a responsável (nenhuma chamada a Estrutura para responsáveis) | U, I |
| 1.3 | Reativação concluída: `user_reactivations` com `previous_status` `inactive`, `new_status` `active` e `confirmed_at`; eventos `UserReactivationRequested` e `UserReactivated` com o antes e o depois, sem CPF, endereço, e-mail ou senha | U, I |
| 1.4 | Fábio entra com a senha anterior: `AUTH_LOGIN_FAILED`; com a temporária: sessão com `passwordChangeRequired: true`; troca a senha e entra; perfis = `governanca`, sem `admin`; `forgotPassword` do reativado com a temporária vencida envia o código; o convidado sem senha definitiva não recebe código, e o que já trocou a temporária recebe, os dois com a resposta da conta inexistente | U, C, I |
| 1.5 | Bia reativada: 200 com `status` `registration_pending` e sem `name`; `new_status` e auditoria com `registration_pending`, sem aviso ao Chat; a retomada e a repetição devolvem a mesma situação; depois da troca da senha, `completeMyRegistration` a passa a `active`; no aplicativo, o detalhe mostra "Cadastro pendente", e o primeiro acesso leva ao autocadastro | U, C, I, J |

## História 2: recusas

| Cenário | Caso | Camada |
| --- | --- | --- |
| 2.1 | Reativar Adriana: 409 `USER_INVALID_STATE`, nada muda, a Auth API não é chamada; no aplicativo, USR 16.12 | C, J |
| 2.2 | Corpo sem `officialLink`, campo desconhecido, sem `Idempotency-Key`, propriedade inativa, setor fora do tipo, cargo de outro setor: 400 com `details.field`; cargo `sem-perfil`: 409 `JOB_TITLE_WITHOUT_ROLES`; Fábio continua inativo; no aplicativo, USR 16.10 e 16.11 | U, C, J |
| 2.3 | `leitor` reativa: 403 `FORBIDDEN` com `requiredPermission` `users.users.reactivate`; `users.users.reactivate` só com escopo (concessão inválida no catálogo) também 403; no aplicativo, detalhe do inativo sem o botão e USR 16.15 sem o nome técnico | C, J |
| 2.4 | Auth API fora: 503, Fábio continua inativo, com o vínculo e os perfis de antes; repetir com a mesma chave conclui uma vez só, com um evento `UserReactivated`; Estrutura fora: 503 sem gravar nada; repetir com a mesma chave depois de concluída devolve o mesmo 200 sem novo efeito; mesma chave com outro vínculo: 409 `IDEMPOTENCY_KEY_REUSED`; outra chave com pendente: a pendente é substituída; no aplicativo, USR 16.13 e 16.16, com a repetição usando a mesma chave | U, C, I, J |
| 2.5 | `reativador` sem vínculo próprio reativa Fábio para um cargo acima do dele, em outra propriedade: 200; a árvore de cargos não é consultada | U, C |

## História 3: pontos de entrada

| Cenário | Caso | Camada |
| --- | --- | --- |
| 3.1 | Convite para o e-mail de Fábio: aviso do USR 15.30; `reativador-completo` vê "Reativar usuário" depois da busca, e o toque abre o detalhe de Fábio; `reativador` (sem o e-mail no item) e `leitor` não veem o botão; falha da busca: sem o botão | J |
| 3.2 | Detalhe de Fábio: `reativador` vê "Reativar usuário" no fim e o toque abre o formulário (USR 16.04); `leitor` não vê; usuário ativo nunca tem o botão | J |
| 3.3 | Detalhe de qualquer usuário sem "Editar", com "Transferir" e "Inativar" conforme a SPEC-015; `PATCH` e `PUT` em `/users/{id}` não são aceitos | C, J |

## E-mail da reativação

| Caso | Camada |
| --- | --- |
| Assunto "Seu acesso ao S.U.R.A. foi reativado", título, textos, rótulos, link de download e aviso de segurança da seção "E-mail da reativação" do `spec.md`, em HTML e em texto | U |
| Nenhuma ocorrência de "convite", do vínculo novo nem de quem reativou; sem o passo do autocadastro | U |
| `issueTemporaryPassword` com `purpose: reactivation` envia este e-mail; sem corpo ou com `invitation`, o do convite | U, C |
| Falha no envio: 503, nenhuma senha nova vale e a senha definitiva não é apagada | U, I |
