---
tipo: ux
status: aprovado
modulo:
  - estrutura-organizacional
  - usuarios
area: ux-ui
atualizado_em: 2026-12-07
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

Os textos dos estados que o Figma desenha foram transcritos dos frames da seção VÍNCULOS do arquivo WIREFRAME em 2026-10-21, e o frame é a fonte. Os textos marcados como "proposto" ainda não têm frame, ou corrigem um frame, e são proposta de redação. Nenhum texto cria regra nova.

Fora do escopo: títulos, rótulos e textos de ajuda das telas, que estão nos frames e na especificação; as mensagens dos cadastros de setor, de cargo e de perfil, salvo o aviso de perfis não gravados (6.3); e as mensagens dos setores do tipo de propriedade, que continuam na seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e são só referenciadas aqui (seção 4).

### 1.1 Princípios

Valem os princípios e o padrão de UX Writing da seção 2 do Conteúdo e Mensagens — Estrutura Organizacional. Em resumo, e com o que é próprio de Vínculos:

1. Nenhuma mensagem de erro repete o valor digitado. Os nomes que aparecem nas mensagens — de setor, de cargo, de perfil ou de propriedade — vêm do servidor, e não do que a pessoa digitou. O único texto digitado que as telas repetem é o termo de busca nos estados de nenhum resultado, como nos frames ([ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)).
2. Nenhuma mensagem mostra o nome técnico de uma permissão, o código de um perfil, de um escopo ou o código interno de um cargo ([ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)). As permissões aparecem pela descrição do catálogo.
3. Toda gravação de Vínculos é em lote: quando ela é recusada, a mensagem diz que nada foi alterado.
4. Em mensagens com número, usar o singular quando for 1 e omitir a parte que for zero.
5. Usar "cargo superior", "árvore de cargos", "perfil" e "permissão", como nos frames.

## 2. Estados das listas e das seleções

Textos dos frames de Setores (VINC 04.1.1 a 04.1.5), de Tipos (VINC 02.3 e 02.4) e de Permissões do perfil (VINC 06.2.2 e 06.2.5). Os frames das demais listas e seleções seguem o mesmo modelo, trocando a entidade.

| Estado | Título | Texto | Ação |
| --- | --- | --- | --- |
| Carregando | — | **Carregando <setores, cargos, perfis…>…** | — |
| Lista vazia | **Nenhum <setor, cargo ou perfil> cadastrado ainda** | **Cadastre o primeiro <setor> para começar a organizar os vínculos.** | **Adicionar <setor>** |
| Seleção vazia, setores do tipo | **Nenhum setor no tipo** | **Adicione os setores usados nas propriedades do tipo <Hotéis ou Sede>.** | **Adicionar setor** |
| Seleção vazia, cargos do setor | **Nenhum cargo no setor** | **Adicione os cargos que existem neste setor.** | **Adicionar cargo** |
| Lista completa sem nenhum item ativo, sem busca (VINC 15 e VINC 16) | **Nenhum resultado** | **Nenhum <setor ou cargo> cadastrado.** | **+ Cadastrar novo <setor ou cargo>** |
| Seleção vazia, cargo superior | **Nenhum cargo disponível** | **Cadastre um cargo para escolher o cargo superior.** | **Adicionar cargo** |
| Seleção vazia, permissões do perfil | **Nenhuma permissão disponível** | **Este perfil ainda não tem permissões para marcar.** (ver seção 10) | — |
| Nenhum resultado | **Nenhum <setor> encontrado** | **Não encontramos <setores> para "<termo>". Revise a busca ou limpe os filtros.** | **Limpar busca** |
| Erro de carregamento | **Não foi possível carregar os <setores, cargos, perfis, tipos de vínculo…>** | **Verifique sua conexão e tente novamente.** | **Tentar novamente** |
| Sem permissão | **Você não tem acesso a esta área** | **Fale com um administrador para liberar a visualização de <setores>.**; nos tipos, **…liberar o acesso aos tipos de vínculo.**; nas permissões, **…liberar o acesso às permissões do perfil.** | **Voltar ao início** |

