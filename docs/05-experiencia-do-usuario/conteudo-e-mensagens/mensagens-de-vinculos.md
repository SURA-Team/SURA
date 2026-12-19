---
tipo: ux
status: aprovado
modulo:
  - estrutura-organizacional
  - usuarios
area: ux-ui
atualizado_em: 2026-12-19
tags:
  - tipo/ux
  - status/aprovado
  - area/ux-ui
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# Conteúdo e Mensagens — Vínculos

**S.U.R.A. — Estrutura Organizacional e Usuários**

## 1. Objetivo e escopo

Este documento define os textos das mensagens das telas do menu Vínculos, citadas na [Especificação de UX/UI — Vínculos](../especificacoes/especificacao-de-ux-ui-vinculos.md). É entregável da [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md).

Os textos dos estados que o Figma desenha foram transcritos dos frames da seção VÍNCULOS do arquivo WIREFRAME em 2026-10-21, e o frame é a fonte. Os de Propriedades, de Setores e de Cargos seguem os frames VINC 08.01 a 08.61 da página SPEC 008 — VÍNCULOS, revistos em 2026-12-09 e transcritos em 2026-12-13, que substituem os VINC 03.x a 05.x e 09 a 16 nessas telas; os links estão em "Telas e frames do Figma" da [SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md). Os textos marcados como "proposto" ainda não têm frame, ou corrigem um frame, e são proposta de redação. Nenhum texto cria regra nova.

Fora do escopo: títulos, rótulos e textos de ajuda das telas, que estão nos frames e na especificação; as mensagens dos cadastros de setor, de cargo e de perfil, salvo o aviso de perfis não gravados (6.3); e as mensagens dos setores do tipo de propriedade, que continuam na seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e são só referenciadas aqui (seção 4).

### 1.1 Princípios

Valem os princípios e o padrão de UX Writing da seção 2 do Conteúdo e Mensagens — Estrutura Organizacional. Em resumo, e com o que é próprio de Vínculos:

1. Nenhuma mensagem de erro repete o valor digitado. Os nomes que aparecem nas mensagens — de setor, de cargo, de perfil ou de propriedade — vêm do servidor, e não do que a pessoa digitou. O único texto digitado que as telas repetem é o termo de busca nos estados de nenhum resultado, como nos frames ([ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)).
2. Nenhuma mensagem mostra o nome técnico de uma permissão, o código de um perfil, de um escopo ou o código interno de um cargo ([ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)). As permissões aparecem pela descrição do catálogo.
3. Toda gravação de Vínculos é em lote: quando ela é recusada, a mensagem diz que nada foi alterado.
4. Em mensagens com número, usar o singular quando for 1 e omitir a parte que for zero.
5. Usar "cargo superior", "árvore de cargos", "perfil" e "permissão", como nos frames.

## 2. Estados das listas e das seleções

Textos dos frames VINC 08.xx (Propriedades, Setores e Cargos), de Tipos (VINC 02.3 e 02.4) e de Permissões do perfil (VINC 06.2.2 e 06.2.5). Os frames da lista de Perfis seguem o modelo de 2026-10-21, trocando a entidade.

