---
tipo: ux
status: aprovado
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-12-14
tags:
  - status/aprovado
  - tipo/ux
  - modulo/estrutura-organizacional
  - area/ux-ui
---

# Conteúdo e Mensagens — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

## 1. Objetivo e escopo

Este documento define os textos das mensagens das telas de propriedades, setores e cargos que a [Especificação de UX/UI — Estrutura Organizacional](../especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) cita: sucesso, duplicidade, validação, bloqueios de inativação, conflito de edição, confirmações, falta de permissão e indisponibilidade de serviço.

Os textos dos estados que o Figma desenha foram transcritos dos frames em 2026-10-08, e o frame é a fonte. Os textos dos estados que o Figma ainda não desenha são uma proposta de redação. Nenhum texto cria regra nova: eles seguem as decisões já aprovadas, e onde o texto depende de uma decisão ainda em aberto, a seção 8 registra a pendência.

### Incluído

- Mensagens de sucesso, validação e falha das ações de cadastro, edição, inativação e reativação;
- mensagens da consulta do endereço pelo CEP no cadastro e na edição de propriedade;
- mensagens de duplicidade de CNPJ, de nome de setor e de nome de cargo;
- mensagens de bloqueio da inativação e da retirada de setor do tipo de propriedade;
- mensagem do conflito de edição concorrente e da confirmação de descartar alterações;
- mensagens de falta de permissão e de indisponibilidade de serviço vizinho;
- textos dos pop-ups de confirmação.

### Fora do escopo

- Títulos, rótulos, placeholders e textos de ajuda dos campos, e os estados de lista vazia, sem resultados e erro de carregamento, que estão nos frames e na especificação;
- propriedades visuais, posicionamento e componentes, que pertencem ao Figma e ao Design System;
- mensagens do histórico, da hierarquia e das transferências de usuários, cujo recorte é `posterior`;
- mensagens das telas do menu Vínculos que ainda não existem neste documento, como a retirada de cargo do setor, os perfis e o cargo superior do cargo, as permissões do perfil e o aviso de cargo sem perfil, definidas na [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). As mensagens dos setores do tipo de propriedade, na seção 4.5, continuam valendo e passam a ser usadas em Vínculos → Propriedades, conforme a [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md).

## 2. Princípios obrigatórios

1. Mensagens de erro descrevem a regra não atendida e nunca repetem o valor digitado, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md). O único valor que as telas repetem é o termo de busca nos estados de nenhum resultado, que já estão nos frames. As mensagens de sucesso dos cadastros citam o nome do registro criado, como nos frames PROP 02.8, SET 02.8 e CARG 02.8, e não são mensagens de erro.
2. A falta de permissão não revela o nome da permissão exigida. A tela mostra uma mensagem genérica, mesmo que o servidor informe `details.requiredPermission` ([ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)).
3. Bloqueios dizem o que impede a ação e o que fazer em seguida.
4. Mensagens de bloqueio informam quantidades quando o servidor as devolve, em `details.linkedUsersCount` e em `details`.
5. Uma operação recusada não altera nada, e a mensagem diz isso quando a operação é em lote, como a troca dos setores de um tipo.

### Padrão de UX Writing

- Usar frases curtas e voz ativa.
- Falar diretamente com o usuário, sem culpá-lo pelo erro.
- Explicar o que aconteceu e indicar como continuar.
- Usar sempre os termos "propriedade", "setor", "cargo" e "colaboradores", como nos frames.
- Concordar a situação com o gênero: "Ativa" e "Inativa" para propriedade, "Ativo" e "Inativo" para setor e cargo.
- Não usar ponto de exclamação em erros ou bloqueios.
- Em mensagens com número, usar o singular quando for 1.

## 3. Mensagens comuns

### 3.1 Acesso

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Sem permissão de leitura da lista (título) | **Você não tem acesso a esta área** | PROP 01.6, SET 01.6 e CARG 01.6 |
| Sem permissão de leitura da lista (texto) | **Fale com um administrador para liberar a visualização de propriedades.** (ou "de setores", ou "de cargos") | idem |
| Sem permissão de leitura da lista (ação) | **Voltar ao início** | idem |
| Ação recusada por falta de permissão (título) | **Sem permissão para esta ação** | PROP 07, 07.1 e 07.2, SET 07, 07.1 e 07.2, CARG 07, 07.1 e 07.2 |
| Ação recusada por falta de permissão (texto) | **Seu perfil não permite <inativar, reativar, cadastrar ou editar> <propriedades, setores ou cargos>. Fale com o administrador do SURA.** | idem; a variante "reativar" ainda não tem frame |
| Ação recusada por falta de permissão (ação) | **Entendi** | idem |

A tela nunca mostra o nome técnico da permissão, mesmo que a API devolva `FORBIDDEN` com `details.requiredPermission`.

### 3.2 Carregamento e falhas

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Carregando uma lista | **Carregando propriedades…**, **Carregando setores…** ou **Carregando cargos…** | PROP 01.5, SET 01.5 e CARG 01.5 |
| Carregando um detalhe | **Carregando** | sem frame |
| Envio em andamento | **Enviando…** | PROP 02.6, SET 02.6 e CARG 02.6 |
| Falha ao salvar | **Não foi possível salvar. Tente novamente.** | sem frame |
| Registro não encontrado (título) | **Propriedade não encontrada**, **Setor não encontrado** ou **Cargo não encontrado** | sem frame |
| Registro não encontrado (texto) | **Não encontramos este registro. Volte à lista e tente de novo.** | sem frame |