Os textos da seleção vazia de setores do tipo e de cargos do setor e da lista completa sem nenhum item ativo, que os frames não desenham, são da UX/UI (Bee), de 2026-12-07, na [DEC-046](https://suricatotask.lovable.app/decisoes) do Suricato (q3). Na lista completa, a busca sem resultado segue o VINC 16.1.

Na escolha do tipo de vínculo, o rodapé é **Você vê só os tipos que pode consultar ou editar.**, e os cartões mostram **Pode editar** ou **Só consulta**.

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
| Alterações salvas | **Alterações salvas** | **As alterações foram salvas e registradas.** | **Fechar** | VINC 09.1 a 09.4 |
| Descartar alterações | **Descartar alterações?** | **Você tem alterações não salvas. Se sair agora, elas serão perdidas.** | **Sim, descartar** e **Continuar editando** | VINC 10.1 a 10.4 |
| Conflito, setores do tipo | **Esta lista foi alterada** | **Outra pessoa alterou os setores do tipo enquanto você editava. Recarregue para ver a versão mais recente.** | **Recarregar e revisar**, no lugar de **Salvar alterações** | VINC 11.1 |
| Conflito, cargos do setor | **Esta lista foi alterada** | **Outra pessoa alterou os cargos do setor enquanto você editava. Recarregue para ver a versão mais recente.** | **Recarregar e revisar**, no lugar de **Salvar alterações** | VINC 11.2 |

Os rótulos **Sim, descartar** e **Recarregar e revisar**, e o **Salvar alterações ({n})** da barra fixa das seleções, com {n} igual à quantidade de mudanças, seguem os frames revisados, por decisão da UX/UI de 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1). Opção não escolhida: **Descartar** e **Recarregar**, da versão anterior desta seção.

Nas telas de Vínculos, estes textos substituem, para os setores do tipo, o texto adaptado do conflito da seção 3.5 e o "Setores atualizados." da seção 3.3 do Conteúdo e Mensagens — Estrutura Organizacional, que não tinham frame.

Em Cargos, que tem duas gravações, o texto de sucesso diz qual foi salva (proposto): **Os perfis do cargo foram salvos e registrados.** ou **O cargo superior foi salvo e registrado.**

### 3.3 Erro de gravação

Aviso acima da seleção, que continua na tela. Proposto: os frames não desenham o erro de gravação de Vínculos, e o texto segue o PROP 06.4.

| Seleção | Texto |
| --- | --- |
| Setores do tipo | **Não foi possível salvar os setores do tipo. Tente novamente em instantes.** (seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional, PROP 06.4) |
| Cargos do setor | **Não foi possível salvar os cargos do setor. Tente novamente em instantes.** |
| Perfis do cargo | **Não foi possível salvar os perfis do cargo. Nada foi alterado. Tente novamente em instantes.** |
| Cargo superior | **Não foi possível salvar o cargo superior. Nada foi alterado. Tente novamente em instantes.** |
| Permissões do perfil | **Não foi possível salvar as permissões do perfil. Nada foi alterado. Tente novamente em instantes.** |

## 4. Propriedades

Em Vínculos → Propriedades valem os textos da seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional, como determina a TASK-UX-016: aviso de alcance, nenhum setor marcado, erro ao salvar, setor inexistente, setor não permitido e retirada bloqueada, com a lista das propriedades que impediram a retirada. Os convites pendentes deixaram de impedir a retirada de setor do tipo e passam a ser cancelados, com notificação, no aplicativo, a quem enviou cada convite, por decisão do Tech Lead de 2026-10-31; a revisão dos textos da seção 4.5 está registrada como pendência no próprio Conteúdo e Mensagens — Estrutura Organizacional.

O frame VINC 12.1 (**Não é possível retirar o setor** / **Financeiro tem 3 pessoas e 1 convite pendente. Transfira as pessoas e cancele o convite antes de retirar.**, com **Entendi**) deve ser alinhado à seção 4.5, com a lista das propriedades que impediram a retirada, por decisão da UX/UI de 2026-10-30, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: a seção 4.5 adotar o texto do VINC 12.1.

O aviso de alcance segue o frame VINC 14, sem a quantidade de propriedades, que ainda não tem fonte (SPEC-011): **Esta troca vale para todo o tipo** / **Os setores marcados passam a valer em todas as propriedades do tipo {tipo}. Setores desmarcados deixam de ser oferecidos nelas.**, com **Salvar troca** e **Voltar**. A seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional passou a trazer esse texto no lugar do PROP 06.1, por decisão da UX/UI de 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1). Opção não escolhida: o VINC 14 se alinhar ao texto do PROP 06.1.

A retirada bloqueada de setor do tipo tem **Ver colaboradores**, que abre a lista de usuários filtrada pelo setor, e **Entendi**, e o complemento dos convites segue a seção 4.5, conforme a seção 5.1 abaixo.

## 5. Setores

### 5.1 Cargos do setor

**Retirada bloqueada** (`JOB_TITLE_HAS_LINKED_USERS`, VINC 12.2)