| Estado | Título | Texto | Ação |
| --- | --- | --- | --- |
| Carregando | — | **Carregando <setores, cargos, perfis…>…** | — |
| Lista vazia, setores (VINC 08.25) | **Nenhum setor cadastrado ainda** | **Cadastre um setor para escolher os cargos dele.** | **Adicionar setor**, na barra fixa |
| Lista vazia, cargos (VINC 08.46) | **Nenhum cargo cadastrado ainda** | **Cadastre um cargo para definir a árvore de cargos.** | **Adicionar cargo**, na barra fixa |
| Lista vazia, perfis | **Nenhum perfil cadastrado ainda** | **Cadastre o primeiro perfil para começar a organizar os vínculos.** | **Adicionar perfil** |
| Seleção vazia, setores do tipo (VINC 08.15) | **Nenhum setor ativo cadastrado** | **Cadastre um setor para vinculá-lo a este tipo de propriedade.** | **Adicionar setor** |
| Seleção vazia, cargos do setor (VINC 08.36) | **Nenhum cargo ativo no catálogo** | **Cadastre um cargo para incluí-lo neste setor.** | **Adicionar cargo** |
| Seleção vazia, cargo superior (VINC 08.57) | **Nenhum cargo disponível** | **Não há outro cargo ativo para ficar acima deste. Cadastre um cargo ou deixe este no topo.** | **Adicionar cargo** |
| Seleção vazia, permissões do perfil | **Nenhuma permissão disponível** | **Este perfil ainda não tem permissões para marcar.** (ver seção 10) | — |
| Nenhum resultado, setores (VINC 08.26) | **Nenhum setor encontrado** | **Nenhum setor corresponde a "<termo>".** | **Limpar busca** |
| Nenhum resultado, cargos (VINC 08.47) | **Nenhum cargo encontrado** | **Não encontramos cargos com "<termo>".** | **Limpar busca** |
| Erro de carregamento (VINC 08.04, 08.16, 08.27, 08.37, 08.48 e 08.59) | **Não foi possível carregar <os tipos de propriedade, os setores do tipo, os setores, os cargos do setor, os cargos, a árvore de cargos, os perfis, os tipos de vínculo…>** | **Confira sua internet e tente novamente.** | **Tentar novamente** |
| Sem permissão (VINC 08.05, 08.17, 08.28, 08.38, 08.49 e 08.60) | **Você não tem acesso a esta área** | **Peça acesso a um administrador para ver os vínculos.** | **Voltar ao início** |

Os textos de erro de carregamento e de sem permissão valem em todo o menu Vínculos, inclusive nos tipos e em Perfis, para as telas não divergirem (D16 da [pesquisa da SPEC-008](../../../specs/008-vinculos/research.md)).

Os textos da [DEC-046](https://suricatotask.lovable.app/decisoes) (q3), de 2026-12-07, para a seleção vazia e para a lista completa deixaram de valer: a UX/UI (Bee) registrou em 2026-12-09 que a decisão não se aplica, porque a lista completa saiu das telas ([DEC-045](https://suricatotask.lovable.app/decisoes) q1).

Na escolha do tipo de vínculo, o rodapé é **Você vê só os tipos que pode consultar ou editar.**, e os cartões mostram **Pode editar** ou **Só consulta**. Na escolha entre Sede e Hotéis, os cartões mostram **Pode editar** ou **Só ver** (VINC 08.01 e 08.02).

Na seleção aberta só para consulta, o aviso acima da lista é **Você pode ver, mas não editar, os setores deste tipo.** (VINC 08.12) ou **Você pode ver, mas não editar, os cargos deste setor.** (VINC 08.33).

## 3. Gravação

### 3.1 Falta de permissão na gravação

Quando o servidor recusa a gravação com `FORBIDDEN`, valem os textos da seção 3.1 do Conteúdo e Mensagens — Estrutura Organizacional, com a ação "alterar" e a entidade do vínculo:

| Elemento | Conteúdo |
| --- | --- |
| Título | **Sem permissão para esta ação** |
| Texto | **Seu perfil não permite alterar <os setores do tipo, os cargos do setor, os perfis do cargo, o cargo superior ou as permissões do perfil>. Fale com o administrador do SURA.** |
| Ação | **Entendi** |

Proposto: não há frame de Vínculos para este estado.

### 3.2 Sucesso, descarte e conflito

| Situação | Título | Texto | Ações | Frames |
| --- | --- | --- | --- | --- |
| Alterações salvas nos setores do tipo, nos cargos do setor e no cargo superior | — | **Alterações salvas.** | Aviso na tela, que some sozinho | VINC 08.10, 08.32 e 08.54 |
| Alterações salvas nos perfis do cargo e nas permissões do perfil | **Alterações salvas** | **As alterações foram salvas e registradas.** | **Fechar** | VINC 09.3 e 09.4 |
| Item cadastrado pelo "+ Adicionar" da seleção | — | **Setor cadastrado e marcado. Salve para aplicar.** ou **Cargo cadastrado e marcado. Salve para aplicar.** | Aviso na tela, que some sozinho | VINC 08.13 e 08.34 |
| Descartar alterações | **Descartar alterações?** | **Você tem alterações não salvas. Se sair agora, elas serão perdidas.** | **Sim, descartar** e **Continuar editando** | VINC 08.18, 08.39 e 10.4 |
| Conflito, setores do tipo | **Esta lista foi alterada** | **Outra pessoa mudou os setores enquanto você editava. Atualize a tela para ver como está agora.** | **Atualizar e revisar**, no lugar de **Salvar alterações** | VINC 08.19 |
| Conflito, cargos do setor | **Esta lista foi alterada** | **Outra pessoa mudou os cargos do setor enquanto você editava. Atualize a tela para ver como está agora.** | **Atualizar e revisar**, no lugar de **Salvar alterações** | VINC 08.40 |

O **Sim, descartar** e o **Salvar alterações ({n})** da barra fixa das seleções, com {n} igual à quantidade de mudanças, são da UX/UI, de 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1). O **Recarregar e revisar** da mesma decisão deu lugar ao **Atualizar e revisar** dos frames VINC 08.19 e 08.40, na revisão dos frames de 2026-12-09 ([SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md)).