A ação do registro não encontrado é **Voltar à lista**.

### 3.3 Sucesso

| Ação | Mensagem | Frames |
| --- | --- | --- |
| Propriedade cadastrada | Pop-up **Propriedade cadastrada** / **<nome> foi cadastrada e já aparece na lista de propriedades.**, com a ação **Ver propriedade** | PROP 02.8 |
| Setor cadastrado | Na página, **<nome> cadastrado!** / **Ele já aparece na lista. Próximo passo: vincular o setor aos tipos de propriedade.**, com as ações **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor** | SET 06.25 |
| Cargo cadastrado | Pop-up **Cargo cadastrado** / **<nome> foi criado e já aparece na lista de cargos.**, com as ações **Ver cargo** e **Voltar à lista**. Texto proposto: o frame diz "<nome> foi criado no setor <setor>.", mas o cargo não tem setor (`RN-ORG-107` e `RN-ORG-201`) | CARG 02.8, a ajustar |
| Edição salva | Aviso **Alterações salvas** / **O histórico da propriedade foi atualizado.** (ou "do setor", ou "do cargo") | PROP 04.5, SET 04.5 e CARG 04.1 |
| Propriedade inativada | **Propriedade inativada.** | sem frame |
| Setor inativado | **Setor inativado.** | sem frame |
| Cargo inativado | **Cargo inativado.** | sem frame |
| Propriedade reativada | **Propriedade reativada.** | sem frame |
| Setor reativado | **Setor reativado.** | sem frame |
| Cargo reativado | **Cargo reativado.** | sem frame |
| Setores do tipo de propriedade atualizados | **Setores atualizados.** | sem frame |

### 3.4 Validação de campo

As mensagens aparecem abaixo do campo recusado e nunca repetem o valor digitado. Quando há erro no formulário, um aviso acima dos campos pede a correção.

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Aviso, mais de um campo recusado | **Corrija os campos destacados para continuar.** | PROP 02.5, SET 02.5 e CARG 02.5 |
| Aviso, um campo recusado | **Corrija o campo destacado para continuar.** | PROP 02.7, SET 02.7 e CARG 02.7 |
| Campo obrigatório vazio | **Campo obrigatório.** | PROP 02.5, SET 02.5 e CARG 02.5 |
| Seleção obrigatória vazia | **Selecione uma opção válida.** | idem |
| E-mail em formato inválido | **Informe um e-mail válido.** | sem frame |
| CNPJ inválido | **Informe um CNPJ válido.** | sem frame |
| CEP inválido | **Informe um CEP válido.** | sem frame |
| Telefone inválido | **Informe um telefone válido.** | sem frame |
| Descrição da foto acima de 500 caracteres | **A descrição pode ter até 500 caracteres.** | sem frame |
| Erro de validação do servidor (`VALIDATION_ERROR`) sem campo identificado | **Confira os campos preenchidos e tente de novo.** | sem frame |

"Campo obrigatório." e "Selecione uma opção válida." valem para os campos obrigatórios decididos em `RN-ORG-198` e `RN-ORG-200`: na propriedade, tipo, nome, CNPJ, CEP, UF, cidade, logradouro e responsável (a situação não é informada no cadastro, `RN-ORG-199`); no setor, nome e tipo. Telefone, e-mail, observações e foto da propriedade são opcionais, e as mensagens de formato deles só aparecem quando forem preenchidos.

### 3.5 Conflito de edição concorrente

Aplica-se quando o servidor responde HTTP 412 (`PRECONDITION_FAILED`), conforme o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

| Elemento | Conteúdo |
| --- | --- |
| Título | **Edição em conflito** |
| Mensagem | **Outra pessoa atualizou <esta propriedade ou este setor> enquanto você editava. Suas alterações não foram salvas e nada foi sobrescrito.** |
| Ação principal | **Ver alterações** |
| Ação secundária | **Recarregar versão atual** |
| Frames | PROP 04.6 e SET 04.6 |

Nenhuma alteração do colaborador é salva e nada é sobrescrito. Para os setores de um tipo de propriedade, que não têm frame de conflito, o texto troca "esta propriedade" por "a lista de setores deste tipo". O cargo não tem controle otimista, por decisão do Tech Lead de 2026-10-09, e o frame CARG 04.2 não é usado.

### 3.6 Descartar alterações

Aparece quando o colaborador escolhe "Cancelar" com dados preenchidos ou alterados.

| Elemento | Conteúdo |
| --- | --- |
| Título | **Descartar alterações?** |
| Mensagem | **Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.** |
| Ação principal | **Descartar** |
| Ação secundária | **Continuar editando** |
| Frames | PROP 04.8, SET 04.7 e CARG 04.3 |

## 4. Propriedades

### 4.1 Cadastro e edição

