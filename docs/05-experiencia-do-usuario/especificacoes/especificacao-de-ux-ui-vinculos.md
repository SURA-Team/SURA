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

# Especificação de UX/UI — Vínculos

**S.U.R.A. — Estrutura Organizacional e Usuários**

## 1. Objetivo e escopo

Esta especificação define o comportamento, os estados e as validações das telas do menu **Vínculos**, para orientar a [TASK-ORG-018 — Implementar as telas de Vínculos](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md). É o entregável da [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). Os textos das mensagens estão no [Conteúdo e Mensagens — Vínculos](../conteudo-e-mensagens/mensagens-de-vinculos.md), citado abaixo como "Mensagens".

> As telas de Vínculos ficam nesta especificação própria, e não numa seção nova da Especificação de UX/UI — Estrutura Organizacional, por decisão da UX/UI de 2026-10-21, que resolve a pendência da TASK-UX-016.

### Incluído

- entrada do menu Vínculos, escolha do tipo de vínculo e aviso de administrador único;
- lista e seleção de Propriedades, Setores, Cargos e Perfis ([FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md));
- em Cargos, os perfis e o cargo superior, cada um com a própria ação de salvar;
- em Perfis, as permissões agrupadas por módulo e o escopo de cada uma ([FEAT-USER-010 — Vínculo de permissões ao perfil](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md));
- botão "adicionar", estados, bloqueios, conflito de edição e falhas na gravação.

### Fora do escopo