Durante a gravação, o botão mostra **Salvando…** (VINC 08.09). Nas seleções, o item mudado tem o selo **Adicionado** ou **Retirado**, e o recém-cadastrado, também o selo **Novo**, pela UX/UI (Bee) em 2026-12-09, na [DEC-064](https://suricatotask.lovable.app/decisoes) (q1).

Nas telas de Vínculos, estes textos substituem, para os setores do tipo, o texto adaptado do conflito da seção 3.5 e o "Setores atualizados." da seção 3.3 do Conteúdo e Mensagens — Estrutura Organizacional, que não tinham frame.

Em Cargos, que tem duas gravações, o cargo superior usa o aviso na tela (VINC 08.54), e o pop-up dos perfis diz o que foi salvo (proposto): **Os perfis do cargo foram salvos e registrados.**

### 3.3 Erro de gravação

Aviso acima da seleção, que continua na tela.

Nos setores do tipo, nos cargos do setor e no cargo superior, o serviço indisponível e a falta de internet têm texto próprio, com **Tentar novamente**, que repete a gravação:

| Situação | Título | Texto | Frames |
| --- | --- | --- | --- |
| Serviço indisponível (HTTP 503) | **Serviço indisponível** | **O sistema não respondeu. Nada foi salvo. Tente novamente em alguns instantes.** | VINC 08.21 |
| Sem internet, nas seleções | — | **Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar.** | VINC 08.22 e 08.43 |
| Sem internet, no cargo superior | — | **Sem internet. Sua escolha continua aqui e pode ser salva quando a internet voltar.** | VINC 08.61 |

Nas demais falhas, e nos perfis do cargo e nas permissões do perfil, vale o texto da tabela abaixo. Proposto: os frames não o desenham, e ele segue o PROP 06.4.

| Seleção | Texto |
| --- | --- |
| Setores do tipo | **Não foi possível salvar os setores do tipo. Tente novamente em instantes.** (seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional, PROP 06.4) |
| Cargos do setor | **Não foi possível salvar os cargos do setor. Tente novamente em instantes.** |
| Perfis do cargo | **Não foi possível salvar os perfis do cargo. Nada foi alterado. Tente novamente em instantes.** |
| Cargo superior | **Não foi possível salvar o cargo superior. Nada foi alterado. Tente novamente em instantes.** |
| Permissões do perfil | **Não foi possível salvar as permissões do perfil. Nada foi alterado. Tente novamente em instantes.** |

## 4. Propriedades

Em Vínculos → Propriedades valem os textos da seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional, como determina a TASK-UX-016: aviso de alcance, nenhum setor marcado, erro ao salvar, setor inexistente, setor não permitido e retirada bloqueada, com a lista das propriedades que impediram a retirada. Os convites pendentes deixaram de impedir a retirada de setor do tipo e passam a ser cancelados, por decisão do Tech Lead de 2026-10-31; os textos dos convites estão na seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional.

O aviso de alcance segue os frames VINC 10.01 e VINC 10.02, que acrescentam ao VINC 08.08 as linhas do setor que sai e dos convites a cancelar, sem a quantidade de propriedades, que ainda não tem fonte (SPEC-011): **A mudança vale para todas as propriedades deste tipo** / **Os setores marcados passam a valer em todas as propriedades do tipo {tipo}.**, com **Salvar alterações** e **Voltar**. A revisão dos frames de 2026-12-09 ([SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md)) substitui o texto do VINC 14, da [DEC-033](https://suricatotask.lovable.app/decisoes) (q1), com **Salvar troca**.

**Retirada bloqueada** (`SECTOR_HAS_LINKED_USERS`, VINC 10.03, no lugar do VINC 08.20 e do VINC 12.1)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Não é possível retirar o setor**; com vários setores, **Não é possível retirar os setores** (proposto) |
| Texto | **{setor} tem pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar. Nada foi alterado.** |
| Lista | Um item por propriedade de `details`: **{propriedade}** com **{n} pessoas** (com uma: **1 pessoa**) |
| Ação | **Entendi** (DEC-033 q5) |

Textos validados pela UX/UI em 2026-12-10 no frame VINC 10.03 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e as linhas sobre convites só aparecem quando a contagem é maior que zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)).