| Situação | Mensagem | Frames |
| --- | --- | --- |
| CNPJ já cadastrado (`PROPERTY_ALREADY_EXISTS`), no campo CNPJ | **Este CNPJ já está cadastrado em outra propriedade.** | PROP 02.7 |
| Arquivo da foto acima do limite (título) | **Não foi possível enviar** | PROP 02.6 · Foto — Erro de envio |
| Arquivo da foto acima do limite (texto) | **O arquivo tem mais de 10 MB.** | idem |
| Arquivo da foto acima do limite (ação) | **Escolher outra foto** | idem |
| Orientação do formato e do tamanho da foto | **Use JPG ou PNG de até 10 MB** | PROP 02.4, 02.5 · Foto — Pré-visualização, 02.6 · Foto — Erro de envio, 04.4 e 04.9 |
| Falha no envio da foto, por outro motivo | **Não foi possível enviar a foto. Tente novamente.** | sem frame |
| Foto enviada, mas propriedade não salva | **A foto foi enviada, mas a propriedade não foi salva. Tente salvar de novo.** | sem frame |
| Consultando o CEP, no campo CEP | **Buscando o endereço…** | sem frame; modelo USR 03.12 |
| CEP encontrado, no campo CEP | **Endereço encontrado** | sem frame; modelo USR 03.2 |
| CEP não encontrado, ou consulta sem resposta (`ADDRESS_NOT_FOUND`), no campo CEP | **CEP não encontrado. Preencha o endereço abaixo.** | sem frame; modelo USR 03.3 |

Os textos da consulta do CEP repetem os do autocadastro, na [Especificação de UX/UI — Usuários](../especificacoes/especificacao-de-ux-ui-usuarios.md), porque o cadastro e a edição de propriedade consultam o CEP no mesmo modelo, por decisão da UX/UI de 2026-10-23, registrada na seção 5.2.1 da especificação de UX/UI. O CEP em formato inválido usa **Informe um CEP válido.**, da seção 3.4.

### 4.2 Foto indisponível e dados de serviços vizinhos

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Propriedade sem foto, na edição (título) | **Esta propriedade ainda não tem foto.** | PROP 04.9 |
| Propriedade sem foto, na edição (área da foto) | **Nenhuma foto adicionada**, com a ação **Adicionar foto** | PROP 04.9 |
| Serviço de Arquivos indisponível, no lugar da foto | **Foto indisponível no momento.** | sem frame |
| Serviço de Usuários indisponível, no lugar da quantidade de colaboradores | **Quantidade de colaboradores indisponível no momento.** | sem frame |

### 4.3 Remoção da foto

| Elemento | Conteúdo |
| --- | --- |
| Título | **Remover foto?** |
| Mensagem | **A foto deixará de aparecer nos detalhes da propriedade. Você poderá enviar outra depois.** |
| Ação principal | **Remover foto** |
| Ação secundária | **Cancelar** |
| Frame | PROP 04.7 |

### 4.4 Inativação

**Confirmação** (PROP 03.1)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar propriedade?** |
| Mensagem | **Esta propriedade deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.** |
| Ação principal | **Inativar** |
| Ação secundária | **Cancelar** |

**Convites na confirmação, na conclusão e no serviço indisponível** (PROP 10.01, PROP 10.02, PROP 10.04 e PROP 10.05)

| Situação | Conteúdo |
| --- | --- |
| Confirmação, linha de efeito com convites pendentes (PROP 10.01) | **{m} convites pendentes serão cancelados.** Com um convite: **1 convite pendente será cancelado.** Sem convites, a linha não aparece (PROP 10.02) |
| Aviso de sucesso com convites cancelados (PROP 10.04) | **Propriedade inativada. {m} convites pendentes foram cancelados.** Com um convite: **Propriedade inativada. 1 convite pendente foi cancelado.** |
| Serviço de Usuários indisponível (PROP 10.05) | Título **Não foi possível inativar agora**; mensagem **O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.**; ações **Tentar novamente** e **Fechar** |
| Falha da consulta prévia, ao abrir a confirmação (sem frame) | O mesmo do PROP 10.05 (DEC-083 q1) |

**Bloqueios** (PROP 10.03, no lugar do PROP 03.2)

| Situação | Título | Mensagem |
| --- | --- | --- |
| Usuários ativos (`PROPERTY_HAS_LINKED_USERS`) | **Não é possível inativar** | **A {propriedade} ainda tem pessoas ativas. Transfira ou inative essas pessoas antes.** |
| Bloco "O que impede" | — | **{n} pessoas ativas** Com uma pessoa: **1 pessoa ativa** |
| Bloco "Ao inativar, também", com convites pendentes | — | **{m} convites pendentes seriam cancelados. Eles não impedem.** Com um convite: **1 convite pendente seria cancelado. Ele não impede.** |
| Propriedade já inativa (`PROPERTY_ALREADY_INACTIVE`) | **Propriedade já inativa** | **Esta propriedade já está inativa. Atualizamos a tela com a situação atual.** |

