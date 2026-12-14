---
tipo: adr
status: aprovado
identificador: ADR-055
decisao: aceito
modulo: usuarios
area: arquitetura
atualizado_em: 2026-12-13
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - area/arquitetura
---

# ADR-055 — Mascaramento de dados pessoais em Usuários

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead (campo e formato do CPF, na resposta à brecha T1 do planejamento da SPEC-015); PO (e-mail e telefone mascarados, `DEC-072` q5) |
| Decisão no Suricato | `DEC-072` q5, decidida pela PO em 2026-12-09, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Completa a `DOC-072` q3 |
| Revisão | Completa o [ADR-034 — Edição de usuário por terceiros e reativação no MVP](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md), item 2: define o campo e o formato do CPF mascarado e estende a máscara ao e-mail e ao telefone |

## Contexto

O [ADR-034 — Edição de usuário por terceiros e reativação no MVP](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md) decidiu que o CPF de outro usuário aparece mascarado para quem não tem a permissão de dados pessoais, `users.personalData.read`. Deixou pendentes o formato da máscara, o campo da resposta e a avaliação de LGPD. Até lá, o [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) omite `cpf`, `address` e `documentFileIds` em `listUsers` e `getUser` para quem não tem a permissão, e devolve `email` e `phone` a todos. O campo `cpf` é descrito como "CPF sem máscara".

A SPEC-015 — Usuários: lista, convite, detalhe e inativação (PR #196) desenha o detalhe de outro usuário sem a permissão (frame USR 15.37) com o CPF, o e-mail e o telefone mascarados. Na `DEC-072` q5, a PO decidiu que o e-mail e o telefone também são mascarados, contra a recomendação de mascarar só o CPF, e pediu que a regra fosse registrada num ADR de LGPD.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): toca em LGPD e muda o que o contrato devolve de um campo obrigatório (`email`).

## Decisão

1. **Quem vê o quê.** Em `listUsers`, `getUser` e nas respostas de `inactivateUser` e `transferUser`, que devolvem o usuário alterado, quem tem `users.personalData.read` vê o CPF, o e-mail e o telefone completos de outro usuário. Quem não tem vê os três mascarados. O endereço e os documentos continuam omitidos, como hoje. O próprio usuário vê os próprios dados completos, em `getMyProfile` e em `getUser`.

   As respostas de `inactivateUser` e `transferUser` entram na regra porque `users.users.inactivate` e `users.users.transfer` podem ser dadas sem `users.personalData.read`: sem isso, inativar ou transferir alguém devolveria o e-mail completo que o detalhe esconde.

2. **A máscara é aplicada pelo servidor.** O Serviço de Usuários monta o valor mascarado. O dado completo não chega ao aparelho de quem não tem a permissão (constituição, princípios IV e VIII).
3. **Campos próprios para o valor mascarado.** A resposta ganha três campos opcionais, só de leitura: `maskedCpf`, `maskedEmail` e `maskedPhone` (nomes provisórios, fixados no `plan.md` da SPEC-015). Sem a permissão, eles vêm preenchidos, e `cpf`, `email` e `phone` são omitidos. Com a permissão, vêm os campos completos, e os mascarados são omitidos. Um campo nunca muda de significado conforme quem pergunta.
4. **Formatos.** O valor mascarado é texto pronto para exibir:

   | Dado | Formato | Exemplo | O que fica visível |
   | --- | --- | --- | --- |
   | CPF | `***.DDD.DDD-**` | `***.982.247-**` | Do 4º ao 9º dígito |
   | E-mail | Primeiro caractere do nome, `***`, `@` e o domínio completo | `a***@exemplo.com` | 1 caractere e o domínio, sem revelar o tamanho do nome |
   | Telefone celular (11 dígitos) | `(DD) *****-DDDD` | `(41) *****-8888` | DDD e os 4 últimos dígitos |
   | Telefone fixo (10 dígitos) | `(DD) ****-DDDD` | `(41) ****-8888` | DDD e os 4 últimos dígitos |

5. **A busca não revela o e-mail.** Para quem não tem a permissão, o parâmetro `search` de `listUsers` procura só no nome. Sem isso, buscas sucessivas por trechos do e-mail o revelariam.
6. **O que não muda.** Os campos mascarados não são aceitos em nenhuma entrada. Auditoria, histórico e logs seguem sem CPF nem endereço em texto claro ([ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md) e [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md)). As demais respostas que já restringem o e-mail pela mesma permissão, como `UserLink.email` em `listPropertyUserLinks` e `LinkedUser` no contrato de Estrutura Organizacional, continuam omitindo, sem máscara. O convite (`listInvitations`) continua mostrando a quem convidou o e-mail que ele mesmo informou.

## Consequências

- O contrato de Usuários muda no `plan.md` da SPEC-015, antes do código, em `listUsers`, `getUser` e `inactivateUser`. A resposta de `transferUser` muda no plano da SPEC-018 (PR #198), que é dona da operação; até lá, o código da transferência não recebe a máscara. Os três campos mascarados são acréscimos opcionais. `email` deixa de vir sempre em `User` dentro de `listUsers`, `getUser`, `inactivateUser` e `transferUser`, e por isso sai da lista de obrigatórios nessas respostas. O plano ajusta o schema para `getMyProfile` continuar sempre com o e-mail. O único consumidor dessas operações é o aplicativo, que ainda não está publicado nas lojas.
- A pendência de `getUser` sobre o CPF mascarado sai do contrato, e a descrição de `users.personalData.read` na [Matriz de Permissões de Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md) passa a dizer "mascarados" para CPF, e-mail e telefone, no mesmo PR do contrato.
- No MVP o único perfil é o `admin`, que tem a permissão. A máscara só aparece quando houver outro perfil sem `users.personalData.read`.
- Quem não tem a permissão deixa de ver o e-mail e o telefone de colegas na lista e no detalhe de Usuários.
- O formato do CPF, decidido pelo Tech Lead, deixa visíveis 6 dos 11 dígitos. Os formatos do e-mail e do telefone valem também para o frame USR 15.37: onde ele mostrar outra máscara, vale este ADR, e a divergência vai como pedido à UX/UI.
- Para desfazer, o servidor volta a devolver os campos completos ou a omiti-los. Os campos mascarados podem ficar sem uso, e nada foi gravado.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Mascarar dentro do próprio campo `cpf`, `email` e `phone` | O mesmo campo teria dois formatos conforme quem pergunta, e o cliente poderia tratar o valor mascarado como dado real. Preterida pelo Tech Lead na T1 |
| Mascarar só o CPF e manter o e-mail e o telefone completos | Era a recomendação da `DEC-072` q5. A PO decidiu mascarar os três, porque também são dados pessoais |
| Mascarar no aplicativo | O dado completo chegaria ao aparelho de quem não tem a permissão, contra os princípios IV e VIII da constituição |
## Referências

- [ADR-034 — Edição de usuário por terceiros e reativação no MVP](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md), item 2;
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [Matriz de Permissões de Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md), `users.personalData.read`;
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `listUsers`, `getUser`, `getMyProfile`, `inactivateUser`, `transferUser` e o schema `User`;
- [FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md);
- `DOC-072` e `DEC-072`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