O frame VINC 12.1 (**Não é possível retirar o setor** / **Financeiro tem 3 pessoas e 1 convite pendente. Transfira as pessoas e cancele o convite antes de retirar.**, com **Entendi**) foi alinhado à lista das propriedades que impediram a retirada no VINC 10.03, que o substitui, por decisão da UX/UI de 2026-10-30, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: a seção 4.5 adotar o texto do VINC 12.1.

A retirada bloqueada de setor do tipo segue o frame VINC 10.03, que substitui o VINC 08.20, com a lista das propriedades que a impediram e só **Entendi**, pela UX/UI (Bee) em 2026-12-09, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q5). Opção não escolhida: manter o **Ver colaboradores** da DOC-066 (b6 e b8).

## 5. Setores

### 5.1 Cargos do setor

**Confirmação da retirada** (VINC 10.04 e VINC 10.05)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Retirar cargos do setor?** |
| Texto | **{cargo} sai do setor {setor}. O cargo continua ativo nos outros setores.** |
| Linha de efeito, com convites pendentes (VINC 10.04) | **{m} convites pendentes serão cancelados.** Com um convite: **1 convite pendente será cancelado.** Sem convites, a linha não aparece (VINC 10.05) |
| Ações | **Sim, retirar e salvar** e **Voltar** |
| Aviso de sucesso com convites cancelados (VINC 10.07) | **Alterações salvas. {m} convites pendentes foram cancelados.** Com um convite: **Alterações salvas. 1 convite pendente foi cancelado.** |
| Serviço de Usuários indisponível ou falha da consulta prévia | VINC 10.08 (DEC-083 q1) |

**Retirada bloqueada** (`JOB_TITLE_HAS_LINKED_USERS`, VINC 10.06, no lugar do VINC 08.41 e do VINC 12.2)

| Elemento | Conteúdo |
| --- | --- |
| Título | **Não é possível retirar o cargo**; com vários cargos, **Não é possível retirar os cargos** (proposto) |
| Texto | **Estes cargos têm pessoas ativas no setor {setor}. Transfira as pessoas antes de retirar. Nada foi alterado.** |
| Lista | Um item por cargo de `details.jobTitles`: **{cargo}** com **{n} pessoas ativas** (com uma: **1 pessoa ativa**) |
| Ação | **Entendi** (DEC-033 q5) |

A recusa segue a `RN-ORG-203` (em revisão): só os ocupantes ativos do setor, em qualquer propriedade em que ele está presente, impedem a retirada, e `details.jobTitles` traz a quantidade de ocupantes por cargo, sem separá-la por propriedade. Os convites pendentes para o cargo no setor são cancelados. O código é `JOB_TITLE_HAS_LINKED_USERS`. Fonte: decisões do Tech Lead e do responsável pela Task de 2026-10-31, registradas na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: os convites pendentes também impedirem a retirada; quantidades por cargo e por propriedade; `JOB_TITLE_IN_USE` ou um código próprio na retirada.