As ações do bloqueio por vínculos são **Ver colaboradores**, que abre a lista dos colaboradores vinculados à propriedade, pela [DEC-075](https://suricatotask.lovable.app/decisoes) q6, aplicada na [SPEC-018 — Transferência de colaboradores](../../../specs/018-transferencia-de-colaboradores/spec.md), e **Entendi**. Os rótulos vêm da decisão do Tech Lead e da UX/UI de 2026-11-03, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas naquela data: **Ver vínculos**, a tela de colaboradores vinculados da TASK-ORG-034 e o bloqueio sem ação.

Os convites pendentes deixaram de bloquear a inativação e são cancelados. A confirmação informa a quantidade de convites que serão cancelados, por decisões do Tech Lead de 2026-10-31, registradas na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: os convites bloquearem; a soma de usuários e convites em `{n}`, decidida pelo Tech Lead em 2026-10-13 e confirmada pelo responsável pela Task em 2026-10-31.

O bloqueio informa os usuários e, separados, os convites pendentes que seriam cancelados (`details.effects.pendingInvitationsCount`), por decisões do responsável pela Task de 2026-11-07 (esclarecimentos 2 e 6 da TASK-DOC-066). Opções não escolhidas: o bloqueio informar só os usuários; o 409 trazer só as contagens que bloqueiam. A quantidade de convites antes da confirmação vem da consulta prévia de impacto da SPEC-010 (DOC-066 c5), e a da conclusão, da resposta da própria operação (DEC-061 q2).

Textos validados pela UX/UI em 2026-12-10 nos frames PROP 10.01 a PROP 10.05 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e as linhas sobre convites só aparecem quando a contagem é maior que zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). No bloqueio, o valor de `{n}` é `details.linkedUsersCount`, e o de `{m}`, `details.effects.pendingInvitationsCount`. As formas no singular não estão nos frames e seguem o plural deles.

### 4.5 Setores do tipo de propriedade

**Aviso de alcance** (VINC 08.08)

| Elemento | Conteúdo |
| --- | --- |
| Título | **A mudança vale para todas as propriedades deste tipo** |
| Mensagem | **Os setores marcados passam a valer em todas as propriedades do tipo {Hotéis ou Sede}.** |
| Ação principal | **Salvar alterações** |
| Ação secundária | **Voltar** |

O aviso segue o frame VINC 08.08, da revisão dos frames de 2026-12-09 ([SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md)), no lugar do VINC 14, que a UX/UI tinha adotado em 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1). A quantidade de propriedades do tipo continua fora, sem fonte (SPEC-011). Opção não escolhida: o texto do frame PROP 06.1 (**Alterar o tipo {Hotel ou Sede}?**, com **Aplicar a todas** e **Cancelar**). A edição dos setores do tipo fica só em Vínculos → Propriedades, e os frames PROP 06.x não valem, por decisão da UX/UI de 2026-11-10, na DOC-071 do Suricato (q5).

**Validação e erros**

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Nenhum setor marcado | **Marque pelo menos um setor para salvar.** | VINC 08.11 |
| Erro ao salvar | **Não foi possível salvar os setores do tipo. Tente novamente em instantes.** | PROP 06.4 |
| Setor inexistente (HTTP 400) | **Um dos setores selecionados não existe mais. Nenhuma alteração foi feita. Atualize a lista e tente de novo.** | sem frame |
| Setor não permitido ao colaborador (HTTP 403) | **Você não tem permissão para um dos setores selecionados. Nenhuma alteração foi feita.** | sem frame |

**Retirada bloqueada** (`SECTOR_HAS_LINKED_USERS`, VINC 10.03, no lugar do VINC 08.20)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Não é possível retirar o setor**; com vários setores, **Não é possível retirar os setores** (proposto) |
| Mensagem | **<Setor> tem pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar. Nada foi alterado.** |
| Lista de bloqueios | Uma linha por propriedade que impediu a retirada, com o nome e **{n} pessoas** (**1 pessoa**) |
| Ação | **Entendi** |

Em Vínculos → Propriedades, a retirada bloqueada segue o VINC 10.03 (seção 4 das Mensagens de Vínculos), sem linha sobre convites. Os convites a cancelar aparecem no aviso de alcance e na conclusão:

| Situação | Conteúdo |
| --- | --- |
| Aviso de alcance, linhas de efeito (VINC 10.01) | **{setor} sai do tipo {Hotéis ou Sede}.** e, com convites pendentes, **{m} convites pendentes serão cancelados.** Com um convite: **1 convite pendente será cancelado.** Sem convites, a linha dos convites não aparece (VINC 10.02) |
| Aviso de sucesso com convites cancelados (VINC 10.07) | **Alterações salvas. {m} convites pendentes foram cancelados.** Com um convite: **Alterações salvas. 1 convite pendente foi cancelado.** |
| Serviço de Usuários indisponível ou falha da consulta prévia | VINC 10.08 (DEC-083 q1) |

Os convites pendentes deixaram de impedir a retirada e passam a ser cancelados, por decisão do Tech Lead de 2026-10-31. Textos validados pela UX/UI em 2026-12-10 nos frames VINC 10.01 a VINC 10.03, VINC 10.07 e VINC 10.08 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e as linhas sobre convites só aparecem quando a contagem é maior que zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). O valor de `{m}` é o total dos convites pendentes do setor que seriam cancelados em todas as propriedades do tipo, inclusive nas que não têm usuários ativos e por isso não aparecem na lista de bloqueios, por decisão do responsável pela Task de 2026-11-10, na revisão do PR #240. Opção não escolhida: `{m}` somar só os convites das propriedades que bloquearam.

A única ação é **Entendi**, pela UX/UI (Bee) em 2026-12-09, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q5). Opção não escolhida: manter o **Ver colaboradores** da DOC-066 (b6 e b8), do Tech Lead, de 2026-11-05.

A lista das propriedades que impediram a retirada é da UX/UI, de 2026-10-30, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), e está no VINC 08.20.

Nenhuma alteração é feita quando a retirada é bloqueada. O [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) define que `details` identifica as propriedades e as contagens que bloquearam, e a especificação de UX/UI determina que a tela as liste. A lista é montada a partir de `details`, que o contrato devolve com as propriedades e as contagens.

### 4.6 Reativação e responsáveis

