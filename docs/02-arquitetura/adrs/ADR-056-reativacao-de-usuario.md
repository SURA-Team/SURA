---
tipo: adr
status: aprovado
identificador: ADR-056
decisao: aceito
modulo:
  - usuarios
  - autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-12-14
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-056 — Reativação de usuário

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead |
| Decisão no Suricato | Respostas do Tech Lead de 2026-12-09 às brechas T6, T7 e T9 do planejamento da SPEC-016. Completa a `DOC-072` (reativação no MVP), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Revisa o [ADR-026 — Convite e credencial temporária](ADR-026-convite-e-credencial-temporaria.md) (emissão da credencial temporária também na reativação e troca obrigatória independente da situação `convidado`) e completa o [ADR-034 — Edição de usuário por terceiros e reativação no MVP](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md), item 3. Em 2026-12-14, o Tech Lead decidiu a situação de volta de quem não concluiu o cadastro: `registration_pending`, e não `active` (itens 2 e 5) |

## Contexto

O ADR-034 pôs a reativação de usuário inativo no MVP, especificada na [FEAT-USER-015 — Reativação de usuário](../../03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md), mas deixou pendentes a situação de volta, o acesso, quem reativa e a operação. A SPEC-016 — Edição e reativação de usuário (PR #195) propõe que o usuário volte ativo, com nova senha temporária e troca obrigatória, e pede a confirmação com ADR.

Hoje:

- a inativação revoga as sessões, mas a senha definitiva continua guardada na Auth API. Se o usuário voltasse a `active` sem mais nada, a senha antiga voltaria a valer;
- a emissão da senha temporária (`issueTemporaryPassword`) só aceita as situações `invited` e `invitation_expired` ([ADR-026](ADR-026-convite-e-credencial-temporaria.md));
- o login de um usuário `active` com a senha definitiva não tem troca obrigatória;
- não existe permissão de reativação no catálogo de Usuários. O usuário inativo fica fora de qualquer escopo (SPEC-020), e por isso um escopo não teria vínculo para avaliar.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): devolve acesso, mexe na credencial e cria uma permissão.

## Decisão

1. **Operação.** A reativação é `POST /users/{id}/reactivate`, com `Idempotency-Key` obrigatória e o novo vínculo oficial (propriedade, setor e cargo) no corpo. Só aceita usuário `inactive`. O vínculo segue as regras do convite e da transferência, e nada do vínculo nem das responsabilidades anteriores volta (`RN-USER-86`, `RN-USER-87` e `RN-ORG-112`).
2. **Ordem.** O Serviço de Usuários grava a reativação como pendente, com o usuário ainda `inactive`. Em seguida chama a Auth API (item 3). Só depois da confirmação o usuário deixa de estar inativo, com o novo vínculo: quem concluiu o autocadastro volta `active`; quem foi inativado antes de concluí-lo volta `registration_pending` e, depois de trocar a senha temporária, conclui o cadastro por `completeMyRegistration`. Se a Auth API falhar, o usuário continua inativo, e a repetição com a mesma chave é segura.
3. **Credencial.** A reativação usa o comando interno `issueTemporaryPassword`, estendido com a finalidade da emissão (`invitation` ou `reactivation`). Na finalidade `reactivation`, a Auth API:
   - só aceita usuário na situação `inactive`;
   - invalida a senha definitiva anterior e qualquer senha temporária;
   - revoga todas as sessões e refresh tokens, como `revokeUserSessions` ([ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md));
   - gera a senha temporária, com 24 horas de validade e hash no formato do [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md), e envia o e-mail da reativação.