Textos validados pela UX/UI em 2026-12-10 nos frames VINC 10.04 a VINC 10.08 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar dos propostos em 2026-11-07 na TASK-DOC-066: os convites pendentes não aparecem como impedimento, e as linhas sobre convites só aparecem quando a contagem é maior que zero. Nenhum texto diz que quem enviou o convite será avisado: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). O valor de `{m}` é `details.effects.pendingInvitationsCount`, o total que conta os convites pendentes de todos os cargos retirados no setor, inclusive dos que não têm ocupantes e por isso não aparecem em `details.jobTitles`, por decisão do responsável pela Task de 2026-11-10, na revisão do PR #240. Opção não escolhida: `{m}` somar só os convites dos cargos que bloquearam.

O nome do cargo e as contagens do bloqueio vêm de `details.jobTitles`. As formas no singular não estão nos frames e seguem o plural deles.

**Nenhum cargo marcado, ao salvar** (VINC 08.31): a lista vazia é permitida, mas pede confirmação antes de gravar, pela UX/UI (Bee) em 2026-12-09, na [DEC-064](https://suricatotask.lovable.app/decisoes) (q2).

| Elemento | Conteúdo |
| --- | --- |
| Título | **O setor vai ficar sem cargos** |
| Texto | **Tudo bem, isso é permitido.** |
| Ação principal | **Salvar mesmo assim** |
| Ação secundária | **Voltar**, que fecha sem gravar e mantém a seleção |

**Setor inativo** (`SECTOR_ALREADY_INACTIVE`, VINC 08.42), em pop-up:

| Elemento | Conteúdo |
| --- | --- |
| Título | **Este setor está inativo** |
| Texto | **Não é possível mudar os cargos de um setor inativo. Reative o setor para editar. Nada foi alterado.** |
| Ação | **Entendi** |

**Outras recusas** (propostas)

| Situação | Texto |
| --- | --- |
| Cargo inexistente ou inativo (HTTP 400) | **Um dos cargos selecionados não existe mais ou foi inativado. Nenhuma alteração foi feita. Atualize a lista e tente de novo.** |

## 6. Cargos

### 6.1 Perfis do cargo

| Situação | Texto |
| --- | --- |
| Nota fixa do bloco | **Os perfis valem para os próximos convites e transferências. Quem já ocupa o cargo mantém os perfis que tem.** |
| Nenhum perfil marcado, ao salvar (cargo sem perfil) | **Selecione ao menos um perfil para o cargo.** |
| Cargo que ainda não tem perfil, ao abrir | **Este cargo ainda não tem perfil e não pode receber convites. Selecione ao menos um perfil e salve.** |
| Cartão da lista de um cargo sem perfil | **Sem perfil** |
| Cargo inexistente ou inativo (`VALIDATION_ERROR` em `jobTitleId`) | **Este cargo não existe mais ou foi inativado. Nada foi alterado. Volte à lista e tente de novo.** |

Todos propostos: o VINC 05.2 ainda não tem o bloco de perfis. A primeira linha é a mensagem de cargo sem perfil pedida pela TASK-UX-016, e segue o modelo de "Selecione ao menos um setor para o tipo.". O botão "+ Adicionar perfil" segue o VINC 17.

### 6.2 Cargo superior

Mensagens no campo "Cargo superior". Nada muda quando a escolha é recusada.

| Recusa | Texto | Frame |
| --- | --- | --- |
| O próprio cargo (`VALIDATION_ERROR` em `parentJobTitleId`) | **Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.** | proposto |
| Ciclo (`JOB_TITLE_HIERARCHY_CYCLE`) | **Escolha outro cargo. Este já está abaixo do cargo que você está editando.** | VINC 08.55 |
| Cargo inativo (`VALIDATION_ERROR` em `parentJobTitleId`) | **Este cargo foi inativado. Escolha outro cargo.** | VINC 08.56 |

O VINC 08.55 corrige o VINC 13.1, que descrevia o ciclo ao contrário. O texto do próprio cargo continua proposto: nenhum frame o desenha.

Textos fixos da tela (VINC 08.50 e 08.51): a ajuda do campo, **Quem fica acima deste cargo na árvore de cargos.**; a nota, **Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais.**; e, na folha de escolha, **Escolha quem fica acima**, **O próprio cargo e os que estão abaixo dele não aparecem aqui.** e **Confirmar**.

A opção que deixa o cargo no topo da árvore é **Sem cargo superior** (VINC 08.51), o mesmo texto que os cartões da lista usam.

### 6.3 Cadastro do cargo — perfis não gravados

Aviso do cadastro do cargo quando o cargo é criado e a gravação dos perfis falha (ADR-030), conforme o VINC 07.5:

| Elemento | Conteúdo |
| --- | --- |
| Título | **Perfis não gravados** |
| Texto | **O cargo foi cadastrado, mas os perfis não foram gravados. Conclua em Vínculos → Cargos.** |
| Ação principal | **Ir para Vínculos** |
| Ação secundária | **Agora não** |

Este é o texto pedido pela seção 7.2 da Especificação de UX/UI — Estrutura Organizacional. Enquanto o cargo não tiver perfil, ele não recebe convite; a tela de Vínculos → Cargos explica isso com o texto de 6.1.

## 7. Perfis

### 7.1 Permissões do perfil

**Grupos de módulo** (propostos, a partir do prefixo do serviço): **Autenticação e acessos** (`auth`), **Estrutura organizacional** (`structures`), **Usuários** (`users`) e **Arquivos** (`files`). Os três últimos estão no VINC 06.2.

**Alcance de cada permissão** (proposto, a partir dos significados do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)):