Os textos desta seção seguem a [DEC-078](https://suricatotask.lovable.app/decisoes) (q1 a q6 e q9). Nos textos montados para qualquer nome, usamos "da propriedade {nome}" e "do setor {nome}", e nunca o artigo antes do nome ("da Sede Curitiba", "no Hotel Batel"), que erra para alguns nomes (q1).

**Confirmação da reativação** (PROP 13.18 a 13.21)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Reativar {nome da propriedade}?** |
| Mensagem | **A propriedade volta às listas. Escolha quem será responsável por ela.** |
| Rótulo da lista | **Responsáveis** |
| Orientação, sem ninguém escolhido | **Escolha uma ou mais pessoas; uma delas será a principal.** |
| Contagem, com pessoas escolhidas | **{n} responsáveis** (PROP 13.19) |
| Ação na lista | **Adicionar responsável** |
| Ação principal | **Reativar**; enquanto envia, **Reativando…** (PROP 13.21) |
| Ação secundária | **Cancelar** |
| Sucesso, no detalhe da propriedade | **Propriedade reativada.** (PROP 13.22) |

O pop-up não traz o aviso de que os vínculos anteriores não são restaurados, porque os frames PROP 13.18 a 13.23 o tiraram (DEC-078 q3). A reativação continua seguindo `RN-ORG-21` e `RN-ORG-27` a `RN-ORG-29`, e os setores vêm do tipo da propriedade (ADR-017); ver a seção 8. Os responsáveis seguem `RN-ORG-31` e `activateProperty`.

**Erros da reativação**

| Situação | Título | Mensagem | Frames |
| --- | --- | --- | --- |
| Nenhum responsável escolhido, abaixo da lista | — | **Escolha pelo menos um responsável para reativar.** | PROP 13.20 |
| Pessoas indisponíveis, no lugar da lista | **Indisponível** | **Não foi possível carregar as pessoas agora. Tente novamente em alguns instantes.** | PROP 13.23 |
| Responsável que não pode ser responsável (`VALIDATION_ERROR` num item de `managers`), na linha da pessoa | — | **Escolha um responsável válido para a propriedade.** | sem frame |
| Propriedade não inativa (`PROPERTY_NOT_INACTIVE`) | **Propriedade não está inativa** | **Esta propriedade já está ativa. Atualizamos a tela com a situação atual.** | sem frame |

**Limite de responsáveis** (PROP 13.30)

| Situação | Mensagem |
| --- | --- |
| Lista com 5 responsáveis, abaixo de **Adicionar responsável**, que fica desabilitado | **Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.** |

O texto vale no cadastro, na edição e na reativação, porque o limite é o mesmo nas três (DEC-078 q6). Só a edição tem frame.

**Novo principal na inativação e na transferência de usuário**

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Título do bloco | **Novo principal da propriedade {nome}** | PROP 13.24 e 13.27 |
| Inativação sem novo principal escolhido | **Escolha o novo principal da propriedade {nome} para inativar {pessoa}.** | PROP 13.25 |
| Transferência sem novo principal escolhido | **Escolha o novo principal da propriedade {nome} para transferir {pessoa}.** | sem frame; no padrão do PROP 13.25 (DEC-078 q4) |

**Busca de responsáveis** (folha de busca do cadastro, da edição e da reativação)

| Situação | Mensagem |
| --- | --- |
| Busca em andamento | **Buscando pessoas…** |
| Busca sem resultado (título) | **Nenhuma pessoa encontrada** |
| Busca sem resultado (texto) | **Não encontramos pessoas para "{busca}". Revise a busca.** |
| Busca sem resultado (ação) | **Limpar busca** |

A busca sem resultado reaproveita o padrão do PROP 09.48, da SPEC-009, para as duas folhas de busca ficarem iguais (DEC-078 q5).

**Aviso do topo no cadastro**

Com um ou mais campos recusados, inclusive sem responsável, o cadastro mostra **Corrija o campo destacado para continuar.** (PROP 02.5), e não o texto do PROP 13.04 (DEC-078 q2).

**Responsáveis do setor na propriedade** (SPEC-009)

| Situação | Título | Mensagem | Ação | Frames |
| --- | --- | --- | --- | --- |
| Lista alterada por outra pessoa durante a edição (conflito) | **Esta lista foi alterada** | **Outra pessoa mudou os responsáveis enquanto você editava. Nada foi salvo. Atualize a tela para ver como está agora.** | **Atualizar a tela** e **Cancelar** | PROP 09.24 |
| Propriedade inativa | **Propriedade inativa** | **A propriedade {nome} está inativa, por isso não pode ter responsáveis. Nada foi alterado.** | **Entendi** | PROP 09.25 |
| Serviço indisponível | **Serviço indisponível** | **O sistema não respondeu. Nada foi salvo. Tente novamente em alguns instantes.** | **Tentar novamente** | PROP 09.27 |

Os três textos ficam validados pela DEC-078 q9. O da propriedade inativa usa "A propriedade {nome}" no lugar do nome com artigo do frame ("O Hotel Batel — Curitiba está inativo"), pela DEC-078 q1.

## 5. Setores

### 5.1 Cadastro e edição

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Nome já usado (`SECTOR_ALREADY_EXISTS`), no campo Nome | **Já existe um setor com este nome.** | SET 02.7 |
| Setor sem presença em hotéis ou sedes, no cartão da lista | **Não vinculado a hotéis nem a sedes** | sem frame |

A mensagem de nome já usado vale para o cadastro e para a troca de nome, e não diferencia maiúsculas e acentos, como a regra.

### 5.2 Inativação

**Confirmação** (SET 03.1)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar setor?** |
| Mensagem | **Este setor deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.** |
| Ação principal | **Inativar** |
| Ação secundária | **Cancelar** |

**Convites na confirmação, na conclusão e no serviço indisponível** (SET 10.01, SET 10.02, SET 10.04 e SET 10.05)

| Situação | Conteúdo |
| --- | --- |
| Confirmação, linhas de efeito (SET 10.01 e SET 10.02) | **Os cargos saem da lista deste setor e continuam ativos nos demais.** e, com convites pendentes, **{m} convites pendentes serão cancelados.** Com um convite: **1 convite pendente será cancelado.** Sem convites, a linha dos convites não aparece (SET 10.02) |
| Aviso de sucesso com convites cancelados (SET 10.04) | **Setor inativado. {m} convites pendentes foram cancelados.** Com um convite: **Setor inativado. 1 convite pendente foi cancelado.** |
| Serviço de Usuários indisponível (SET 10.05) | Título **Não foi possível inativar agora**; mensagem **O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.**; ações **Tentar novamente** e **Fechar** |
| Falha da consulta prévia, ao abrir a confirmação (sem frame) | O mesmo do SET 10.05 (DEC-083 q1) |

**Bloqueio** (SET 10.03, no lugar do SET 03.2)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Não é possível inativar** |
| Mensagem | **O {setor} ainda está nos setores destes tipos de propriedade. Retire-o desses tipos antes de inativar.** |
| Bloco "O que impede" | Um item por tipo de `details.propertyTypes`: **Hotéis**, **Sede** |
| Ações | **Abrir Vínculos → Propriedades**, **Ver colaboradores** e **Entendi** |

**Ver colaboradores** abre a tela de usuários filtrada pelo setor, por decisão do Tech Lead e da UX/UI de 2026-11-03, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: **Ver vínculos**, com destino em Vínculos → Propriedades ou no detalhe do setor, e o bloqueio sem ação.

A ação **Abrir Vínculos → Propriedades** leva ao que desfaz o bloqueio, a retirada do setor do tipo, e se soma a **Ver colaboradores**, por decisão da PO de 2026-12-10 (DEC-083 q4, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)), que resolve o ponto levantado pela UX/UI na revisão do PR #240, em 2026-11-10.

