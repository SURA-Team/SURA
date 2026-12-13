---
tipo: adr
status: aprovado
identificador: ADR-049
decisao: aceito
modulo:
  - usuarios
  - estrutura-organizacional
  - arquivos
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - modulo/arquivos
  - area/arquitetura
---

# ADR-049 — Foto nas listas de pessoas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-025` (q1 a q3, de 2026-12-02, confirmada em reunião em 2026-12-04), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Revisa a regra de `getFilePreviewUrl` em que a foto de perfil de outra pessoa recebe HTTP 403 em qualquer situação, item 3 abaixo. Revisão de 2026-12-09: a forma de conferir quem recebe a foto de perfil nas URLs em lote, no item 3, por decisão do Tech Lead no planejamento da SPEC-001 — Envio e pré-visualização de arquivo (D2 do `plan.md`, PR #191). Nesse ponto, ela substitui a conferência por lista da `DEC-025` q3 |

## Contexto

A DOC-068 q3 pedia foto na lista de colaboradores do setor, e a DEC-021 deixou essa lista só com iniciais, nome e cargo até uma decisão que valesse para todas as listas de pessoas do SURA: usuários, colaboradores vinculados e responsáveis.

Hoje nenhuma lista devolve a foto: o `UserLink` do contrato de Usuários e o `LinkedUser` do contrato de Estrutura Organizacional não têm o campo. A foto fica no Serviço de Arquivos, que a entrega por URL assinada ([ADR-003](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) e [ADR-015](ADR-015-fotos-pelo-servico-de-arquivos.md)), e pedir uma URL por pessoa vira uma chamada por linha da lista. Além disso, `getFilePreviewUrl` só entrega a foto de perfil a quem a enviou. O componente Avatar do aplicativo já mostra as iniciais quando não há foto.

Foto de colaborador é dado pessoal. A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca em LGPD e em permissões.

## Decisão

1. **Foto em todas as listas de pessoas.** As listas mostram a foto e, sem foto, as iniciais, num padrão único de Avatar. Tamanho, recorte e o que aparece enquanto a foto carrega são decididos pela UX/UI (q1).
2. **Campo opcional e URLs em lote.** O `UserLink` e o `LinkedUser` ganham `photoFileId` opcional. O aplicativo pede as URLs assinadas ao Serviço de Arquivos em lote, uma chamada por página da lista, e não uma por pessoa (q2).
3. **Quem vê a foto.** Quem já pode ver o nome e o cargo da pessoa naquela lista também vê a foto, por URL assinada de validade curta (15 minutos, ADR-015). O Serviço de Arquivos confere a permissão de quem pede (q3).

   **Revisão de 2026-12-09.** Nas URLs de leitura em lote (`getFileReadUrls`), o Serviço de Arquivos entrega a foto de perfil de outra pessoa a quem está autenticado com sessão ativa, sem exigir permissão `files.*`, se a foto está liberada e com vínculo de perfil vigente. A foto trocada, sem vínculo vigente, não é entregue. Para a foto de perfil, "poder ver a pessoa na lista" passa a ser estar autenticado, e não a conferência lista por lista da q3. Motivos:

   - o Serviço de Arquivos não sabe em que lista o pedido nasceu, e cada lista tem a própria regra de quem vê quem;
   - no Chat, todo colaborador já vê a foto de todos os colegas (`DEC-003` q3), então conferir por lista não protegeria a foto de ninguém;
   - o `photoFileId` só chega ao aplicativo pelas listas, que já conferiram quem vê a pessoa, e a URL vale 15 minutos.

## Consequências

- Os contratos de Usuários e de Estrutura Organizacional ganham um campo opcional. É só acréscimo, sem quebra para quem já os usa.
- O [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) ainda não tem rota de URLs assinadas em lote: só `getFilePreviewUrl`, uma por arquivo, e `issueFileReadUrl`, interna. A rota nova entra na spec que levar a foto às listas.
- A regra de `getFilePreviewUrl` em que "a foto de perfil de outra pessoa recebe 403 em qualquer situação" deixa de valer para as fotos das listas. O Serviço de Arquivos não sabe quem aparece em cada lista; a forma de conferir a permissão do item 3, pela Auth API e pelo escopo do [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md), fica para o `plan.md` dessa spec, a cargo do Tech Lead. Ela foi decidida na revisão de 2026-12-09 do item 3.
- A URL não é guardada além de `expiresAt` (ADR-015). A foto pode chegar depois do resto da lista, e o Avatar mostra as iniciais até lá.
- Para desfazer, o aplicativo volta a ignorar o campo e mostrar só as iniciais, sem migração de dados.
- Desde a revisão de 2026-12-09, qualquer pessoa autenticada que tenha o identificador de uma foto de perfil vigente recebe a URL dela. Para desfazer a revisão, a foto de perfil de outra pessoa volta a ser entregue só a quem a enviou, e o aplicativo mostra as iniciais.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Uma chamada ao Serviço de Arquivos por pessoa (q2, a) | Uma chamada por linha pesa nos setores grandes |
| A API de Usuários devolver a URL assinada pronta (q2, b), como Estrutura Organizacional faz com `photoUrl` da propriedade | Acopla os dois serviços e põe a chamada ao Serviço de Arquivos em cada listagem de pessoas |
| Restringir a foto a um papel específico (q3) | Cria uma regra nova de permissão; quem já vê o nome e o cargo pode ver a foto |
| Só iniciais nas listas, como deixou a DEC-021 | Reconhecer colegas pela foto ajuda nas listas grandes, como a DOC-068 q3 pedia |
| Na revisão de 2026-12-09: o Serviço de Arquivos perguntar ao Serviço de Usuários, por uma rota interna nova, se quem pede pode ver cada pessoa | Segue a q3 ao pé da letra, mas cria uma rota no contrato de Usuários, que outras specs também alteram, e uma chamada a mais por página, sem proteger mais a foto que o Chat já mostra |
| Na revisão de 2026-12-09: o aplicativo informar a lista de origem, e o Serviço de Arquivos conferir a permissão daquela lista pela Auth API | Acopla o Serviço de Arquivos às permissões dos outros serviços |

## Referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `UserLink`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `LinkedUser`;
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), `getFilePreviewUrl` e `issueFileReadUrl`.