| Valor | Rótulo |
| --- | --- |
| sem escopo | **Sem restrição** |
| `self` | **Só a própria pessoa** |
| `team` | **A equipe da pessoa** |
| `sector` | **O setor da pessoa** |
| `property` | **A propriedade da pessoa** |
| `managementChain` | **As pessoas abaixo dela na gestão** |

O rótulo do seletor é **Alcance**. Só aparecem os valores de `allowedScopes` da permissão.

**Mensagens** (propostas)

| Situação | Texto |
| --- | --- |
| Perfil `admin` | **O perfil Administrador tem todas as permissões do SURA, inclusive as que forem criadas depois. Elas não podem ser editadas.** |
| Permissão ou alcance recusado (`VALIDATION_ERROR`) | **Uma das permissões ou dos alcances escolhidos não está mais disponível. Nenhuma alteração foi feita. Atualize a tela e tente de novo.** |
| Auth API indisponível (HTTP 503) | Texto de 3.3 |

A recusa não cita a permissão recusada, porque o servidor a informa só pelo código em `details.field`.

## 8. Aviso de administrador único

Aviso fixo no topo da tela Vínculos, para quem tem o `admin`, enquanto houver um único administrador ativo (VINC 08 e ADR-030):

| Elemento | Conteúdo |
| --- | --- |
| Título | **Só existe um administrador** |
| Texto | **O SURA precisa de ao menos dois. Dê o perfil de administrador a mais uma pessoa.** |
| Link | **Ver perfis** |

O aviso não tem ação de fechar.

## 9. Textos que o Figma ainda não desenha

Têm texto proposto, sem frame: falta de permissão na gravação (3.1), sucesso dos perfis do cargo (3.2), erros de gravação que não são serviço indisponível nem falta de internet (3.3), título da retirada bloqueada de vários cargos e cargo inexistente ou inativo nos cargos do setor (5.1), todas as mensagens de perfis do cargo (6.1), recusa pelo próprio cargo (6.2) e grupos, alcances e mensagens das permissões do perfil (7.1). **Limpar seleção**, botão de texto ao lado do contador dos setores do tipo, é da UX/UI, de 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q2), e está no VINC 08.06.

## 10. Pendências

> **PENDENTE:** o texto do VINC 06.2.2, "Este perfil ainda não tem permissões para marcar.", descreve o perfil, mas o estado vazio é o do catálogo sem permissões registradas. Proposta, a confirmar no frame: **Nenhum serviço registrou permissões ainda.**

> **PENDENTE:** definir o destino do link "Ver perfis" do aviso de administrador único (Especificação de UX/UI — Vínculos, seção 6.1).

> **PENDENTE:** o uso de `SECTOR_ALREADY_INACTIVE` em `replaceSectorJobTitles` é desenho provisório no contrato; as mensagens de 5.1 seguem esse código até a decisão.

## 11. Referências

- [Especificação de UX/UI — Vínculos](../especificacoes/especificacao-de-ux-ui-vinculos.md), que usa estas mensagens;
- [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md), Task deste documento;
- [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), modelo de redação e textos reaproveitados;
- [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml).