A inativação do setor só é bloqueada pelo vínculo com algum tipo de propriedade. Usuários, convites, responsabilidades e cargos ativos não bloqueiam, e os convites pendentes ainda associados ao setor são cancelados, por decisões do Tech Lead de 2026-10-31. As responsabilidades do setor continuam existindo e não impedem a inativação, por decisão do Tech Lead de 2026-11-09. Opções não escolhidas: os impedimentos das `RN-ORG-61` a `RN-ORG-64`, com ou sem os cargos ativos. Transferências pendentes não impedem a inativação (`RN-ORG-137`).

Textos validados pela UX/UI em 2026-12-10 nos frames SET 10.01 a SET 10.05 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e as linhas sobre convites só aparecem quando a contagem é maior que zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). O detalhamento do bloqueio é por tipo de propriedade, com um item por tipo em "O que impede" (SET 10.03); o tipo vem de `details.propertyTypes`. As formas no singular não estão nos frames e seguem o plural deles.

### 5.3 Relatório

A tela de relatório de setores está desenhada, mas não entra no MVP por enquanto. Os textos abaixo são dos frames SET 05.1 e SET 05.2.

| Situação | Mensagem |
| --- | --- |
| Gerando o arquivo | **Estamos gerando o relatório. Isso pode levar alguns instantes.**, com o botão **Gerando relatório…** e o texto **Você pode continuar usando o sistema enquanto isso.** |
| Falha na geração | **Não foi possível gerar o relatório. Tente novamente em instantes.**, com a ação **Tentar novamente** e o texto **Se o problema continuar, fale com o suporte.** |
| Arquivo gerado, na exportação da lista | **Relatório de setores baixado.** |

O relatório da lista usa os filtros aplicados, e a mensagem de sucesso não repete esses filtros.

### 5.4 Reativação

**Confirmação** (sem frame)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Reativar setor?** |
| Mensagem | **Este setor volta a ficar ativo e pode receber novos vínculos. Os vínculos anteriores com propriedades, usuários e responsáveis não são restaurados.** |
| Ação principal | **Reativar** |
| Ação secundária | **Cancelar** |

A mensagem segue `RN-ORG-71`.

**Já ativo** (`SECTOR_ALREADY_ACTIVE`, sem frame)

| Título | Mensagem |
| --- | --- |
| **Setor já ativo** | **Este setor já está ativo. Atualizamos a tela com a situação atual.** |

## 6. Cargos

### 6.1 Cadastro e edição

| Situação | Mensagem | Frames |
| --- | --- | --- |
| Nome já usado (`JOB_TITLE_ALREADY_EXISTS`), no campo Nome | **Já existe um cargo com este nome no SURA.** | CARG 02.7 |

A mensagem de nome já usado vale para o cadastro e para a troca de nome, conforme `RN-ORG-78` e `RN-ORG-81`: o nome é único em todo o SURA. O cadastro do cargo não tem setor (`RN-ORG-201`), e por isso não há mensagem de setor inativo. A troca de nome de um cargo com colaboradores ativos é permitida e não gera aviso (`RN-ORG-103`).

