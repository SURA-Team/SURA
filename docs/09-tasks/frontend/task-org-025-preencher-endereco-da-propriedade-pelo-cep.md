---
tipo: task
status: aprovado
identificador: TASK-ORG-025
modulo:
  - estrutura-organizacional
  - usuarios
area: frontend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - execucao/concluida
---

# TASK-ORG-025 — Preencher o endereço da propriedade pelo CEP no aplicativo

## Objetivo

Preencher o endereço no cadastro e na edição de propriedade a partir do CEP, pela consulta `lookupAddressByPostalCode` do Serviço de Usuários, e ligar essa consulta à API real quando os mocks estiverem desligados.

## Contexto

Categoria: frontend. Módulos: Estrutura Organizacional e Usuários.

No teste manual de 2026-10-22, "o ViaCEP não funcionou na hora de cadastrar a propriedade". Na `dev` do `sura-app`, em 2026-10-23, a etapa de endereço da propriedade (`src/features/properties/components/PropertyAddressStep`) não consulta o CEP: a especificação atual não prevê a consulta nessa tela. A consulta existe só no autocadastro (`src/app/first-access/registration.jsx`), e a fachada `src/services/users/users-service.js` usa o mock de `lookupAddressByPostalCode` nos dois modos, porque o backend ainda não tinha a rota.

O backend entra pela [TASK-USER-016](../backend/task-user-016-consultar-endereco-por-cep.md), e o comportamento na tela de propriedade, pela [TASK-UX-018](../ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-org-025-endereco-da-propriedade-pelo-cep`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Criar a implementação real de `lookupAddressByPostalCode` (`GET /users/address-lookup`) e fazer a fachada escolher entre real e mock por `selectServiceImplementation`, o que também liga o autocadastro à API real;
- na etapa de endereço do cadastro e da edição de propriedade, consultar o CEP e preencher os campos como a TASK-UX-018 especificar, com o preenchimento manual quando o endereço não for encontrado;
- considerar só a consulta mais recente, como o autocadastro já faz.

## Fora do escopo

- O backend, na TASK-USER-016, e a especificação, na TASK-UX-018;
- `getMyProfile` e `completeMyRegistration`, que continuam no mock até existirem no backend.

## Regras e referências

- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.2, depois da TASK-UX-018;
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md): a consulta é uma ajuda e nunca bloqueia o formulário;
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `lookupAddressByPostalCode`;
- [TASK-USER-013](../../09-tasks/frontend/task-user-013-consumir-user-api-real-no-aplicativo.md), que deixou a consulta no mock.

## Requisitos técnicos

- `ADDRESS_NOT_FOUND`, falha de rede e HTTP 503 levam ao preenchimento manual, sem bloquear o avanço da etapa;
- a consulta não é disparada para CEP em formato inválido.

## Critérios de aceite

- [x] Com `EXPO_PUBLIC_USE_MOCKS=false`, digitar um CEP válido na etapa de endereço da propriedade chama `GET /api/v1/users/address-lookup` e preenche os campos especificados.
- [x] Com `ADDRESS_NOT_FOUND`, a etapa mostra a mensagem especificada e permite preencher tudo manualmente.
- [x] Com o servidor indisponível, a etapa permite o preenchimento manual e o cadastro segue.
- [x] Digitar outro CEP antes da resposta anterior descarta a resposta antiga.
- [x] Com `EXPO_PUBLIC_USE_MOCKS=false`, o autocadastro também consulta a API real.
- [x] Os testes automatizados cobrem sucesso, CEP não encontrado e falha do servidor no modo real, com o cliente HTTP simulado.

## Pendências

Sem pendências. A pendência original foi resolvida na seção 5.2.1 da [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), por decisão de Bianca Volpato de 2026-10-23. Eduardo Kipper decidiu em 2026-10-23 que Logradouro e Número são obrigatórios, que Complemento e Bairro são opcionais e que, na edição, o `addressLine` gravado fora do formato composto vai inteiro para Logradouro. A entrega está em [sura-app#50](https://github.com/SURA-Team/sura-app/pull/50).