4. **Troca obrigatória independente da situação.** A Auth API guarda, por usuário, o indicador de troca obrigatória. Ele é ligado em toda emissão de senha temporária, do convite ou da reativação, e desligado na troca concluída ou na redefinição de senha. O login com a senha temporária abre a sessão restrita do ADR-026 (`passwordChangeRequired` e `AUTH_PASSWORD_CHANGE_REQUIRED`) para qualquer situação que permita sessão, inclusive `active`.
5. **Senha temporária vencida.** O reativado que não usar a senha em 24 horas recupera o acesso pela redefinição de senha do [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md), porque já está `active` ou `registration_pending`, e as duas situações permitem sessão. Não há reenvio da reativação.
6. **Permissão.** A reativação exige a permissão nova `users.users.reactivate`, registrada no catálogo de Usuários (`registerPermissionCatalog`) sem escopo aceito. No MVP, quem a tem reativa qualquer usuário inativo, para qualquer cargo, em qualquer propriedade e setor. Não há trava de cargo, porque o inativo não tem cargo atual. O `admin` a recebe implicitamente.
7. **Perfis.** O reativado recebe uma cópia dos perfis do novo cargo, como no convite. O `admin` não volta pela reativação, só por `replaceUserRoles` ([ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)).
8. **Registro.** O Serviço de Usuários registra a reativação no histórico funcional ([ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md)), com a situação anterior e a nova, e na auditoria ([ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md)), sem CPF nem endereço. A Auth API registra a emissão com a finalidade, a invalidação da senha anterior e a revogação das sessões, sem a senha.

## Consequências

- O [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) ganha `reactivateUser` e a permissão, e o [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) ganha a finalidade em `issueTemporaryPassword` (campo opcional, com `invitation` como padrão), no `plan.md` da SPEC-016, antes do código.
- O login da Auth API deixa de depender da situação `invited` para a troca obrigatória. O código atual já decide pela senha temporária, mas mantém a senha definitiva válida ao lado dela: na reativação, a definitiva é apagada.
- O e-mail da reativação tem texto próprio, que não fala em convite. O texto é pedido à UX/UI no plano da SPEC-016, como o do e-mail do convite.
- Quem volta `registration_pending` não é avisado ao Chat na reativação: o aviso sai em `completeMyRegistration`, como no primeiro acesso.
- Com `users.users.reactivate` sem escopo, a SPEC-016 (FR-015) deixa de prever os escopos `property` e `sector`. Reativar com escopo exigiria ler o último vínculo do histórico e abrir exceção à SPEC-020, o que pede revisão deste ADR.
- O ponto de entrada é o detalhe do usuário inativo, que só quem tem `users.users.read` sem escopo abre (SPEC-020). Quem reativa precisa das duas permissões.
- A [Matriz de Permissões de Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md) passa a listar `users.users.reactivate`.
- A pendência de reativação nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) e na FEAT-USER-015 é resolvida por este ADR. A atualização dos dois documentos fica para o PR da SPEC-016.
- A SPEC-010 também revisa o ADR-026 (cancelamento pela Estrutura Organizacional). As duas revisões são independentes, e o último PR a receber merge junta as linhas de "Revisão".
- Para desfazer, retira-se a operação e a permissão. Os usuários já reativados continuam com acesso, com a senha que definiram.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Operação própria de reativação na Auth API, em vez de estender `issueTemporaryPassword` | Duplicaria a geração, a validade, o envio e a idempotência da senha temporária. A extensão era a primeira opção da recomendação aceita na T6 |
| Devolver o usuário com a senha anterior | A senha de antes da inativação voltaria a valer sem nova conferência. Preterida na T6, que manda revogar a senha anterior |
| Troca obrigatória ligada à situação `invited` | O reativado volta `active` ou `registration_pending`. Ligar à situação exigiria uma situação nova só para a reativação |
| Passar a `active` antes de chamar a Auth API | Entre as duas gravações, a senha anterior voltaria a valer |
| Voltar sempre `active`, como na redação de 2026-12-09 | Quem foi inativado antes de concluir o autocadastro ficaria ativo sem nome nem CPF, e `completeMyRegistration` só aceita `registration_pending`. Preterida pelo Tech Lead em 2026-12-14 |
| `users.users.reactivate` com os escopos de `users.users.transfer`, como propõe a SPEC-016 | O inativo não tem vínculo nem escopo. Avaliar o último vínculo pelo histórico abriria uma exceção à SPEC-020. Preterida pelo Tech Lead na T7, pela simplicidade (constituição, princípio IX) |
## Referências

- [ADR-026 — Convite e credencial temporária](ADR-026-convite-e-credencial-temporaria.md);
- [ADR-034 — Edição de usuário por terceiros e reativação no MVP](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md);
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [FEAT-USER-015 — Reativação de usuário](../../03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md);
- [Matriz de Permissões de Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `inactivateUser` e o erro `USER_EMAIL_BELONGS_TO_INACTIVE_USER` de `inviteUser`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), `login`, `issueTemporaryPassword` e `revokeUserSessions`;
- `DOC-072`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