### 6.2 Inativação

**Confirmação** (CARG 03.1)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar cargo?** |
| Mensagem | **Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.** |
| Ação principal | **Sim, inativar** |
| Ação secundária | **Manter ativo** |

Os botões seguem o frame CARG 03.1, por decisão de 2026-12-03 registrada na [DEC-031](https://suricatotask.lovable.app/decisoes) (q1). Opção não escolhida: **Inativar** e **Cancelar**, como na inativação de propriedade e de setor.

**Convites e cargos inferiores na confirmação, na conclusão e no serviço indisponível** (CARG 10.01, CARG 10.02, CARG 10.04 e CARG 10.05)

| Situação | Conteúdo |
| --- | --- |
| Confirmação, linha de efeito com convites pendentes (CARG 10.01) | **{m} convites pendentes serão cancelados.** Com um convite: **1 convite pendente será cancelado.** Sem convites, a linha não aparece (CARG 10.02) |
| Confirmação, linha de efeito com cargos inferiores (CARG 10.01 e CARG 10.02) | **Os {k} cargos logo abaixo passam a responder ao {cargo superior}.** Com um cargo: **O cargo logo abaixo passa a responder ao {cargo superior}.** Com o cargo no topo (sem frame): **Os {k} cargos logo abaixo passam ao topo da hierarquia.** Com um cargo: **O cargo logo abaixo passa ao topo da hierarquia.** Sem cargos inferiores, a linha não aparece (DEC-083 q3) |
| Aviso de sucesso com convites cancelados (CARG 10.04) | **Cargo inativado. {m} convites pendentes foram cancelados.** Com um convite: **Cargo inativado. 1 convite pendente foi cancelado.** |
| Serviço de Usuários indisponível (CARG 10.05) | Título **Não foi possível inativar agora** (DEC-083 q2); mensagem **O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado. Tente novamente.**; ações **Tentar novamente** e **Fechar** |
| Falha da consulta prévia, ao abrir a confirmação (sem frame) | O mesmo do CARG 10.05 (DEC-083 q1) |

**Bloqueio** (CARG 10.03, no lugar do CARG 03.2)

| Situação | Título | Mensagem |
| --- | --- | --- |
| Colaboradores ativos no cargo | **Não é possível inativar** | **{n} colaboradores ativos têm este cargo. Passe essas pessoas para outro cargo antes de inativar.** Com um: **1 colaborador ativo tem este cargo. Passe essa pessoa para outro cargo antes de inativar.** |
| Bloco "O que impede" | — | **{n} pessoas ativas** Com uma pessoa: **1 pessoa ativa** |
| Bloco "Não impedem" | — | **{m} convites pendentes** (também com zero) e **{k} cargos abaixo passariam a responder ao cargo de cima** |

As ações do bloqueio são **Ver colaboradores**, que abre a tela de usuários filtrada pelo cargo, e **Entendi**, por decisão do Tech Lead e da UX/UI de 2026-11-03, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: **Ver vínculos**, com destino nos colaboradores do detalhe do cargo ou em Vínculos → Cargos, e o bloqueio sem ação.

Os convites pendentes para o cargo deixaram de bloquear a inativação e são cancelados, por decisão do Tech Lead de 2026-10-31. Opção não escolhida: os convites bloquearem, como na `RN-ORG-100` (em revisão).

Textos validados pela UX/UI em 2026-12-10 nos frames CARG 10.01 a CARG 10.05 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e, na confirmação, as linhas sobre convites e cargos inferiores só aparecem quando a contagem é maior que zero; no bloqueio, "Não impedem" mostra as contagens zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). O valor de `{n}` é `details.linkedUsersCount`; o de `{m}`, `details.effects.pendingInvitationsCount`; e o de `{k}`, `details.effects.subordinatesCount`. As formas no singular e as do cargo no topo não estão nos frames e seguem o plural deles.

Os cargos inferiores ativos não bloqueiam a inativação: cada cargo diretamente abaixo passa a ter como cargo superior o cargo superior do cargo inativado, por decisão do Tech Lead de 2026-10-31, confirmada por ele em 2026-11-05 e registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: os cargos inferiores bloquearem, no mesmo código, com `details.subordinatesCount`, decidida pelo responsável pela Task em 2026-10-31. Quando o cargo inativado está no topo, sem cargo superior, os cargos diretamente abaixo passam ao topo, por decisão do Tech Lead de 2026-11-09, e vale o complemento do cargo no topo, proposto em 2026-11-10, na revisão do PR #240.


### 6.3 Colaboradores do cargo indisponíveis

| Situação | Mensagem |
| --- | --- |
| Serviço de Usuários indisponível, no lugar dos colaboradores do cargo | **Colaboradores indisponíveis no momento.** |

O restante do detalhe do cargo aparece normalmente.

### 6.4 Reativação

**Confirmação** (sem frame)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Reativar cargo?** |
| Mensagem | **Este cargo volta a ficar ativo e pode ser atribuído a novos colaboradores. Os colaboradores que o ocupavam não voltam a ele.** |
| Ação principal | **Reativar** |
| Ação secundária | **Cancelar** |

A mensagem segue `RN-ORG-87`.

**Já ativo** (`JOB_TITLE_ALREADY_ACTIVE`, sem frame)