- os cadastros de setor, de cargo e de perfil, abertos pelo botão "adicionar", descritos na [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e na [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md). O cadastro do cargo usa daqui só o aviso de perfis não gravados, cujo texto está na seção 6.3 das Mensagens;
- os perfis de uma pessoa e a transferência de usuário, que pertencem às telas de Usuários;
- regras de negócio, permissões e contratos, que permanecem nas fontes da seção 2;
- propriedades visuais, que permanecem no Figma e no [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## 2. Fontes e situação delas

| Fonte | Status | Uso nesta especificação |
| --- | --- | --- |
| [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e [Fluxo do Usuário — Vínculos](../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md) | aprovado | Comportamento, navegação e exceções |
| [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) | aprovado | Gravação atômica, controle otimista, falta de permissão, perfis do cargo, árvore de cargos e mínimo de dois administradores |
| [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) | vigentes | Operações, filtros e códigos de erro citados na FEAT-ORG-008 |
| [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6 | em revisão, ainda não validado | Permissões de cada tipo de vínculo |
| [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4, e [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), seção 4.5 | aprovado | Padrões comuns e setores do tipo de propriedade, reaproveitados em Vínculos → Propriedades |
| Frames da seção VÍNCULOS do arquivo WIREFRAME (`2392:3135`), da [TASK-UX-015 — Criar as telas de Vínculos em alta fidelidade](../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md) | concluída | Telas, estados e textos |

Os frames foram consultados no Figma em 2026-10-21. Os textos entre aspas foram transcritos dos frames. Os frames de estado de cada lista e de cada seleção seguem o mesmo modelo; foram abertos os de Setores, de Tipos e de Permissões do perfil, e os demais foram conferidos pelo nome.

Em Propriedades, Setores e Cargos, as telas seguem os frames VINC 08.01 a 08.61 da página SPEC 008 — VÍNCULOS, revistos em 2026-12-09 e transcritos em 2026-12-13, que substituem os VINC 03.x a 05.x e 09 a 16 citados abaixo. Os links estão em "Telas e frames do Figma" da [SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md).

## 3. Decisões de experiência

1. **Cada tipo de vínculo tem lista e seleção.** A lista escolhe o item; a seleção mostra o que está vinculado a ele, já marcado, e é onde se edita (FEAT-ORG-008).
2. **Só aparece o que a pessoa pode ver.** O menu, os tipos de vínculo, as ações de salvar e o botão "adicionar" dependem das permissões da seção 4.
3. **Cada gravação envia a seleção completa.** Ou tudo é aplicado, ou nada muda. Em Cargos, os perfis e o cargo superior são duas gravações independentes, cada uma com o próprio "Salvar".
4. **Edição sobre versão desatualizada nunca sobrescreve.** Nos setores do tipo e nos cargos do setor, o HTTP 412 mantém a seleção na tela, avisa e pede recarga (seção 5.4).
5. **Nada técnico aparece.** A tela não mostra códigos de permissão, de perfil, de escopo nem códigos internos de cargo (`RN-ORG-109` e `RN-ORG-110`, em revisão), e nenhuma mensagem de erro repete o que foi digitado.

## 4. Permissões por tipo de vínculo

Conforme a seção 6 da Matriz de permissões (em revisão):

| Tipo | Aparece com | Ações de edição exigem | "Adicionar" exige |
| --- | --- | --- | --- |
| Propriedades | `structures.sectors.read` | Salvar os setores do tipo: `structures.propertyTypes.sectors.update` | "+ Adicionar setor", na seleção: salvar os setores do tipo e `structures.sectors.create` |
| Setores | `structures.sectors.read` | Salvar os cargos do setor: `structures.sectors.jobTitles.update` | Setor, na lista: `structures.sectors.create`; "+ Adicionar cargo", na seleção: salvar os cargos do setor e as permissões do cadastro de cargo (ver abaixo) |
| Cargos | `structures.jobTitles.read` ou `users.roles.read` (ver pendência) | Salvar os perfis: `users.jobTitleRoles.update`; salvar o cargo superior: `structures.jobTitles.update` | Cargo, na lista e no estado "Nenhum cargo disponível": as permissões do cadastro de cargo (ver abaixo); perfil, na seleção: `users.roles.create` |
| Perfis | `users.roles.read` | Salvar as permissões: `users.roles.update` | Perfil: `users.roles.create` |

- O item **Vínculos** do menu só aparece com ao menos uma das permissões de leitura da tabela.
- O cartão do tipo mostra "Pode editar" quando a pessoa tem ao menos uma ação de edição do tipo, e "Só consulta" quando não tem nenhuma (VINC 02). Os cartões Sede e Hotéis mostram "Pode editar" ou "Só ver" (VINC 08.01 e 08.02).
- Sem a permissão de uma ação de edição, a seleção abre só para consulta: as caixas de seleção e os campos ficam desabilitados, e o "Salvar" e o "Cancelar" correspondentes não aparecem; nos setores do tipo e nos cargos do setor, um aviso diz que a pessoa pode ver, mas não editar (VINC 08.12 e 08.33). Em Cargos, quem tem só uma das duas permissões de edição vê só o "Salvar" dela.
- O botão "adicionar" das listas e das seleções não aparece sem a permissão de cadastro correspondente, e o das seleções também não aparece para quem só consulta.
- O botão que abre o cadastro de cargo exige todas as permissões do cadastro de cargo, que grava o cargo e o perfil dele: `structures.jobTitles.create`, `users.roles.read` e `users.jobTitleRoles.update`. Sem uma delas, o botão não aparece ([SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md), D13 do plano).
- Se o servidor recusar com `FORBIDDEN`, nada muda, e a tela mostra a mensagem da seção 3.1 das Mensagens, sem o nome técnico da permissão (ADR-019).

> **PENDENTE:** definir o que Vínculos → Cargos mostra a quem tem só uma das leituras do tipo, `structures.jobTitles.read` ou `users.roles.read`. A decisão é de Produto e deve ser registrada na seção 6 da Matriz de permissões e na FEAT-ORG-008, onde a pendência já está. Sem `structures.jobTitles.read`, a lista de cargos (`listJobTitles`) não carrega; sem `users.roles.read`, os perfis do cargo (`getJobTitleRoles`) não carregam.

> **PENDENTE:** a seleção dos cargos do setor lê o catálogo de cargos (`listJobTitles`, com `structures.jobTitles.read`), e a dos setores do tipo lê os setores ativos (`listSectors`, com `structures.sectors.read`). A Matriz de permissões não diz se quem edita os cargos do setor precisa também ler o catálogo de cargos. Registrar na seção 6 da Matriz. Até lá, sem `structures.jobTitles.read`, a seleção mostra só os cargos vinculados ao setor.

## 5. Padrões comuns

### 5.1 Estados das listas e das seleções

| Estado | Comportamento | Onde se aplica |
| --- | --- | --- |
| Carregando | Cartões em esqueleto e o texto "Carregando <entidade>…"; busca e filtros continuam visíveis | Todas as listas e seleções |
| Vazio | Bloco com título e texto. Nas listas de setores e de cargos, o botão de adicionar fica na barra fixa (VINC 08.25 e 08.46); nas seleções, dentro do bloco, quando a pessoa pode cadastrar (VINC 08.15, 08.36 e 08.57) | Listas de setores, cargos e perfis; setores do tipo sem nenhum setor ativo cadastrado; cargos do setor sem nenhum cargo ativo no catálogo; cargo superior sem outro cargo ativo |
| Nenhum resultado | Bloco com título, texto que repete o termo buscado e "Limpar busca", que limpa a busca e os filtros (VINC 08.26 e 08.47) | Listas de setores, cargos e perfis |
| Erro de carregamento | Bloco "Não foi possível carregar <entidade>" / "Confira sua internet e tente novamente.", com "Tentar novamente" | Todas as listas e seleções |
| Sem permissão | O título e o subtítulo da tela continuam; o conteúdo é trocado por "Você não tem acesso a esta área" / "Peça acesso a um administrador para ver os vínculos.", com "Voltar ao início", sem a barra fixa | Todas as listas e seleções, quando a pessoa chega à tela sem a permissão de leitura, por exemplo por um link |

Nos setores do tipo e nos cargos do setor, a barra fixa de 5.2 aparece também nos estados carregando, vazio e erro, com o salvar desabilitado (VINC 08.14 a 08.16 e 08.35 a 08.37).

O estado "nenhum resultado" não se aplica às telas sem busca: a escolha do tipo de vínculo, a escolha entre Sede e Hotéis, os setores do tipo, os cargos do setor, o cargo superior e as permissões do perfil. Na escolha entre Sede e Hotéis, que sempre tem os dois tipos, também não há estado vazio. Os textos estão na seção 2 das Mensagens.

Regras comuns das listas de setores, cargos e perfis, como nas listas de Estrutura Organizacional:

- os inativos ficam ocultos, a menos que o filtro de situação os peça (`RN-ORG-167` a `RN-ORG-170`, em revisão);
- a contagem "Mostrando X–Y de Z <entidade>" e a paginação aparecem abaixo da lista; em setores e em cargos, "Mostrando X de N <entidade>" e "Mostrar mais 10", que carrega os 10 seguintes (VINC 08.23 e 08.44);
- em setores e em cargos, a lista é um cartão só, com uma linha por registro. A ordem segue a seção 4.4 da [Especificação de UX/UI — Estrutura Organizacional](especificacao-de-ux-ui-estrutura-organizacional.md): "Ordenar: Nome" ou "Ordenar: Data", com a seta para cima na ordem crescente e para baixo na decrescente;
- tocar no cartão abre a seleção.

> **PENDENTE:** definir os filtros das listas de setores, de cargos e de perfis. Os frames VINC 04.1, 05.1 e 06.1 mostram a busca e o botão "Filtros", sem desenhar o painel. O contrato filtra setores por `presence`, `type`, `status` e `search` (`listSectors`) e cargos por `sectorType`, `status` e `search` (`listJobTitles`); `listRoles` não tem busca nem filtro. A decisão é de Produto e deve ser registrada na FEAT-ORG-008, onde a pendência já está; a busca de perfis depende também de alteração no contrato de Usuários.

### 5.2 Seleção, salvar e descartar

1. A seleção abre com os itens vinculados já marcados e o contador "<n> de <total> selecionados". Nos setores do tipo e nos cargos do setor, a seleção mostra todos os itens ativos, e não só os vinculados, pela UX/UI (Bee) em 2026-12-09, na [DEC-045](https://suricatotask.lovable.app/decisoes) (q1). Cada item mudado mostra o selo "Adicionado" ou "Retirado", e o recém-cadastrado, também o selo "Novo"; desfazer a mudança ou salvar tira o selo (VINC 08.07, 08.11, 08.13, 08.30 e 08.34; [DEC-064](https://suricatotask.lovable.app/decisoes) q1).
2. Só itens ativos são oferecidos: setores, cargos e cargos superiores inativos não aparecem (FEAT-ORG-008). O item inativo que já está vinculado continua na lista, marcado, para não ser retirado sem que a pessoa veja.
3. "Cancelar" e "Salvar alterações (<n>)" ficam numa barra fixa no rodapé, fora da rolagem, com <n> igual à quantidade de mudanças em relação à lista carregada; sem mudanças, o rótulo é "Salvar alterações" e o botão fica desabilitado. Salvar envia a lista completa. Enquanto a gravação está em andamento, o botão mostra "Salvando…" e fica bloqueado (VINC 08.09).
4. Com sucesso, os setores do tipo, os cargos do setor e o cargo superior mostram "Alterações salvas." num aviso acima da barra fixa, que some sozinho (VINC 08.10, 08.32 e 08.54). Os perfis do cargo e as permissões do perfil mostram o pop-up "Alterações salvas" / "As alterações foram salvas e registradas.", com "Fechar" (VINC 09.3 e 09.4).
5. "Cancelar", "Voltar" ou a saída da tela com alterações não salvas pedem confirmação: "Descartar alterações?" / "Você tem alterações não salvas. Se sair agora, elas serão perdidas.", com "Sim, descartar" e "Continuar editando" (VINC 08.18, 08.39 e 10.4). Sem alterações, a tela fecha sem perguntar.
6. Falha do serviço na gravação: nada é dado como salvo, a seleção continua na tela, e o aviso de erro de gravação do tipo aparece acima dela, com nova tentativa pelo mesmo "Salvar" (seção 3.3 das Mensagens). Nos setores do tipo, nos cargos do setor e no cargo superior, o serviço indisponível e a falta de internet têm aviso próprio, com "Tentar novamente", que repete a gravação (VINC 08.21, 08.22, 08.43 e 08.61).

> **Decisão:** pela UX/UI em 2026-12-04, na decisão [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1), valem a barra fixa com "Salvar alterações (<n>)" e o "Sim, descartar" do descarte. O "Recarregar e revisar" da mesma decisão deu lugar ao "Atualizar e revisar" (5.4), na revisão dos frames de 2026-12-09.

### 5.3 Botão "adicionar"

| Tela | Botão | Frame |
| --- | --- | --- |
| Propriedades → setores do tipo | "+ Adicionar setor" | VINC 08.06 |
| Setores → lista | "Adicionar setor" | VINC 08.23 |
| Setores → cargos do setor | "+ Adicionar cargo" | VINC 08.29 |
| Cargos → lista | "Adicionar cargo" | VINC 08.44 |
| Cargos → perfis do cargo | "+ Adicionar perfil" | VINC 17 |
| Perfis → lista | "+ Adicionar perfil" | VINC 06.1 |

Nas listas, o botão abre o cadastro de setor, de cargo ou de perfil, como define a FEAT-ORG-008. Nas listas de setores e de cargos, o botão fica numa barra fixa no rodapé, com o texto do frame, também nos estados carregando, vazio, nenhum resultado e erro, e não aparece no sem permissão (VINC 08.23 a 08.28 e 08.44 a 08.49), pela UX/UI (Bee) em 2026-12-09, na [DEC-064](https://suricatotask.lovable.app/decisoes) (q3).

Nas seleções dos setores do tipo e dos cargos do setor, "+ Adicionar setor" e "+ Adicionar cargo" ficam no fim da lista, como botão de texto, para quem pode editar a seleção e cadastrar o item (seção 4), e abrem direto o cadastro:

- ao concluir, a pessoa volta à seleção com o item recém-cadastrado marcado, com os selos "Adicionado" e "Novo", as marcas anteriores mantidas e o aviso "Setor cadastrado e marcado. Salve para aplicar." (VINC 08.13) ou "Cargo cadastrado e marcado. Salve para aplicar." (VINC 08.34). Nada é gravado até "Salvar alterações (<n>)" (5.2);
- ao cancelar o cadastro, volta à seleção sem nada novo marcado;
- no cadastro de cargo em que os perfis não são gravados, o aviso da seção 6.3 das Mensagens continua, e fechá-lo volta à seleção com o cargo marcado.

> **Decisão:** pela UX/UI (Bee) em 2026-12-09, na [DEC-045](https://suricatotask.lovable.app/decisoes) do Suricato (q1), as seleções mostram todos os itens ativos, e o "+ Adicionar" abre direto o cadastro ([SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md), FR-002 e FR-018). A resposta substitui a de 2026-12-07, na mesma decisão, em que a seleção mostrava só os vinculados e o botão abria a lista completa dos frames VINC 15, 16 e 16.1, que saem. A [DEC-046](https://suricatotask.lovable.app/decisoes), que detalhava a lista completa, não se aplica mais. O VINC 17 continua fora, pela DOC-071 q4.

### 5.4 Conflito de edição

Aplica-se aos setores do tipo e aos cargos do setor, que exigem `If-Match` (ADR-017). Não se aplica aos perfis do cargo, ao cargo superior nem às permissões do perfil, que não têm controle otimista no contrato.

1. O aplicativo guarda o `ETag` da leitura e o envia em `If-Match` ao salvar.
2. Com HTTP 412 (`PRECONDITION_FAILED`), nada é salvo.
3. A tela mantém a seleção da pessoa e mostra, acima da lista, o aviso "Esta lista foi alterada" / "Outra pessoa mudou <os setores ou os cargos do setor> enquanto você editava. Atualize a tela para ver como está agora." O "Salvar alterações" vira "Atualizar e revisar" (VINC 08.19 e 08.40).
4. "Atualizar e revisar" busca a lista atual e o novo `ETag`, e a pessoa refaz a seleção sobre ela. O aplicativo não repete o envio nem sobrescreve a alteração da outra pessoa.

## 6. Telas

### 6.1 Entrada e tipos de vínculo

**Frames:** VINC 01, VINC 02, VINC 02.1, VINC 02.2 a 02.4 e VINC 08.

1. O item "Vínculos" fica no menu do aplicativo, abaixo de "Estruturas" (VINC 01), e só aparece com ao menos uma permissão de leitura da seção 4.
2. A tela "Vínculos" ("Escolha o que você quer organizar.") mostra um cartão por tipo permitido, com nome, descrição, "Pode editar" ou "Só consulta" e a quantidade de itens: "<n> tipos", "<n> setores", "<n> cargos" ou "<n> perfis". O rodapé diz "Você vê só os tipos que pode consultar ou editar."
3. As descrições dos cartões são "Setores de cada tipo de propriedade", "Cargos de cada setor", "Perfis e cargo superior de cada cargo" e "Permissões de cada perfil", como no VINC 08, que tem os quatro tipos.
4. O VINC 02.1 mostra a mesma tela para quem vê só dois tipos.

**Aviso de administrador único** (VINC 08 e ADR-030):

- aparece no topo da tela Vínculos, acima do título, só para quem tem o perfil `admin`, enquanto houver um único administrador ativo;
- o aplicativo sabe disso por `listUsers` com `role=admin` e `status=active`: o aviso aparece quando `pagination.totalItems` é 1;
- o aviso é fixo: não tem ação de fechar e volta a cada acesso enquanto a situação durar. O uso da tela continua normalmente;
- texto: "Só existe um administrador" / "O SURA precisa de ao menos dois. Dê o perfil de administrador a mais uma pessoa.", com o link "Ver perfis".

> **PENDENTE:** definir o destino de "Ver perfis". Pelo ADR-030 e pela FEAT-USER-011, o `admin` é atribuído na tela do usuário, e não em Vínculos → Perfis.

> **PENDENTE:** o ADR-030 pede que todo administrador veja o aviso "a cada acesso". A indicação da UX/UI de 2026-10-21, no docs-sura#92, põe o aviso no topo da tela de Vínculos. Confirmar com o Tech Lead se o aviso fica só nessa tela ou também na tela inicial.

**Estados:** carregando (VINC 02.2), erro de carregamento (VINC 02.3, "Não foi possível carregar os tipos de vínculo") e sem permissão (VINC 02.4, "…liberar o acesso aos tipos de vínculo."). Sem nenhuma permissão de vínculo, o item do menu não aparece, e a tela só mostra o estado sem permissão a quem chega a ela por um link.

### 6.2 Propriedades

**Frames:** VINC 08.01 a 08.22.

**Lista:** "Propriedades" ("Escolha o tipo para ver os setores vinculados."), com os cartões "Sede" e "Hotéis", cada um com "<n> setores" e "Pode editar" ou "Só ver".

**Seleção:** "Setores — <tipo>" ("Marque os setores usados nas propriedades deste tipo."), com o bloco "Setores do tipo" ("Os setores marcados ficam disponíveis nas propriedades do tipo <tipo>."), o contador com "Limpar seleção", as caixas de seleção de todos os setores ativos, cada um com os tipos de propriedade em que está ("Hotéis", "Sede" ou "Hotéis e Sede"), "+ Adicionar setor" no fim da lista, que abre o cadastro (5.3), e a barra fixa de 5.2. Sem nenhum setor ativo cadastrado, o estado vazio (VINC 08.15) traz o "Adicionar setor" para quem pode cadastrar.

Esta é a fonte única da edição dos setores do tipo: a tela de propriedade não edita setores, e os frames PROP 06.x não valem. Pela UX/UI em 2026-11-10, na decisão DOC-071 do Suricato (q5), e pela [SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md) (FR-019).

"Limpar seleção" é um botão de texto ao lado do contador "<n> de <total> selecionados". Desmarca todos os setores, e as desmarcações entram na contagem do "Salvar alterações (<n>)". Fica desabilitado com nenhum setor marcado e não aparece para quem só consulta, pela UX/UI em 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q2).

O comportamento fica nesta seção, e não mais na seção 5.6 da Especificação de UX/UI — Estrutura Organizacional, que passou a apontar para cá (FEAT-ORG-002, ADR-017 e DOC-071 q5). Salvar exige `structures.propertyTypeSectors.update`:

- a lista enviada é sempre a completa (`replacePropertyTypeSectors`, com `If-Match`), e todas as propriedades do tipo passam a ter exatamente os setores marcados; setor repetido é considerado uma vez, sem erro;
- ao menos um setor marcado: com nenhum, a gravação não é enviada, o contador mostra "0 de <total> selecionados" e aparece a mensagem "Marque pelo menos um setor para salvar." (VINC 08.11);
- antes de gravar, o aviso de alcance (VINC 08.08, com as linhas do setor que sai e dos convites a cancelar nos VINC 10.01 e VINC 10.02) pede confirmação, porque a lista vale para todas as propriedades do tipo: "A mudança vale para todas as propriedades deste tipo" / "Os setores marcados passam a valer em todas as propriedades do tipo <tipo>.", com "Salvar alterações" e "Voltar". "Voltar" fecha o aviso sem gravar e mantém a seleção;
- retirada bloqueada (`SECTOR_HAS_LINKED_USERS`, VINC 10.03, no lugar do VINC 08.20): nada é alterado, e o pop-up lista as propriedades que impediram a retirada, com a quantidade de pessoas ativas de `details`, e tem só "Entendi", pela UX/UI (Bee) em 2026-12-09, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q5), que substitui o "Ver colaboradores" da DOC-066 (b6 e b8). Os convites pendentes não impedem a retirada nem são citados no bloqueio: são cancelados, por decisão do Tech Lead de 2026-10-31, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). O aviso de alcance com e sem convites, o bloqueio, o salvo com convites cancelados e o serviço indisponível estão nos frames VINC 10.01 a VINC 10.03, VINC 10.07 e VINC 10.08 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md);
- setor inexistente (HTTP 400), setor não permitido (HTTP 403) e erro ao salvar: nada é alterado, com as mensagens da seção 4 das Mensagens;
- conflito de edição: seção 5.4.

A lista das propriedades que impediram a retirada, exigida pela FEAT-ORG-008, é decisão da UX/UI de 2026-10-30, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), e está no VINC 08.20.

> **Decisão:** o aviso de alcance não mostra a quantidade de propriedades, pela UX/UI em 2026-12-04, na decisão [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q1). O texto é o do VINC 08.08, da revisão dos frames de 2026-12-09, no lugar do VINC 14, que a mesma decisão tinha adotado, e vale também na seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional.

> **PENDENTE:** definir de onde vem a quantidade de propriedades do tipo ("8 propriedades", no VINC 03.1), ainda sem fonte (SPEC-011). Até lá, nem o cartão nem o aviso mostram a quantidade (FR-017 da SPEC-008). O contrato não a devolve em `getPropertyTypeSectors`, e `listProperties` exige `structures.properties.read`, que não está entre as permissões do tipo Propriedades.

### 6.3 Setores

**Frames:** VINC 08.23 a 08.43.

**Lista:** "Setores" ("Escolha um setor para ver e editar os cargos."), com "Buscar setor", "Filtros", "Setores cadastrados" e cartões com nome, "Setor do tipo <Hotéis, Sede ou Hotéis e Sede>", situação e "<n> cargos" (`listSectors`).

**Seleção:** "Cargos — <setor>" ("Marque os cargos que existem neste setor."), com o bloco "Cargos do setor" ("Os cargos marcados ficam disponíveis para as pessoas deste setor."), o contador, sem "Limpar seleção", todos os cargos ativos do catálogo, com os do setor marcados, "+ Adicionar cargo" no fim da lista, que abre o cadastro (5.3; permissões na seção 4), e a barra fixa de 5.2 (`getSectorJobTitles` e `replaceSectorJobTitles`, com `If-Match`). Um mesmo cargo pode constar de vários setores (`RN-ORG-201`, em revisão).

| Resultado | Comportamento |
| --- | --- |
| Sucesso | O setor passa a ter exatamente os cargos marcados; aviso de 5.2 |
| Nenhum cargo marcado | Permitido: o contrato aceita a lista vazia. Antes de gravar, a confirmação "O setor vai ficar sem cargos" / "Tudo bem, isso é permitido.", com "Salvar mesmo assim" e "Voltar", que fecha sem gravar (VINC 08.31; pela UX/UI (Bee) em 2026-12-09, na [DEC-064](https://suricatotask.lovable.app/decisoes) q2) |
| Retirada bloqueada (`JOB_TITLE_HAS_LINKED_USERS`) | Nada é alterado. O pop-up "Não é possível retirar o cargo" lista os cargos que impediram a retirada, com a quantidade de pessoas ativas de `details.jobTitles`, e tem só "Entendi" (VINC 10.06, no lugar do VINC 08.41), pela UX/UI (Bee) em 2026-12-09, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q5), que substitui o "Ver colaboradores" da DOC-066 (b7 e b8). Com vários cargos, o título é "Não é possível retirar os cargos". Os convites pendentes não impedem a retirada nem são citados no bloqueio: são cancelados (`RN-ORG-203`, decisão do Tech Lead de 2026-10-31). Texto em 5.1 das Mensagens; confirmação, salvo com convites cancelados e serviço indisponível nos frames VINC 10.04, VINC 10.05, VINC 10.07 e VINC 10.08 da [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md) |
| Cargo inexistente ou inativo (HTTP 400) | Nada é alterado; texto em 5.1 das Mensagens |
| Setor inativo (`SECTOR_ALREADY_INACTIVE`) | Nada é alterado; o setor inativo não recebe cargos; pop-up "Este setor está inativo", com "Entendi" (VINC 08.42); texto em 5.1 das Mensagens |
| Versão desatualizada | Seção 5.4 |
| Falha do serviço | Seção 5.2; texto em 3.3 das Mensagens |

> O código `JOB_TITLE_HAS_LINKED_USERS` foi decidido pelo Tech Lead em 2026-10-31, registrado na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md); o uso de `SECTOR_ALREADY_INACTIVE` continua desenho provisório no contrato. As mensagens seguem esses códigos.

As telas informam o cancelamento dos convites na confirmação, pela quantidade a cancelar, e no aviso de salvo, pela quantidade cancelada, conforme a [SPEC-010 — Bloqueios de inativação e cancelamento de convites](../../../specs/010-bloqueios-de-inativacao/spec.md) (DEC-048 q2 e DEC-061 q2, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). Nenhuma tela promete aviso a quem enviou o convite: esse aviso é da SPEC-040 — Notificações do SURA (DEC-060).

### 6.4 Cargos

**Frames:** VINC 08.44 a 08.61; para os perfis do cargo, VINC 09.3 e 17.

**Lista:** "Cargos" ("Escolha um cargo para definir o cargo superior."), com "Buscar cargo", "Filtros", "Cargos cadastrados" e cartões com nome, "Cargo superior: <cargo>" ou "Sem cargo superior", situação e a quantidade de perfis ("1 perfil", "<n> perfis") (`listJobTitles`). Um cargo sem perfil, por falha na segunda etapa do cadastro, mostra o selo "Sem perfil", pela UX/UI (Bee) em 2026-12-07, na [DEC-047](https://suricatotask.lovable.app/decisoes) do Suricato (q4).

> **Decisão:** pela UX/UI (Bee) em 2026-11-15, na decisão DOC-071 do Suricato (q3), o cartão do cargo mostra o cargo superior, ou "Sem cargo superior", e o perfil atribuído, como nesta seção; o VINC 08.44 já traz os dois.

**Seleção:** "Cargo superior — <cargo>" ("Defina quem fica acima deste cargo."), com dois blocos independentes, nesta ordem:

| Bloco | Conteúdo | Gravação |
| --- | --- | --- |
| Árvore de cargos | A árvore com os cargos acima, o próprio cargo, com "Este cargo", e os cargos abaixo dele (VINC 08.50). Abaixo dela, o campo "Cargo superior" ("Quem fica acima deste cargo na árvore de cargos.") e a nota "Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais." O campo abre a folha "Escolha quem fica acima", com os cargos ativos, sem o próprio cargo e os cargos abaixo dele (`listJobTitles` com `descendantOf`), e a opção "Sem cargo superior", que deixa o cargo no topo; "Confirmar" muda só a escolha na tela (VINC 08.51) | A barra fixa de 5.2, com "Cancelar" e "Salvar alterações (1)": `updateJobTitleParent`, em Estrutura Organizacional, com `parentJobTitleId` igual ao cargo escolhido ou `null` |
| Perfis do cargo | Os perfis cadastrados, com os do cargo marcados, o contador e "+ Adicionar perfil". O `admin` não é oferecido. A nota "Os perfis valem para os próximos convites e transferências. Quem já ocupa o cargo mantém os perfis que tem." fica no bloco | "Cancelar" e "Salvar perfil" dentro do bloco: `replaceJobTitleRoles`, no Serviço de Usuários. Exige ao menos um perfil |

- A barra fixa é só do cargo superior; o bloco de perfis fica abaixo da "Árvore de cargos", com os próprios "Cancelar" e "Salvar perfil". Salvar os perfis não envia o cargo superior, e salvar o cargo superior não envia os perfis nem o nome do cargo (FEAT-ORG-008 e TASK-ORG-018).
- A falha de uma gravação não desfaz a outra. O sucesso e o aviso de erro de cada bloco dizem só o que aquele bloco gravou.
- A confirmação de descartar considera os dois blocos: ela aparece ao sair da tela com alteração não salva em qualquer um deles.

> **Decisão:** pela UX/UI em 2026-11-10, na decisão DOC-071 do Suricato (q1), os perfis continuam em Vínculos, e o VINC 05.2 ganha o bloco de perfis. Pela UX/UI em 2026-12-04, na [DEC-033](https://suricatotask.lovable.app/decisoes) (q3), o bloco de perfis fica abaixo da "Árvore de cargos", com "Cancelar" e "Salvar perfil" dentro dele, e a barra fixa fica só para o cargo superior. A decisão substitui a proposta anterior de "Salvar perfis" e "Salvar cargo superior", um por bloco.

**Perfis do cargo:**

| Situação | Comportamento |
| --- | --- |
| Nenhum perfil marcado | "Salvar perfil" não envia a gravação, e a tela mostra a mensagem de cargo sem perfil, em 6.1 das Mensagens |
| Cargo que ainda não tem perfil | O bloco abre com o aviso de 6.1 das Mensagens, que explica que o cargo não recebe convites enquanto não tiver perfil (`JOB_TITLE_WITHOUT_ROLES`, ADR-030) |
| `admin` recusado (`ROLE_IS_PROTECTED`) | Não ocorre pela tela, que não oferece o `admin`. Se o servidor recusar, vale a falha genérica de gravação |
| Cargo inexistente ou inativo (`VALIDATION_ERROR` em `jobTitleId`) | Nada muda; texto em 6.1 das Mensagens |
| Serviço indisponível (HTTP 503) | Nada muda; texto em 3.3 das Mensagens |

**Cargo superior:**

| Situação | Comportamento | Frame |
| --- | --- | --- |
| O próprio cargo (`VALIDATION_ERROR` em `parentJobTitleId`) | Nada muda; a escolha fica no campo, com a mensagem, e o salvar fica desabilitado até outra escolha | — |
| Cargo que está abaixo deste na árvore (`JOB_TITLE_HIERARCHY_CYCLE`) | Nada muda; a escolha fica no campo, com a mensagem, e o salvar fica desabilitado até outra escolha | VINC 08.55 |
| Cargo inativo (`VALIDATION_ERROR` em `parentJobTitleId`) | Nada muda; a escolha fica no campo, com a mensagem, e o salvar fica desabilitado até outra escolha. Como o seletor só oferece cargos ativos, ocorre quando o cargo foi inativado depois que a tela abriu | VINC 08.56 |
| Nenhum outro cargo ativo para ficar acima | Bloco "Nenhum cargo disponível" / "Não há outro cargo ativo para ficar acima deste. Cadastre um cargo ou deixe este no topo.", com "Adicionar cargo" (com as permissões do cadastro de cargo, seção 4), sem a barra fixa | VINC 08.57 |
| Serviço indisponível ou sem internet | Nada muda; aviso com "Tentar novamente"; texto em 3.3 das Mensagens | VINC 08.61 |

> O VINC 08.55 corrige o texto do VINC 13.1, que descrevia a recusa por ciclo ao contrário. O texto da recusa pelo próprio cargo, que nenhum frame desenha, está na seção 6.2 das Mensagens.

> **Decisão:** pela UX/UI em 2026-11-16, na decisão [DEC-014](https://suricatotask.lovable.app/decisoes) do Suricato, o seletor de cargo superior oculta o próprio cargo e os cargos abaixo dele na árvore (`listJobTitles` com `descendantOf`), como pede a [TASK-ORG-067](../../09-tasks/frontend/task-org-067-excluir-descendentes-do-seletor-de-cargo-superior.md). A opção "Sem cargo superior" continua, pela UX/UI (Bee) em 2026-11-10, na DOC-071 (q2). As duas primeiras recusas da tabela acima só ocorrem se a árvore mudar depois de a tela carregar, e a mensagem continua no campo.

### 6.5 Perfis

**Frames:** VINC 06.1 e estados 06.1.1 a 06.1.5; VINC 06.2 e estados 06.2.1, 06.2.2, 06.2.4 e 06.2.5; VINC 09.4 e 10.4.

**Lista:** "Perfis" ("Escolha um perfil para ver e editar as permissões."), com "Buscar perfil", "Filtros", "Perfis cadastrados" e cartões com nome, descrição, situação e "<n> permissões" (`listRoles`), e "+ Adicionar perfil". O `admin` aparece na lista.

**Seleção:** "Permissões — <perfil>" ("Marque o que este perfil pode fazer."), com as permissões do catálogo (`listPermissions`) agrupadas pelo módulo que as declarou e as do perfil marcadas (`getRole`):

- cada grupo tem o nome do módulo: "Autenticação e acessos", "Estrutura organizacional", "Usuários" e "Arquivos", conforme o prefixo do serviço;
- cada permissão aparece pela descrição do catálogo (`description`), nunca pelo código;
- ao marcar uma permissão, aparece o seletor "Alcance", com "Sem restrição" e os escopos que a permissão aceita (`allowedScopes`). Uma permissão sem escopos aceitos não mostra o seletor e é sempre sem restrição. Os rótulos dos escopos estão em 7.1 das Mensagens;
- "Salvar" envia a lista completa (`replaceRolePermissions`). As novas permissões valem na requisição seguinte dos usuários do perfil (FEAT-USER-010).

**Perfil `admin`:** o perfil vem com `protected: true` e sem permissões listadas. A seleção mostra o aviso de 7.1 das Mensagens no lugar das caixas de seleção, sem "Salvar" nem "Cancelar" (ADR-030).

| Situação | Comportamento |
| --- | --- |
| Catálogo sem permissões registradas | Bloco "Nenhuma permissão disponível" / "Este perfil ainda não tem permissões para marcar." (VINC 06.2.2) |
| Permissão ou escopo recusado (`VALIDATION_ERROR`) | Nada muda; texto em 7.1 das Mensagens, sem o código recusado |
| `admin` (`ROLE_IS_PROTECTED`) | Não ocorre pela tela; se ocorrer, recarrega o perfil e mostra o aviso do `admin` |
| Auth API indisponível (HTTP 503) | Nada muda; texto em 3.3 das Mensagens |

> **PENDENTE:** o VINC 06.2 não desenha o seletor de alcance, e nenhum frame desenha o `admin` sem edição. O texto do VINC 06.2.2 diz que "este perfil" não tem permissões, mas o estado é o do catálogo vazio. Ajustes de frame da UX/UI.

## 7. Frames

Em Propriedades, Setores e Cargos valem os frames VINC 08.01 a 08.61, da página SPEC 008 — VÍNCULOS do arquivo WIREFRAME, com os links em "Telas e frames do Figma" da [SPEC-008 — Vínculos](../../../specs/008-vinculos/spec.md). Os VINC 03.x a 05.x, 09.1 a 09.2, 10.1 a 10.3 e 11 a 16 da tabela abaixo ficam como registro do desenho anterior. O VINC 08 (`2398:3474`), do aviso de administrador único, não faz parte dessa série e continua valendo.

Os da tabela estão na seção VÍNCULOS (`2392:3135`), página Mobile.

| Tela | Frames |
| --- | --- |
| Menu e tipos | [VINC 01 · Menu — Vínculos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2392-3137), [VINC 02 · Vínculos — Tipos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2392-3233), [VINC 02.1 · Tipos — Acesso parcial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2392-3652), [VINC 02.2 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4374), [VINC 02.3 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4449), [VINC 02.4 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4507), [VINC 08 · Aviso — Administrador único](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2398-3474) |
| Propriedades — lista | [VINC 03.1 · Tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2392-4005), [03.1.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4551), [03.1.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4639), [03.1.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4710) |
| Propriedades — setores do tipo | [VINC 03.2 · Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2393-3132), [03.2.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4767), [03.2.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4855), [03.2.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4921), [03.2.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4992), [VINC 14 · Aviso de alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5970), [VINC 15 · Adicionar setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2406-8639) |
| Setores — lista | [VINC 04.1 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2393-3548), [04.1.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3510), [04.1.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3585), [04.1.3 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3638), [04.1.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3696), [04.1.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3754) |
| Setores — cargos do setor | [VINC 04.2 · Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2393-4054), [04.2.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5049), [04.2.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5137), [04.2.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5203), [04.2.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5274), [VINC 16 · Adicionar cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2406-8745), [VINC 16.1 · Adicionar cargo — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2406-8947) |
| Cargos — lista | [VINC 05.1 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2395-3261), [05.1.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3798), [05.1.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3873), [05.1.3 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3926), [05.1.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-3984), [05.1.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4042) |
| Cargos — seleção | [VINC 05.2 · Cargo superior](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2395-3757), [05.2.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5331), [05.2.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5419), [05.2.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5485), [05.2.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5556), [VINC 13.1 · Forma ciclo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2400-4610), [VINC 13.2 · Cargo inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2400-4705), [VINC 17 · Adicionar perfil](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2406-8849) |
| Perfis — lista | [VINC 06.1 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2395-4119), [06.1.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4086), [06.1.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4161), [06.1.3 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4214), [06.1.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4272), [06.1.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-4330) |
| Perfis — permissões | [VINC 06.2 · Permissões do perfil](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2395-4577), [06.2.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5613), [06.2.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5701), [06.2.4 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5767), [06.2.5 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2399-5838) |
| Alterações salvas | [VINC 09.1 · Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5824), [09.2 · Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5835), [09.3 · Perfis do cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5846), [09.4 · Permissões do perfil](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5857) |
| Descartar alterações | [VINC 10.1 · Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5868), [10.2 · Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5885), [10.3 · Perfis do cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5902), [10.4 · Permissões do perfil](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5919) |
| Conflito e bloqueios | [VINC 11.1 · Conflito — Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2400-4458), [11.2 · Conflito — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2400-4534), [VINC 12.1 · Retirada bloqueada — Setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5936), [12.2 · Retirada bloqueada — Cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5953) |
| Cadastro de cargo | [VINC 07.5 · Perfis não gravados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2403-5807) |

Os frames VINC 07.1 a 07.4, dos cadastros de setor e de cargo, pertencem à Especificação de UX/UI — Estrutura Organizacional.

### 7.1 Ajustes de frame encontrados

Além dos ajustes já registrados na TASK-UX-016 (VINC 02, 02.1, 05.2, 07.3 e 07.4), a consulta de 2026-10-21 encontrou:

| Frame | Ajuste |
| --- | --- |
| VINC 05.1 | O subtítulo cita só o cargo superior; os cartões de "Coordenador Comercial" e "Gerente Financeiro" mostram "Sem cargo superior" e "Com cargo superior" ao mesmo tempo, no lugar da quantidade de perfis |
| VINC 05.2 | Faltam o bloco de perfis do cargo, a opção "Sem cargo superior" e um "Salvar" por bloco |
| VINC 06.2 e 06.2.2 | Falta o seletor de alcance; falta o estado do `admin` sem edição; o texto do 06.2.2 fala do perfil, e não do catálogo |
| VINC 12.1 | Deve passar a usar o texto da seção 4.5 das Mensagens de Estrutura Organizacional e listar as propriedades que impediram a retirada, por decisão da UX/UI de 2026-10-30 (6.2) |
| VINC 14 | Texto diferente do frame PROP 06.1. Resolvido: vale o texto do VINC 14, sem a quantidade de propriedades ([DEC-033](https://suricatotask.lovable.app/decisoes) q1; 6.2) |
| VINC 12.2 | Mostra um só cargo; falta a variação com vários cargos |
| VINC 13.1 | O texto descreve o ciclo ao contrário e mistura o próprio cargo com o ciclo (6.4) |
| VINC 17 | Oferece "Administrador" ao cargo, contra o ADR-030 |
| Sem frame | Erro de gravação de cada seleção, "Enviando…", cargo sem perfil, cargo superior "Sem cargo superior" escolhido, setor inativo e os erros 400 dos cargos do setor |

> **PENDENTE:** fazer os ajustes acima, como complemento da TASK-UX-015, pela UX/UI.

> **Decisão:** a [DEC-033](https://suricatotask.lovable.app/decisoes) do Suricato (q5), da UX/UI, pediu em 2026-12-04 o ajuste dos VINC 12.1, 12.2, 07.3, 13.1 e 05.2. Na atualização de 2026-12-09, os pop-ups de retirada bloqueada têm só "Entendi". Os frames VINC 08.20, 08.41 e 08.55 já trazem os ajustes dos bloqueios e do texto do ciclo, e o VINC 08.06, o "Limpar seleção" (6.2). O bloco de perfis do cargo (6.4) continua sem frame na série VINC 08.xx.

## 8. Acessibilidade e responsividade

- "Pode editar", "Só consulta" e a situação dos itens têm texto, e não dependem só de cor.
- Cada caixa de seleção tem como rótulo o nome do item; o contador "<n> de <total> selecionados" é anunciado quando muda.
- O aviso de administrador único, o aviso de conflito e os avisos de erro de gravação são anunciados a tecnologias assistivas quando aparecem.
- As mensagens dos campos de cargo superior ficam associadas ao campo.
- Pop-ups recebem o foco ao abrir e o devolvem à ação de origem ao fechar.
- Os frames são mobile; o layout é responsivo, como nas telas de Estrutura Organizacional.

## 9. Componentes do Design System

A correspondência é feita pelo papel do elemento, como na seção 10 da Especificação de UX/UI — Estrutura Organizacional:

| Elemento | Componente do Design System |
| --- | --- |
| Cartões dos tipos, das listas e dos blocos de seleção | `Card (Vertical)` e `Card (Horizontal - Small)` |
| "Pode editar", "Só consulta", situação e contagens | `Badge & Chip` |
| Busca | `Input` |
| Seletor de cargo superior e de alcance | `Dropdown` |
| Botões "Salvar", "Cancelar", "Atualizar e revisar", "+ Adicionar" | `Button` |
| Pop-ups de sucesso, descarte e bloqueio | `Pop-Up` |
| Aviso de administrador único e aviso de conflito | `Alert` |
| Paginação | `Pagination` / `Pagination (Item)` |
| Carregando | `Loader` ou cartões em esqueleto, como nos frames |

> **PENDENTE:** confirmar no Figma quais elementos dos frames de Vínculos são instâncias do Design System e qual componente representa a caixa de seleção, que não consta da tabela da Especificação de UX/UI — Estrutura Organizacional.

## 10. Critérios de validação

- [ ] O item Vínculos não aparece sem nenhuma permissão de leitura da seção 4, e a tela mostra só os tipos permitidos, com "Pode editar" ou "Só consulta".
- [ ] Sem a permissão de edição, a seleção abre sem caixas habilitadas e sem "Salvar".
- [ ] O botão "adicionar" não aparece sem a permissão de cadastro correspondente.
- [ ] O aviso de administrador único aparece no topo de Vínculos só para quem tem o `admin`, enquanto houver um único administrador ativo, e não pode ser fechado.
- [ ] Cada lista e seleção apresenta os estados carregando, vazio, nenhum resultado, erro e sem permissão que se aplicam a ela, conforme 5.1.
- [ ] Em Propriedades, a gravação só ocorre depois do aviso de alcance, e com nenhum setor marcado não é enviada.
- [ ] Em Setores, salvar sem nenhum cargo marcado pede confirmação, e nada é gravado antes dela.
- [ ] Nos setores do tipo e nos cargos do setor, cada item mudado mostra o selo "Adicionado" ou "Retirado", e o recém-cadastrado, também o "Novo".
- [ ] Uma retirada bloqueada de setor ou de cargo não altera a lista e mostra as propriedades ou os cargos que a impediram.
- [ ] Um HTTP 412 nos setores do tipo ou nos cargos do setor mantém a seleção, mostra o aviso "Esta lista foi alterada" e troca "Salvar alterações" por "Atualizar e revisar".
- [ ] Em Cargos, "Salvar perfil" com nenhum perfil não é enviado, e o `admin` não é oferecido.
- [ ] Em Cargos, cada recusa do cargo superior — o próprio cargo, ciclo e cargo inativo — mostra a própria mensagem no campo, e nada muda.
- [ ] Em Cargos, salvar os perfis não envia o cargo superior, e salvar o cargo superior não envia os perfis nem o nome.
- [ ] Em Perfis, cada permissão aparece pela descrição, só oferece os escopos que aceita, e o `admin` aparece sem edição.
- [ ] Nenhuma tela mostra código de permissão, de perfil, de escopo ou código interno de cargo.

## 11. Referências

- [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md), origem desta especificação;
- [TASK-ORG-018 — Implementar as telas de Vínculos](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md), desbloqueada por esta especificação;
- [Conteúdo e Mensagens — Vínculos](../conteudo-e-mensagens/mensagens-de-vinculos.md), textos das mensagens;
- [FEAT-ORG-002 — Vínculo de setores à propriedade](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) e [FEAT-USER-011 — Vínculo de perfil ao usuário](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md);
- [Wireframe — seção VÍNCULOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2392-3135).