| Situação | Título | Texto |
| --- | --- | --- |
| Um cargo bloqueado | **Não é possível retirar o cargo** | **{cargo} tem {n} ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.** |
| Vários cargos bloqueados | **Não é possível retirar os cargos** | **Alguns cargos têm ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.** |
| Lista, com vários cargos | — | Um item por cargo de `details.jobTitles`: **{cargo}: {n} ocupantes** |
| Complemento, com convites pendentes | — | **Ao retirar, {m} convites pendentes para os cargos retirados neste setor serão cancelados.** Com um convite: **Ao retirar, 1 convite pendente será cancelado.** |

A recusa segue a `RN-ORG-203` (em revisão): só os ocupantes ativos do setor, em qualquer propriedade em que ele está presente, impedem a retirada, e `details.jobTitles` traz a quantidade de ocupantes por cargo, sem separá-la por propriedade. Os convites pendentes para o cargo no setor são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo. O código é `JOB_TITLE_HAS_LINKED_USERS`. Fonte: decisões do Tech Lead e do responsável pela Task de 2026-10-31, registradas na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: os convites pendentes também impedirem a retirada; quantidades por cargo e por propriedade; `JOB_TITLE_IN_USE` ou um código próprio na retirada.

Textos propostos em 2026-11-07, na TASK-DOC-066, para validação na TASK-UX-022: os convites pendentes não aparecem como impedimento, e o complemento sobre os convites só aparece quando `details.effects.pendingInvitationsCount` é maior que zero. O valor de `{m}` é esse total, que conta os convites pendentes de todos os cargos retirados no setor, inclusive dos que não têm ocupantes e por isso não aparecem em `details.jobTitles`, por decisão do responsável pela Task de 2026-11-10, na revisão do PR #240. Opção não escolhida: `{m}` somar só os convites dos cargos que bloquearam.

O complemento não diz que quem enviou cada convite será avisado, até o aviso existir (SPEC-028), por decisão da UX/UI de 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q4), como na DEC-031 q4 para a inativação de cargo. O trecho ", e quem enviou cada um será avisado" volta quando o aviso for entregue.

> **PENDENTE:** validar, com UX, os textos propostos acima, na TASK-UX-022.

As ações são **Ver colaboradores**, que abre a lista de usuários filtrada pelo primeiro cargo bloqueado, e **Entendi**, por decisão do Tech Lead de 2026-11-05, na DOC-066 do Suricato (b7 e b8). Opção não escolhida: só **Entendi**. O texto de um cargo é o do VINC 12.2, com "neste setor" e "Nenhuma alteração foi feita." acrescentados conforme o princípio 3; o texto de vários cargos e a lista são propostos. Exemplos de plural e de singular: **Concierge tem 4 ocupantes neste setor.**; **Recepcionista tem 1 ocupante neste setor.** O nome do cargo e as contagens vêm de `details.jobTitles`.

**Outras recusas** (propostas)

| Situação | Texto |
| --- | --- |
| Cargo inexistente ou inativo (HTTP 400) | **Um dos cargos selecionados não existe mais ou foi inativado. Nenhuma alteração foi feita. Atualize a lista e tente de novo.** |
| Setor inativo (`SECTOR_ALREADY_INACTIVE`) | **Este setor está inativo e não recebe cargos. Nenhuma alteração foi feita.** |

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
| Ciclo (`JOB_TITLE_HIERARCHY_CYCLE`) | **Este cargo está abaixo do cargo que você está editando. Escolha um cargo que não esteja abaixo dele.** | proposto, no lugar do VINC 13.1 |
| Cargo inativo (`VALIDATION_ERROR` em `parentJobTitleId`) | **Esse cargo está inativo. Escolha um cargo ativo.** | VINC 13.2 |

O VINC 13.1 traz **Escolha outro cargo. Este já está acima do cargo que você está editando.** O texto descreve o ciclo ao contrário — o cargo recusado está abaixo, e não acima, do cargo editado — e o frame usa o próprio cargo como exemplo. Por isso as duas primeiras linhas são propostas.

A opção do seletor que deixa o cargo no topo da árvore é **Sem cargo superior** (proposto), o mesmo texto que os cartões do VINC 05.1 usam.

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

Têm texto proposto, sem frame: falta de permissão na gravação (3.1), sucesso separado de perfis e de cargo superior (3.2), erros de gravação de cargos do setor, perfis, cargo superior e permissões (3.3), retirada bloqueada de vários cargos e recusas dos cargos do setor (5.1), todas as mensagens de perfis do cargo (6.1), recusa pelo próprio cargo e por ciclo e a opção "Sem cargo superior" (6.2), grupos, alcances e mensagens das permissões do perfil (7.1) e **Limpar seleção**, botão de texto ao lado do contador dos setores do tipo, pela UX/UI em 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q2).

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