| Título | Mensagem |
| --- | --- |
| **Cargo já ativo** | **Este cargo já está ativo. Atualizamos a tela com a situação atual.** |

## 7. Textos que o Figma ainda não desenha

Os estados abaixo têm texto proposto neste documento, mas ainda não têm frame: carregamento de detalhe, falha genérica ao salvar, registro não encontrado, validação de e-mail, CNPJ, CEP e telefone, limite da descrição da foto, erro do servidor sem campo identificado, confirmação de inativação concluída, setores do tipo atualizados, erros 400 e 403 dos setores do tipo, foto enviada sem salvar, serviços vizinhos indisponíveis, setor sem presença, setor inativo escolhido e relatório baixado. Também não têm frame a reativação de propriedade, setor e cargo (confirmação, com o campo "Responsável" na propriedade, sucesso, responsável recusado e item que não está inativo), a variante "reativar" da ação sem permissão e os estados da consulta do CEP na propriedade. O texto do cargo cadastrado, na seção 3.3, também é proposto, porque o frame CARG 02.8 cita o setor do cargo.

## 8. Pendências

Decididos desde a versão anterior, e registrados na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md):

- os campos obrigatórios de propriedade e setor (`RN-ORG-198` e `RN-ORG-200`), aplicados na seção 3.4;
- os convites pendentes bloqueiam a inativação de propriedade, de setor e de cargo (`RN-ORG-16`, `RN-ORG-63` e `RN-ORG-100`). O contrato usa `PROPERTY_HAS_LINKED_USERS`, com `details.pendingInvitationsCount`, `SECTOR_HAS_LINKED_USERS` e `JOB_TITLE_HAS_LINKED_USERS`;
- o nome de cargo duplicado é recusado com `JOB_TITLE_ALREADY_EXISTS`;
- o cargo é do catálogo e pode constar da lista de cargos de vários setores (`RN-ORG-201`).

O código `JOB_TITLE_HAS_LINKED_USERS`, na inativação do cargo e na retirada do cargo da lista do setor, foi decidido pelo Tech Lead em 2026-10-31, registrado na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: `JOB_TITLE_IN_USE` nas duas operações, ou um código próprio na retirada.

Os títulos dos bloqueios de inativação seguem este documento, **Não é possível inativar**, e os frames SET 03.2 e CARG 03.2 devem ser revistos, por decisão da UX/UI de 2026-10-30, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: este documento adotar os títulos dos frames.

O aviso a quem enviou cada convite cancelado é da SPEC-040 — Notificações do SURA (DEC-048 q1 e DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)), e não desta versão: até ele existir, nenhum texto deste documento promete o aviso. A decisão do Tech Lead de 2026-11-05, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), de que o aviso vai no aplicativo, fica para a SPEC-040.

A lista de cargos do setor passou para o menu Vínculos, por decisão do Tech Lead de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). A mensagem de retirada de cargo de um setor com ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`) está na seção 5.1 das Mensagens de Vínculos, redigida na [TASK-UX-016](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md).

> **PENDENTE:** falta definir como "Ver alterações", no conflito de edição, apresenta o que mudou.

Os textos de reativação de propriedade e de setor (seções 4.6 e 5.4) seguem o contrato publicado pela [TASK-DOC-047](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md): `PROPERTY_NOT_INACTIVE`, para a propriedade ativa, `SECTOR_ALREADY_ACTIVE` e o responsável obrigatório (`managerId`) na reativação da propriedade, por decisões do Tech Lead de 2026-10-22 e 2026-10-23.

> **PENDENTE:** no cargo, `JOB_TITLE_ALREADY_ACTIVE` ainda é desenho provisório no contrato. Se a operação for idempotente, o texto de cargo já ativo (seção 6.4) deixa de ser usado.

> **PENDENTE:** a `RN-ORG-28` (em revisão) pede que os setores da propriedade reativada sejam associados de novo, mas os setores vêm do tipo da propriedade (ADR-017). A confirmação da seção 4.6 não cita setores até a conciliação.

O preenchimento pelo CEP no cadastro e na edição de propriedade foi decidido pela UX/UI em 2026-10-23, em resposta à pendência da [TASK-UX-018](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md).

> **PENDENTE:** decidir se o CEP inválido usa o texto desta área ("Informe um CEP válido.") ou o do autocadastro ("CEP inválido. Confira os números digitados.").

## 9. Referências

- [Especificação de UX/UI — Estrutura Organizacional](../especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), que usa estas mensagens;
- [TASK-UX-014 — Definir o conteúdo e as mensagens das telas de Estrutura Organizacional](../../09-tasks/ux-ui/task-ux-014-definir-mensagens-de-estrutura-organizacional.md), Task deste documento;
- [TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](../../09-tasks/ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md);
- [TASK-UX-018 — Especificar a reativação e o preenchimento do endereço pelo CEP em Estrutura Organizacional](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md), origem das mensagens de reativação e do CEP;
- [Especificação de UX/UI — Usuários](../especificacoes/especificacao-de-ux-ui-usuarios.md), textos da consulta do CEP no autocadastro, e [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [Inventário de wireframes](../figma/inventario-de-wireframes.md), com os links dos frames citados;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), em revisão;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Conteúdo e Mensagens — Recuperação e Política de Senha](mensagens-de-recuperacao-e-politica-de-senha.md), modelo de redação e de organização deste documento.
