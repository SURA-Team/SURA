---
tipo: ux
status: aprovado
modulo:
  - usuarios
  - autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-12-17
tags:
  - tipo/ux
  - status/aprovado
  - area/ux-ui
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
---

# Especificação de UX/UI — Usuários

**S.U.R.A. — Usuários**

## 1. Objetivo e escopo

Esta especificação define o comportamento, os estados, as validações e as mensagens das telas de Usuários do MVP, para orientar a [TASK-USER-008 — Implementar as telas de usuários](../../09-tasks/frontend/task-user-008-telas-de-usuarios.md). É o entregável da [TASK-UX-012 — Especificar as telas de Usuários do MVP](../../09-tasks/ux-ui/task-ux-012-especificar-telas-de-usuarios.md).

### Incluído

- Convite de funcionário: formulário, travas pelo escopo da permissão, confirmação da data de admissão, e-mail já usado, falha no envio e convite enviado ([FEAT-USER-012 — Convite de funcionário](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md));
- lista de convites pendentes, com reenvio e cancelamento (FEAT-USER-012);
- passagem do login com a senha temporária para a troca obrigatória de senha, que reutiliza a tela de nova senha;
- autocadastro no primeiro acesso, com o bloqueio do aplicativo ([FEAT-USER-013 — Autocadastro no primeiro acesso](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md));
- lista de usuários com busca e filtros, e detalhe do usuário ([FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e [FEAT-USER-008 — Busca de usuários e perfis](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md));
- inativação com motivo e confirmação ([FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md));
- transferência do usuário para outra propriedade, setor e cargo ([FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)), cujo comportamento foi acrescentado na seção 12 pela [TASK-UX-019 — Especificar a transferência de usuário](../../09-tasks/ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md).

> **Decisão de recorte:** por Eduardo Kipper em 2026-10-22, a transferência de usuário passa do recorte `posterior` para `entrega de 23/10`, para destravar os testes sem mocks. A implementação é feita na [TASK-USER-017 — Transferir usuário de propriedade ou de setor](../../09-tasks/backend/task-user-017-transferir-usuario.md) e na [TASK-USER-018](../../09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md). A transferência com aceite pelo destino continua `posterior`, conforme o contrato de Usuários.

### Fora do escopo

- Redesenho da tela de nova senha, que é reutilizada;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- conteúdo dos e-mails do convite, definido em [Conteúdo e Mensagens — E-mails do Convite](../conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md), e mensagens do login com senha temporária, definidas na seção 9 de [Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md);
- edição dos dados de outro usuário, que não entra no MVP (DOC-072), e histórico e perfis, cujo recorte é `posterior`. A transferência saiu desta lista pela decisão de recorte de 2026-10-22, registrada acima;
- a transferência com aceite pelo destino, de recorte `posterior`, e a troca de cargo no mesmo setor e na mesma propriedade, ainda sem definição no contrato de Usuários (`x-sura-pendencia` de `transferUser`);
- propriedades visuais, medidas, cores e tipografia, que permanecem no Figma e no Design System;
- decisão das regras de negócio em aberto nas Feature Specs, que permanecem como pendências na seção 16.

> **Decisão de recorte:** por Eduardo Kipper em 2026-11-06, na decisão DOC-072 da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), registrada no [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md): a edição dos dados de outro usuário não entra no MVP, e a reativação de usuário entra no MVP, especificada na [FEAT-USER-015 — Reativação de usuário](../../03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md). Os frames de edição ([USR 05 · Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18843), [USR 05.1 · Editar — Campos travados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20013) e [USR 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19763)) ficam fora desta especificação (seção 14.2). As telas, os estados e os textos da reativação estão na [SPEC-016 — Edição e reativação de usuário](../../../specs/016-edicao-e-reativacao-de-usuario/spec.md); aqui ficam só os pontos de entrada (seções 5.3 e 10).

## 2. Fontes e situação delas

| Fonte | Status | Uso nesta especificação |
| --- | --- | --- |
| FEAT-USER-004, 005, 006, 008, 012 e 013 | aprovado | Comportamento esperado e critérios |
| [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) | aprovado | Transferência: alcance, travas e sugestão de perfis |
| [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) | aprovado, decisão aceita | Convite, senha temporária, reenvio, cancelamento e CEP |
| [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) | aprovado | Revogação de sessões, foto, `FORBIDDEN` e verificação da foto |
| [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) | aprovado | Campos, situações, permissões e códigos de erro |
| [Fluxo do Usuário — Convite e Primeiro Acesso](../userflows/fluxo-de-convite-e-primeiro-acesso.md) | aprovado | Caminho completo do convite ao usuário ativo |
| [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 14, 16 e 17 | em revisão, ainda não validado | Navegação, permissões e estados previstos |
| [Inventário de wireframes](../figma/inventario-de-wireframes.md) e [Design System do SURA](../design-system/design-system-do-sura.md) | aprovado | Frames e componentes |

Os frames foram consultados no Figma em 2026-10-13. Os textos entre aspas foram transcritos dos frames ou, quando indicado "do contrato", dos exemplos de erro do Contrato OpenAPI de Usuários. Os textos marcados "(proposto)" cobrem estados que ainda não têm frame: foram escritos nesta especificação a partir dos padrões dos frames de Usuários e de Estrutura Organizacional e valem com a aprovação do documento. Os frames de transferência da tela da propriedade (PROP 09.1, PROP 09.2 e PROP 10) foram consultados em 2026-10-23 para a seção 12.

## 3. Princípios de experiência fixados pelas fontes

1. **O convite pede só cinco dados.** E-mail, propriedade, setor, cargo e data de admissão; não há gestor, nome nem senha (FEAT-USER-012).
2. **O que o escopo fixa aparece preenchido e travado**, e o servidor recusa o que estiver fora do escopo.
3. **Nada é apresentado como concluído antes da resposta de sucesso.** Vale para o convite, o reenvio, o cancelamento e a inativação (ADR-026 e ADR-025). Em falha, a tela informa que a ação não foi concluída e permite repetir, sem duplicar.
4. **Convite pendente não é usuário ativo.** A situação aparece como texto, e não só como cor (Mapa do Módulo, seção 16).
5. **O aplicativo fica bloqueado até a conclusão do autocadastro** (FEAT-USER-013).
6. **CPF e endereço de outro usuário dependem de `users.personalData.read`.** Com a permissão, aparecem completos. Sem ela, o endereço é omitido pelo servidor (contrato), e o CPF aparece mascarado (DOC-072); o formato e o lugar da máscara estão pendentes (seção 10).
7. **O gestor é derivado, e não cadastrado** (`RN-ORG-113`): a tela o mostra, mas nunca o edita.
8. **Ações sensíveis pedem confirmação** (Mapa do Módulo, seção 16).

## 4. Padrões comuns às telas

### 4.1 Estados das listas

Valem para a lista de usuários (seção 9) e, nas partes aplicáveis, para a de convites pendentes (seção 6). Os textos da lista de usuários são os dos frames USR 15.01 a 15.16, com os links na [SPEC-015 — Usuários: lista, convite, detalhe e inativação](../../../specs/015-usuarios-lista-convite-e-detalhe/spec.md).

| Estado | Quando ocorre | Comportamento | Frame |
| --- | --- | --- | --- |
| Carregando | Ao abrir a lista, buscar, filtrar ou ordenar | Cards em esqueleto no lugar dos registros e o texto "Carregando usuários…"; busca e "Convidar colaborador" permanecem visíveis (USR 15.10) | [USR 01.6 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2602) |
| Preenchido | A consulta retorna registros | Cards, contagem acumulada "Mostrando 10 de 122 usuários", controle "Ordenar" e o botão "Mostrar mais" (4.3) | [USR 01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-667) |
| Vazio | Não há nenhum usuário cadastrado | "Nenhum usuário cadastrado ainda", a frase do USR 15.11 e o botão "Convidar colaborador" dentro do bloco, só para quem tem a permissão de convite | [USR 01.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1408) |
| Nenhum resultado | A busca ou os filtros não retornam registros | "Nenhum usuário encontrado" / "Não encontramos usuários com "<termo>" nesses filtros." (USR 15.12) e o botão "Limpar busca", que limpa a busca e os filtros aplicados, em coerência com o texto do frame e com a decisão de 2026-10-08 para as listas de Estrutura Organizacional (proposto) | [USR 01.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1193) |
| Erro de carregamento | A consulta falha | "Não foi possível carregar os usuários" / "Confira sua internet e tente novamente." e o botão "Tentar novamente", que repete a consulta (USR 15.13) | [USR 01.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1624) |
| Sem conexão | O aparelho está sem internet | "Sem internet", com a frase do frame e o botão "Tentar novamente" | USR 15.15 |
| Erro ao carregar mais | A página seguinte falha | Os cards e "Mostrar mais" ficam, com o alerta "Não foi possível carregar mais itens." e "Tentar novamente", que repete só essa página | USR 15.14 |
| Sem permissão | O colaborador não tem `users.users.read` | A lista e a busca não são exibidas. A tela mantém o título e o subtítulo ("Veja, busque e gerencie os usuários da rede.") e mostra "Você não tem acesso a esta área", "Peça acesso a um administrador para ver os usuários." e o botão "Voltar ao início" (USR 15.16) | [USR 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3633) |

### 4.2 Estados dos formulários e das ações

| Estado | Comportamento |
| --- | --- |
| Validação de campo | Mensagem junto ao campo recusado, com o campo em destaque (borda e ícone de erro) e a mensagem abaixo dele; o envio fica bloqueado enquanto houver erro. O servidor identifica o campo em `details.field`, mas nunca devolve o valor (`VALIDATION_ERROR`, ADR-011). Exemplos em [USR 02.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5647) e [USR 03.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2329-2584) |
| Enviando | O botão de envio mostra o gerúndio da ação ("Enviando convite…", "Criando conta…", "Inativando…", "Transferindo…") e fica bloqueado; os campos e os demais botões ficam esmaecidos. Frames: [USR 02.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5916), [USR 03.15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2329-2788) e [USR 06.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3265) |
| Cancelar no convite | Com dados preenchidos, sair pede confirmação com o pop-up "Descartar alterações?" do USR 15.21, porque, sem rascunho, sair apaga tudo o que foi digitado. Vale só no convite: nos outros cadastros continua a DEC-099 q2, que sai sem pop-up até o merge da SPEC-014 ([DEC-105](https://suricatotask.lovable.app/decisoes) q1) |
| Cancelar na inativação e na transferência | "Cancelar" sai do fluxo sem salvar. Com dados preenchidos ou alterados, pede confirmação. Na inativação: "Descartar alterações?" / "O motivo que você escreveu será perdido.", com "Sim, descartar" e "Continuar editando" (USR 15.53). Na transferência: "Descartar alterações?" / "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.", com "Descartar" e "Continuar editando" (proposto, padrão de [PROP 04.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5232)) |
| Sessão inválida | `AUTH_ACCESS_TOKEN_FAILED` leva ao login, conforme a [Especificação de UX/UI — Retomada de Acesso](especificacao-de-ux-ui-retomada-de-acesso.md) |
| Sem permissão para a ação | A ação não é oferecida a quem não tem a permissão; se o servidor recusar com `FORBIDDEN`, a tela informa que a ação não está disponível, sem mostrar a permissão técnica. O pop-up diz "Sem permissão para esta ação" / "Você não tem permissão para <inativar usuários ou convidar colaboradores>. Fale com o administrador do SURA.", com "Entendi" (USR 15.22 e 15.54), que substitui o texto de [USR 07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3677) e [USR 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3688) |
| Serviço indisponível | `SERVICE_UNAVAILABLE`: a ação não é concluída, a tela informa a indisponibilidade e permite tentar de novo. Mensagem do contrato: "Serviço temporariamente indisponível. Tente novamente." Cada ação tem texto próprio nas seções 5 a 12 |
| Alteração salva | **Não se aplica no MVP:** não há edição dos dados de outro usuário (DOC-072). O resultado das ações concluídas é mostrado pelas telas e pop-ups de sucesso de cada seção |

### 4.3 Padrões das telas revisadas

As regras de "Mostrar mais", da contagem no painel de filtros, da ordenação, do tempo estimado e do rascunho estão nas seções 4.4 e 4.5 da [Especificação de UX/UI — Estrutura Organizacional](especificacao-de-ux-ui-estrutura-organizacional.md) e valem para Usuários, com as particularidades abaixo. As decisões são de Eduardo Kipper e Bianca Volpato, em 2026-10-29, pela [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md).

**Listas.** A lista de usuários (seção 9) e a de convites pendentes (seção 6) carregam 10 itens por vez (`pageSize=10`), com "Mostrar mais" e a contagem acumulada, como "Mostrando 10 de 122 usuários". O botão do painel de filtros da lista de usuários mostra "Ver <N> usuários".

| Lista | Opções de "Ordenar" | Padrão |
| --- | --- | --- |
| Usuários (`listUsers`) | "Nome" (`name`) e "Data" (`createdAt`), com a seta "⌄" na ordem inicial de cada um (de A a Z, `asc`; mais recentes primeiro, `desc`) e "⌃" na inversa | "Nome" com "⌄", de A a Z |
| Convites pendentes (`listInvitations`) | "Nome" e "Data", com a seta, depois da mudança no contrato abaixo | Do mais recente para o mais antigo (seção 6) |

> **PENDENTE:** `listInvitations` não tem `sortBy` nem `sortOrder`. A ordenação na lista de convites pendentes foi decidida por Eduardo Kipper em 2026-10-29 e exige mudança no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) (Tech Lead).

**Tempo estimado.** O convite mostra "Etapa única · cerca de 1 min". O autocadastro mostra "Etapa <X> de 4 · cerca de 3 min" em todas as etapas, com o tempo da primeira etapa do [USR 17.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4450). Os tempos "2 min", "1 min" e "menos de 1 min" das demais etapas do autocadastro deixam de ser usados.

> **Decisão:** por Bianca Volpato em 2026-10-29, pela TASK-DOC-056, o convite, que tem uma etapa só, mantém "Etapa única".

> **PENDENTE:** nos frames, o texto da etapa do autocadastro está em maiúsculas, e o dos demais cadastros, não. Alinhar no Figma (UX).

**Rascunho do convite.** O convite guarda o rascunho no aparelho, conforme a seção 4.5 da Especificação de UX/UI — Estrutura Organizacional: salvo a cada campo, um rascunho de convite, válido por 7 dias, retomado pelo aviso "Continuar de onde parou?" e mantido ao tocar em "Cancelar". O rascunho do convite guarda dados pessoais de outra pessoa, o e-mail e a data de admissão do convidado.

> **PENDENTE:** avaliação do Jurídico sobre guardar no aparelho, por até 7 dias, o e-mail e a data de admissão do convidado (LGPD), antes da implementação do rascunho, na TASK-ORG-064.

O autocadastro não tem rascunho (DEC-074 q4).

## 5. Convite de funcionário

**Frames:** [USR 02.1 · Dados do convite](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2185-1094), [USR 02.2 · E-mail já cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2185-1193), [USR 02.3 · Convite enviado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2185-1297), [USR 02.4 · Confirmar data de admissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3710), [USR 02.5 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2308-2217), [USR 02.7 · Campos travados pelo escopo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5558), [USR 02.8 · Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5647), [USR 02.9 · E-mail com convite pendente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5746), [USR 02.10 · E-mail de usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5831) e [USR 02.11 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5916). O frame [USR 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3688) trata a ação sem permissão. **Frames vigentes do formulário e dos resultados:** USR 15.17 a 15.35, com os links na [SPEC-015 — Usuários: lista, convite, detalhe e inativação](../../../specs/015-usuarios-lista-convite-e-detalhe/spec.md); os textos desta seção são os deles.

**Permissão:** `users.invitations.create`, com escopo de propriedade ou de setor (ADR-007). Sem ela, o botão "Convidar colaborador" da lista não é oferecido.

### 5.1 Formulário

**Fluxo:**

1. O colaborador toca em "Convidar colaborador" na lista de usuários.
2. A tela "Convidar colaborador" ("O colaborador recebe um e-mail para criar a conta.") mostra "Etapa única" e "cerca de 1 min", o bloco "Dados do convite" ("Informe onde o colaborador vai trabalhar.") e a barra fixa com "Cancelar" e "Enviar convite". O link "Voltar" retorna à lista.
3. O colaborador preenche os campos e envia. Durante o envio, o botão mostra "Enviando convite…" e a tela fica bloqueada (4.2).

| Campo (rótulo no frame) | Obrigatório | Comportamento e validação |
| --- | --- | --- |
| E-mail do colaborador | Sim | Formato válido. Espaços das pontas são removidos e as letras viram minúsculas antes do envio. Não pode pertencer a um usuário nem a um convite pendente (5.3) |
| Propriedade | Sim | Só propriedades ativas dentro do escopo da permissão. Ao trocá-la, setor e cargo escolhidos são limpos |
| Setor | Sim | Só setores ativos na propriedade escolhida e dentro do escopo. Ao trocá-lo, o cargo escolhido é limpo |
| Cargo | Sim | Só cargos ativos do setor escolhido (DEC-072 q4). A escolha abre uma folha com os cargos, "Só aparecem cargos ativos do setor escolhido." e "Confirmar" (USR 15.20) |
| Data de admissão | Sim | De 01/01/2000 até hoje, digitada no formato dd/mm/aaaa. O frame mostra um ícone de calendário, mas o aplicativo não tem seletor de data (pedido à UX/UI no PR da SPEC-015) |

**Campos travados.** O que o escopo da permissão fixa aparece preenchido e sem edição. No USR 15.19, um aviso diz "Alguns campos não podem ser mudados" / "Você só pode convidar para a sua propriedade e o seu setor."; propriedade e setor aparecem com o cadeado e a nota "Definida pela sua permissão." (propriedade) ou "Definido pela sua permissão." (setor); e-mail, cargo e data continuam editáveis. O gerente de hotel tem a propriedade travada e escolhe setor e cargo; o gerente de um setor da sede tem propriedade e setor travados e escolhe o cargo, e o texto do aviso se ajusta aos campos travados. O campo travado não abre a lista de opções e não depende só de cor para ser identificado. Se o servidor responder `FORBIDDEN` por propriedade ou setor fora do escopo, o convite não é enviado e a tela mostra o pop-up de ação sem permissão do USR 15.22.

As opções e os campos que o escopo trava vêm da operação `getInvitationOptions` do [contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), já cortadas no servidor ([SPEC-019 — Opções de filtro do servidor](../../../specs/019-opcoes-de-filtro-do-servidor/spec.md)).

**Mensagens de validação**, junto ao campo recusado:

| Situação | Campo | Mensagem |
| --- | --- | --- |
| E-mail vazio ou em formato inválido | E-mail | "Informe um e-mail válido." (USR 15.23) |
| Setor não escolhido | Setor | "Escolha o setor." (mesmo padrão do USR 15.24) |
| Cargo não escolhido | Cargo | "Escolha o cargo." (USR 15.23) |
| Data não informada | Data de admissão | "Informe a data de admissão." (USR 15.23) |
| Propriedade não escolhida | Propriedade | "Escolha a propriedade." (USR 15.24) |
| Data futura ou anterior a 01/01/2000 | Data de admissão | "Use uma data entre 01/01/2000 e hoje." (USR 15.25) |
| Setor não ativo na propriedade | Setor | O do USR 15.26, com "na propriedade <nome>" (DEC-078 q1) |
| Cargo de outro setor | Cargo | "Este cargo não faz parte do setor <nome>. Escolha outro." (USR 15.27, com a forma da DEC-078 q1) |

### 5.2 Confirmação da data de admissão

Quando o ano da data de admissão é diferente do ano atual, o aplicativo mostra o pop-up do frame USR 15.31 antes de enviar o convite: "Confirmar data de admissão" / "O colaborador <e-mail> será convidado com admissão em <data>, um ano diferente do atual. Confira antes de enviar." As ações são "Confirmar e enviar", que envia o convite, e "Revisar data", que volta a editar a data sem enviar nada. O aviso é do cliente: o contrato não o exige no servidor. O texto do frame prevalece sobre o exemplo da FEAT-USER-012 ("O ano selecionado é 2026. Confirmar?").

### 5.3 E-mail já usado

O convite é recusado com HTTP 409, e o formulário mantém os dados preenchidos para correção. O campo e-mail fica em destaque com a mensagem do caso:

| Caso | Código | Mensagem e frame |
| --- | --- | --- |
| Usuário ativo, em cadastro pendente ou bloqueado | `USER_EMAIL_ALREADY_IN_USE` | "Este e-mail já tem uma conta no SURA." (USR 15.28, campo em erro) |
| Convite pendente (convidado ou convite expirado) | `USER_INVITATION_ALREADY_PENDING` | "Já existe um convite pendente para este e-mail." (USR 15.29, campo em erro), com o link "Ver convites pendentes", que abre a lista da seção 6 |
| Usuário inativo | `USER_EMAIL_BELONGS_TO_INACTIVE_USER` | "Este e-mail pertence a um usuário inativo." / "Para devolver o acesso, reative o usuário em vez de convidar de novo." (USR 15.30, campo em erro). O botão "Reativar usuário" do frame só aparece nas condições descritas abaixo da tabela |

Os textos dos frames valem no lugar dos textos do contrato. O e-mail de um convite cancelado é aceito: o mesmo usuário volta à situação convidado (FEAT-USER-012), e a tela segue o fluxo normal, sem mensagem de e-mail em uso.

**Caminho "Reativar usuário".** A reativação começa no detalhe do usuário inativo (USR 15.38, seção 10) e neste aviso (USR 15.30), conforme a DEC-072 q3. No aviso, o botão leva ao detalhe do usuário inativo e só aparece para quem tem `users.users.reactivate`, `users.users.read` sem escopo e `users.personalData.read`, e quando a busca pelo e-mail encontra o usuário inativo; nos demais casos, inclusive se a busca falhar, aparece só o aviso. O formulário do novo vínculo, os estados e os textos estão na [SPEC-016 — Edição e reativação de usuário](../../../specs/016-edicao-e-reativacao-de-usuario/spec.md) (USR 16.04 a 16.16).

### 5.4 Falha no envio do convite

Se a emissão da senha temporária ou o envio dos e-mails falhar, o contrato responde `SERVICE_UNAVAILABLE` (HTTP 503). A tela não apresenta o convite como enviado, mantém o formulário preenchido e permite enviar de novo. A repetição é segura: não gera convite duplicado nem duas senhas temporárias válidas (ADR-026). O convite também não aparece na lista de pendentes.

No USR 15.34, um alerta no topo do formulário diz "Não foi possível enviar o convite" / "O convite não foi enviado. O que você preencheu continua aqui.", com "Tentar novamente" no próprio alerta; o botão da barra continua "Enviar convite". Sem internet, o USR 15.35 mostra uma faixa com "Sem internet. O convite não foi enviado. O que você preencheu continua aqui." e "Tentar novamente", e "Enviar convite" fica desabilitado.

### 5.5 Convite enviado

Só depois da resposta 201, a tela mostra "Convite enviado!" / "Enviamos o e-mail para <e-mail>: o convite e a senha temporária de primeiro acesso. Quando ele concluir o cadastro, o acesso será liberado.", com o resumo (Propriedade, Setor, Cargo e Admissão) e as ações "Convidar outro colaborador", que reabre o formulário vazio, e "Voltar para usuários".

### 5.6 Cargo sem perfil

O convite é recusado com HTTP 409 e `JOB_TITLE_WITHOUT_ROLES` quando o cargo escolhido ainda não tem perfil, porque o convidado não conseguiria autenticar ([Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `inviteUser`, e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)).

- O formulário mantém os dados preenchidos.
- O campo Cargo fica em destaque de erro, com "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos."
- A tela não mostra o alerta de falha de conexão da seção 5.4, e o botão de envio continua "Enviar convite".
- Para quem tem `users.jobTitleRoles.update`, a mensagem traz o link "Vincular perfis ao cargo", que abre o cargo em Vínculos → Cargos, especificado na [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). Sem essa permissão, o link não aparece, e o colaborador escolhe outro cargo.

> **Decisão:** por Bianca Volpato em 2026-10-23, em resposta à pendência da [TASK-USER-019 — Tratar no convite a recusa por cargo sem perfil](../../09-tasks/frontend/task-user-019-tratar-cargo-sem-perfil-no-convite.md) e ao item 3 da issue [SURA-Team/docs-sura#191](https://github.com/SURA-Team/docs-sura/issues/191): o texto adapta ao convite o da seção 6.1 das [Mensagens de Vínculos](../conteudo-e-mensagens/mensagens-de-vinculos.md), e o caminho para Vínculos → Cargos aparece só para quem pode gravar os perfis do cargo.

## 6. Lista de convites pendentes

**Frames:** [USR 08 · Convites pendentes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2308-2382), [USR 08.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2330), [USR 08.2 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2413), [USR 08.3 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2491), [USR 08.4 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2568), [USR 08.5 · Confirmar cancelamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-6345), [USR 08.6 · Convite reenviado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2645), [USR 08.7 · Convite cancelado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2719), [USR 08.8 · Falha no reenvio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2793) e [USR 08.9 · Falha no cancelamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-2867). Os frames têm o link "Voltar" e o botão "Convidar colaborador". O Mapa do Módulo (seção 6.5) prevê a tela dentro da Gestão de Usuários, e o aviso "Ver convites pendentes" do USR 02.9 leva a ela.

**Permissão:** `users.invitations.create`. A lista mostra só os convites enviados pelo próprio colaborador.

**Conteúdo** ("Convites pendentes" / "Acompanhe os convites enviados e reenvie ou cancele quando precisar."). Um resumo mostra a contagem, como "3 convites • 2 pendentes • 1 expirado". Cada card mostra o e-mail, "<Cargo> • <Setor>", "<Propriedade> • Enviado em <data> às <hora> • expira em <data> às <hora>" (no expirado, "expirou em") e um selo de situação, com os botões "Reenviar convite" e "Cancelar convite". O selo usa os rótulos do frame, "Pendente" para a situação convidado e "Expirado" para convite expirado, e não depende só de cor. Os convites aparecem do mais recente para o mais antigo, com "Mostrar mais" (`pageSize` 10, seção 4.3) e, opcionalmente, o filtro por uma das duas situações. O convite não tem nome, porque o convidado ainda não fez o autocadastro.

**Situações e ações.** A lista mostra só as situações convidado e convite expirado. Usuários em cadastro pendente e convites cancelados não aparecem.

| Situação | Ações oferecidas |
| --- | --- |
| Convidado | Reenviar e cancelar |
| Convite expirado | Reenviar e cancelar |

Por decisão de Bianca Volpato em 2026-10-09, a tabela segue o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) ("Reenvio e cancelamento só são aceitos enquanto o usuário estiver na situação `convidado` ou `convite expirado`"), a FEAT-USER-012 e o Contrato OpenAPI de Usuários (`resendInvitation` e `cancelInvitation`). O cancelamento do convite expirado permite encerrá-lo e convidar de novo com outros dados.

**Reenviar.** A ação não pede confirmação. O botão mostra "Reenviando…" e fica bloqueado (proposto). Com a resposta 200, um aviso verde no topo diz "Convite reenviado" / "Enviamos um novo e-mail para <e-mail>. O prazo foi renovado por 24 horas." (USR 08.6), e o card passa à situação convidado, com as novas datas. A senha anterior deixa de valer, e o convidado recebe de novo os dois e-mails.

**Cancelar.** A ação pede confirmação, porque revoga o acesso do convidado: "Cancelar este convite?" / "O convite para <e-mail> deixará de valer e a senha temporária enviada não poderá mais ser usada.", com "Cancelar convite" e "Manter convite" (USR 08.5). A ação revoga a senha temporária e as sessões abertas com ela e só informa sucesso depois da confirmação da Auth API. Com a resposta 200, o convite deixa a lista, e um aviso diz "Convite cancelado" / "O convite para <e-mail> foi cancelado e a senha temporária deixou de valer.", com a contagem do resumo atualizada (USR 08.7).

| Resultado ou estado | Comportamento |
| --- | --- |
| Falha no reenvio (`SERVICE_UNAVAILABLE`) | O convite continua na lista, e um alerta vermelho diz "Não foi possível reenviar o convite" / "Verifique sua conexão e tente novamente." (USR 08.8) |
| Falha no cancelamento (`SERVICE_UNAVAILABLE`) | O convite continua na lista, e um alerta vermelho diz "Não foi possível cancelar o convite" / "O convite continua pendente. Tente novamente em instantes." (USR 08.9) |
| `USER_INVALID_STATE` (por exemplo, o convidado já trocou a senha) | A tela mostra a mensagem do contrato, "Esta ação não está disponível para a situação atual do usuário.", e recarrega a lista (proposto) |
| Carregando | Três cards em esqueleto, "Carregando convites…" e "Convidar colaborador" esmaecido (USR 08.1) |
| Vazio | "Nenhum convite pendente" / "Os convites enviados aparecem aqui até serem aceitos ou expirarem." e o botão "Convidar colaborador" (USR 08.2) |
| Erro de carregamento | "Não foi possível carregar os convites" / "Verifique sua conexão e tente novamente." e o botão "Tentar novamente" (USR 08.3) |
| Sem permissão | "Você não tem acesso aos convites" / "Fale com um administrador para liberar a consulta de convites pendentes." e o botão "Voltar ao início" (USR 08.4) |

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo veem, reenviam e cancelam o convite (FEAT-USER-012).

## 7. Primeiro acesso: login e troca obrigatória de senha

**Frames:** a tela de nova senha é a [AUTH 03.3 · Recuperar senha — Criar nova senha](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2012-1847), reutilizada sem redesenho. O e-mail de primeiro acesso é o [EMAIL 01 · Primeiro acesso — Senha temporária](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2145-1064).

**Fluxo:**

1. O convidado entra com o e-mail e a senha temporária na tela de login.
2. O sistema abre uma sessão restrita (`RN-AUTH-38`), e o aplicativo abre a tela de nova senha com o layout, os textos e o painel da política de senha da [TASK-AUTH-020](../../09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) e da [TASK-AUTH-033](../../09-tasks/frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md).
3. A tela pede só a nova senha e a confirmação. O aplicativo envia a senha temporária digitada no login como senha atual, pela alteração de senha autenticada.
4. Com a senha gravada, a sessão deixa de ser restrita, e o aplicativo segue para o autocadastro (seção 8).

Os textos são os da seção 9 das mensagens de recuperação e política de senha: "Crie uma nova senha", "Escolha uma senha que você ainda não usou." e "Criar nova senha". Nova senha igual à temporária (`RN-AUTH-40`): "Escolha uma senha diferente da senha temporária." Tentativa de usar outra função antes da troca (`AUTH_PASSWORD_CHANGE_REQUIRED`): "Troque sua senha para continuar." e retorno à tela de nova senha. As mensagens de composição da senha seguem a seção 4 do mesmo documento.

> **PENDENTE:** definir o que a ação **Voltar** da tela de nova senha faz no primeiro acesso, já que a sessão está restrita e não há tela anterior além do login.

> **PENDENTE:** a tela usa a alteração de senha autenticada, e não a redefinição da TASK-AUTH-033, e ainda não tem Task de frontend.

## 8. Autocadastro

**Frames:** página SPEC 017 — AUTOCADASTRO ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3143-4590)): [USR 17.01 · Dados — Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4450), [USR 17.02 · Dados — Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4570), [USR 17.03 · Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4685), [USR 17.04 · Nome e sobrenome vazios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4801), [USR 17.05 · CPF já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4916), [USR 17.06 · Servidor recusou o envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-5032), [USR 17.07 · Consultando o CEP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4685), [USR 17.08 · CEP encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4829), [USR 17.09 · CEP não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4972), [USR 17.10 · Consulta indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5109), [USR 17.11 · CEP inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5245), [USR 17.12 · Perfil — Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5453), [USR 17.13 · Foto escolhida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5508), [USR 17.14 · Erro de tamanho](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5571), [USR 17.15 · Foto em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5626), [USR 17.16 · Foto recusada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5681), [USR 17.17 · Revisão preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-4909), [USR 17.18 · Criando conta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5005), [USR 17.19 · Falha ao criar conta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5105), [USR 17.20 · Autocadastro concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5204), [USR 17.21 · Foto recusada — aviso ao abrir o app](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5231), [USR 17.22 · Limite de tentativas com CPF já cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3403-10435), [USR 17.23 · Foto recusada — Enviando nova foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3461-1321) e [USR 17.24 · Foto recusada — Falha ao enviar a nova foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3461-1353). Os frames USR 03.1 a 03.17 da página REVIEW TELAS deixam de valer; o comportamento que muda está na [SPEC-017 — Autocadastro no primeiro acesso](../../../specs/017-autocadastro/spec.md).

**Permissão:** nenhuma além da autenticação; o usuário está na situação cadastro pendente.

**Fluxo:**

1. Concluída a troca de senha, o aplicativo abre o autocadastro ("CRIE SUA CONTA"), com indicador de quatro etapas: "Dados", "Endereço", "Perfil" e "Revisão". As etapas concluídas aparecem marcadas.
2. **Dados** ("Seus dados pessoais" / "Seus dados são protegidos e usados só para o seu acesso."). O usuário informa nome, sobrenome, CPF e telefone ("Só do Brasil, com DDD.") e toca em "Continuar: Endereço" (USR 17.01).
3. **Endereço** ("Seu endereço" / "Digite o CEP e preenchemos o endereço para você."). O usuário informa o CEP. O aplicativo consulta o endereço pelo Serviço de Usuários, nunca direto no ViaCEP, e preenche Estado, Cidade, Logradouro e Bairro. O usuário informa, se quiser, Número e Complemento e toca em "Continuar: Perfil" (USR 17.08).
4. **Perfil** ("Sua foto de perfil" / "Adicione uma foto para a equipe te reconhecer. É opcional."). O usuário pode escolher uma foto ("Escolher foto") ou seguir sem ela ("Pular por agora") (USR 17.12).
5. **Revisão** ("Confira seus dados" / "Confira tudo antes de criar a conta."). A tela mostra os blocos "Dados pessoais" (nome, telefone, CPF e o e-mail de acesso, que vem do convite), "Endereço" (CEP, rua e número, bairro e cidade/UF, complemento) e "Foto de perfil", cada um com o link "Editar", que volta à etapa do bloco. "Criar conta" envia o autocadastro (USR 17.17).
6. Com a resposta 200, a situação passa a ativa, e a tela de conclusão (8.3) é exibida.

O link "← Voltar" e o botão "Voltar" das etapas Endereço, Perfil e Revisão retornam à etapa anterior. A etapa Dados não tem "Voltar": o botão "Cancelar" encerra a sessão e volta ao login, sem guardar o que foi preenchido, porque o autocadastro não tem rascunho (DEC-084 q2 e DEC-074 q4).

| Campo | Obrigatório | Validação |
| --- | --- | --- |
| Nome | Sim | Não vazio ("Informe seu nome.", USR 17.04) |
| Sobrenome | Sim | Não vazio ("Informe seu sobrenome.", USR 17.04) |
| Telefone | Sim | Só do Brasil, com DDD: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), guardado só com números (DOC-062 q4 a q6). Fora da regra: "Informe um telefone com DDD." (USR 17.03) |
| CPF | Sim | 11 dígitos, dígito verificador válido, sem todos os números iguais e único entre os usuários. A máscara "000.000.000-00" é da interface; o contrato recebe só dígitos |
| CEP | Sim | 8 dígitos, com a máscara "00000-000" da interface. CEP em formato inválido é indicado sem consultar o ViaCEP |
| Estado, Cidade, Logradouro e Bairro | Sim | Preenchidos pelo CEP ou manualmente. Estado e Cidade são campos separados (USR 17.08), como `state` e `city` no contrato; Estado é escolhido numa lista ("Selecione") |
| Número | Não | — |
| Complemento | Não | — |
| Foto de perfil | Não | JPEG, PNG, WebP ou HEIC, até 10 MB (ADR-015). Enviada ao Serviço de Arquivos antes de concluir, e o cadastro leva só a referência do arquivo. Passa pela verificação de conteúdo (ADR-023) |

Não há outro dado obrigatório nem aceite de termo de uso e privacidade no MVP (DEC-074 q3, P-03 e P-05 da TASK-DOC-041).

**Mensagens de validação**, junto ao campo recusado (USR 17.03 a 17.05): "Informe seu nome." e "Informe seu sobrenome." para nome ou sobrenome vazio; "Informe um telefone com DDD."; "Informe um CPF válido." para CPF com dígito verificador inválido ou com todos os números iguais; "Este CPF já tem uma conta na rede." para `USER_CPF_ALREADY_IN_USE`, sem link (DEC-074 q1). Os textos dos frames valem no lugar do texto do contrato ("Este CPF já está cadastrado."). Com `VALIDATION_ERROR`, o autocadastro não é concluído, e a tela leva o usuário à primeira etapa que tem campo indicado, com o aviso "A conta não foi criada" / "Corrija os campos destacados para criar a conta." no topo (USR 17.06).

> **PENDENTE:** definir se o aviso "A conta não foi criada" aparece em toda recusa por validação, como no USR 17.06, que o mostra com um campo só, ou só quando há campos de mais de uma etapa (pedido à UX/UI na SPEC-017).

**Limite de tentativas com CPF já cadastrado.** Depois de 5 recusas por `USER_CPF_ALREADY_IN_USE` em 24 horas, o autocadastro é recusado com `USER_CPF_ATTEMPTS_EXCEEDED` (HTTP 429), com qualquer CPF, até completar 24 horas da primeira recusa contada ([ADR-057 — CPF já em uso no autocadastro e limite de tentativas](../../02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md)). A etapa Dados mostra o aviso "Muitas tentativas com CPF já cadastrado" / "Tente de novo amanhã ou fale com o RH." (USR 17.22).

**Bloqueio do aplicativo.** Enquanto o autocadastro não é concluído, nenhuma outra função fica disponível. Se o aplicativo fechar antes da conclusão, o próximo acesso volta ao formulário de autocadastro.

### 8.1 Estados da etapa Endereço

| Estado | Comportamento | Frame |
| --- | --- | --- |
| Consultando o CEP | O campo CEP mostra "Buscando o endereço…"; os demais campos ficam esmaecidos, e "Continuar" fica desabilitado até o resultado | USR 17.07 |
| CEP encontrado | O campo CEP mostra "Endereço encontrado."; Estado, Cidade, Logradouro e Bairro aparecem preenchidos, com aparência de campo bloqueado, e o usuário corrige o CEP se o endereço estiver errado; Número e Complemento ficam editáveis | USR 17.08 |
| CEP não encontrado, ou ViaCEP indisponível ou sem resposta | O contrato devolve `ADDRESS_NOT_FOUND` (HTTP 404) nos dois casos. O campo CEP fica em destaque de aviso, com "CEP não encontrado. Preencha o endereço abaixo."; os campos de endereço ficam vazios e editáveis, e "Continuar" fica habilitado. O usuário preenche o endereço manualmente, sem bloqueio | USR 17.09 |
| Serviço de Usuários sem resposta | Falha de rede, erro 5xx ou tempo esgotado na consulta. O campo CEP fica em destaque de aviso, com "Não foi possível buscar o endereço agora. Preencha abaixo."; os campos ficam editáveis, e "Continuar" fica habilitado | USR 17.10 |
| CEP em formato inválido | O campo CEP fica em destaque de erro, com "Confira o CEP: são 8 números." (DEC-062 q1, a mesma mensagem da propriedade); não há consulta ao ViaCEP, e "Continuar" fica desabilitado | USR 17.11 |

### 8.2 Estados da etapa Perfil (foto)

| Estado | Comportamento | Frame |
| --- | --- | --- |
| Sem foto | Área para a foto, a orientação "JPEG, PNG, WebP ou HEIC, até 10 MB.", "Escolher foto", "Continuar" e "Pular por agora". A orientação segue os formatos do ADR-015 | USR 17.12 |
| Foto escolhida | Miniatura, "Trocar foto", "Remover foto" e "Continuar" | USR 17.13 |
| Erro no arquivo | "O arquivo tem mais de 10 MB. Escolha outra foto."; o botão passa a "Escolher outra foto", e "Continuar" fica desabilitado. "Pular por agora" continua disponível | USR 17.14 |
| Foto em verificação | "Foto em verificação. Você já pode continuar." / "A análise leva poucos minutos. Avisaremos quando terminar.", com "Trocar foto" e "Continuar". A verificação do Serviço de Arquivos é assíncrona e a foto fica em quarentena até ser aprovada (ADR-023). Enquanto a pessoa está nesta etapa, a foto segue como em verificação | USR 17.15 |
| Foto recusada | Só quando a pessoa toca em "Criar conta" e a foto já foi reprovada: a tela leva à etapa Perfil, com "Foto recusada na verificação. Envie outra foto." / "Escolha outra imagem (JPEG, PNG, WebP ou HEIC, até 10 MB).", "Escolher outra foto" e "Continuar sem foto". A foto não é gravada, e o autocadastro pode ser concluído sem ela (FEAT-USER-013) | USR 17.16 |
| Aviso de foto recusada depois da conclusão | Ao abrir o aplicativo ou voltar a ele, se a foto de perfil foi recusada e o aviso ainda não foi visto, um pop-up mostra "Sua foto foi recusada" / "A foto não passou na verificação. Envie outra para completar seu perfil.", com "Enviar nova foto", que abre a escolha de foto, e "Agora não". Aparece uma vez por foto recusada e não depende das notificações; quando elas existirem, a recusa também gera uma notificação | USR 17.21 |
| Enviando a nova foto | Depois de escolher a foto pelo pop-up, o botão mostra "Enviando foto…", e os dois botões ficam bloqueados; com o envio concluído, o pop-up fecha (DEC-084 q1) | USR 17.23 |
| Falha ao enviar a nova foto | O pop-up mostra o alerta "Não foi possível enviar a foto" / "Confira sua conexão e tente de novo. A foto anterior continua recusada.", com "Tentar novamente" e "Agora não" (DEC-084 q1) | USR 17.24 |

> **PENDENTE:** definir a orientação mostrada quando o acesso às fotos do aparelho é negado; nenhum frame mostra esse estado (pedido à UX/UI na SPEC-017). A foto continua opcional, e "Pular por agora" fica disponível.

### 8.3 Resultados

| Situação | Comportamento |
| --- | --- |
| Enviando | Em "Criar conta", o botão mostra "Criando conta…" e fica bloqueado; "Voltar", "← Voltar" e "Editar" ficam esmaecidos (USR 17.18) |
| Sucesso | Situação ativa. A tela de conclusão mostra "TUDO PRONTO" / "Conta criada!" / "Sua conta está pronta e você já entrou.", com o aviso "Se você enviou uma foto de perfil, ela passa por uma verificação rápida." e o botão "Ir para o início", que abre as funções do aplicativo, conforme as permissões (USR 17.20) |
| Falha ao criar conta | Na etapa Revisão, um alerta mostra "Não foi possível criar sua conta" / "Confira sua internet e tente novamente. O que você preencheu continua aqui.", e o botão passa a "Tentar novamente" (USR 17.19). Cobre a falha de conexão, `SERVICE_UNAVAILABLE` e outro HTTP 429; a repetição é segura |
| CPF já usado | `USER_CPF_ALREADY_IN_USE` (HTTP 409); a tela leva à etapa Dados e indica o campo CPF (USR 17.05) |
| Limite de tentativas | `USER_CPF_ATTEMPTS_EXCEEDED` (HTTP 429); a tela leva à etapa Dados e mostra o aviso do limite (USR 17.22) |
| Campo obrigatório ausente, CPF ou CEP inválido | `VALIDATION_ERROR`, conforme as mensagens de validação desta seção |
| Foto já reprovada | `VALIDATION_ERROR` em `photoFileId`; a tela leva à etapa Perfil no estado "Foto recusada" (USR 17.16) |
| Usuário já ativo | `USER_INVALID_STATE`; o aplicativo segue para as funções |

## 9. Lista de usuários

**Frames:** [USR 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-667), [USR 01.1 · Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-961) e [USR 01.7 · Filtros — Opções de status e data](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2672), além dos estados da seção 4.1 ([USR 01.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1193), [USR 01.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1408), [USR 01.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-1624), [USR 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3633) e [USR 01.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2602)). **Frames vigentes:** USR 15.01 a 15.16, com os links na [SPEC-015 — Usuários: lista, convite, detalhe e inativação](../../../specs/015-usuarios-lista-convite-e-detalhe/spec.md).

**Permissão:** `users.users.read` para a lista; o resultado é limitado ao escopo da permissão, e um usuário fora do escopo nunca aparece. `users.invitations.create` para "Convidar colaborador".

**Fluxo:**

1. O colaborador abre "Usuários" ("Veja, busque e gerencie os usuários da rede.").
2. A lista mostra os usuários cadastrados, por nome crescente, com os inativos ocultos (`RN-ORG-167`).
3. O colaborador busca em "Buscar por nome ou e-mail" ou, sem `users.personalData.read`, em "Buscar por nome" (DEC-105 q2). O servidor procura no nome e, só para quem tem `users.personalData.read`, também no e-mail ([ADR-055 — Mascaramento de dados pessoais em Usuários](../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md), item 5).
4. Em "Filtros", a folha "Filtrar usuários" oferece os filtros da tabela abaixo, com "Limpar" e o botão "Ver <N> usuários", que aplica os filtros (4.3). Os filtros se combinam, e a lista só é filtrada ao aplicar.
5. Tocar em um card abre o detalhe (seção 10).
6. O botão "Convites pendentes", abaixo da busca, abre a lista da seção 6. Só aparece para quem tem `users.invitations.create` (DEC-105 q3).

| Filtro (rótulo no frame) | Opções |
| --- | --- |
| Situação | Opções em chips: "Todos" (padrão, sem filtro de situação; os inativos continuam ocultos), "Ativo", "Inativo", "Convite pendente" e "Cadastro pendente", conforme a tabela de situação abaixo |
| Setor | "Todos os setores" e os setores ativos dentro do escopo |
| Cargo | "Todos os cargos" e os cargos ativos dentro do escopo |
| Propriedade | "Todas as propriedades" e as propriedades ativas dentro do escopo |
| Data de cadastro | Campos "De" e "Até" (dd/mm/aaaa), inclusive nas duas pontas (`createdFrom` e `createdTo`). Data inicial posterior à final é recusada com "A data inicial não pode ser depois da final" (USR 15.08). Na contagem de filtros, o período vale por um (USR 15.07 e 15.09) |

As opções de propriedade, setor e cargo vêm da operação `getUserFilterOptions` do [contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), já cortadas no servidor ao escopo da permissão de leitura, na árvore propriedade → setor → cargo, com todos os cargos do setor (SPEC-019, FR-008).

**Conteúdo do card:** iniciais, nome, "Cargo · Setor", situação em texto e propriedade. O vínculo vem do `officialLink` do usuário; o inativo não tem vínculo (`RN-USER-82`), e o card dele mostra só o nome e a situação. Quem está em "Convite pendente" ou "Cadastro pendente" ainda não tem nome: o card mostra o e-mail no lugar, mascarado para quem não tem `users.personalData.read`, com as iniciais tiradas dele.

**Inativos.** Aparecem só com o filtro de situação "Inativo" (`RN-ORG-168`).

**Filtro de situação.** Cada chip de "Situação" envia o parâmetro `status` de `listUsers` abaixo, uma situação por requisição:

| Opção | Parâmetro enviado | Resultado |
| --- | --- | --- |
| Todos (padrão) | `status` omitido | Os usuários de todas as situações, exceto os inativos, inclusive convite cancelado e bloqueado (DEC-072 q6) |
| Ativo | `status=active` | Só os usuários ativos |
| Inativo | `status=inactive` | Só os usuários inativos |
| Convite pendente | `status=pendingInvitation` | Os usuários nas situações convidado e convite expirado, em um único chip |
| Cadastro pendente | `status=registration_pending` | Só os usuários em cadastro pendente |

"Limpar" volta a situação para "Todos".

> **Decisão:** por Bianca Volpato e Eduardo Kipper em 2026-10-28, pela [TASK-DOC-057 — Definir o filtro de situação e o status múltiplo nas listagens](../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md): a lista de usuários mantém as opções "Todos" (padrão, sem os inativos), "Ativo", "Inativo", "Convite pendente" e "Cadastro pendente". Diferentemente das listas de Estrutura Organizacional, em que "Todas" inclui os inativos, aqui "Todos" continua sem os inativos.

> **Decisão:** pela [DEC-012](https://suricatotask.lovable.app/decisoes), do Tech Lead, de 2026-11-16 (q2), "Convite pendente" junta `invited` e `invitation_expired` em um único chip. O parâmetro `status` de `listUsers` continua com um valor por vez (DOC-057 q3, do Tech Lead, de 2026-10-28), e a decisão de 2026-10-28 acima deixa de valer quanto ao status múltiplo. Como juntar ficou com quem executa a TASK-DOC-057, que manteve, por enquanto, as duas requisições juntadas no aplicativo, sem mudança no contrato. Como desfazer: um valor agregado em `listUsers`, com total exato do servidor. A SPEC-015 fez essa troca: `pendingInvitation`.

> **Decisão:** pela [DEC-105](https://suricatotask.lovable.app/decisoes), da UX/UI, de 2026-12-13: sem `users.personalData.read`, o campo de busca diz "Buscar por nome" (q2); o botão "Convites pendentes" fica na lista, abaixo da busca, só para quem tem permissão de convite, e a UX/UI o acrescenta ao USR 15.01 (q3).

> **PENDENTE:** definir se o CPF vale como filtro (FEAT-USER-008).

## 10. Detalhe do usuário

**Frames:** [USR 04 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-4102), [USR 04.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2893), [USR 04.2 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2973), [USR 04.3 · Usuário não encontrado ou sem acesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3049), [USR 04.4 · Usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3125) e [USR 04.5 · Sem CPF e endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3198). **Frames vigentes:** USR 15.36 a 15.43, com os links na [SPEC-015 — Usuários: lista, convite, detalhe e inativação](../../../specs/015-usuarios-lista-convite-e-detalhe/spec.md).

**Permissão:** `users.users.read`.

**Conteúdo** ("Detalhes do usuário" / "Veja os dados deste usuário."). A tela não mostra "Editar", porque a edição dos dados de outro usuário não entra no MVP (DOC-072), nem histórico, que é do recorte `posterior`.

| Bloco | Conteúdo | Comportamento |
| --- | --- | --- |
| Resumo | Avatar, nome, cargo e situação | A situação aparece como texto |
| Dados do usuário ("Contato, onde trabalha e dados pessoais.") | "Onde trabalha": propriedade, gestor e setor. "Contato": e-mail e telefone. "Dados pessoais": CPF e endereço | O gestor é **derivado** da estrutura no momento da consulta (`RN-ORG-113`): o responsável principal do setor na propriedade ou, na falta, o da propriedade. Não é editável. Sem gestor, a linha é omitida |
| Dados restritos | CPF, e-mail, telefone e endereço | Completos só para quem tem `users.personalData.read` e para a própria pessoa. Sem a permissão, o endereço é omitido, e o CPF, o e-mail e o telefone aparecem mascarados, já prontos do servidor, nos formatos do [ADR-055 — Mascaramento de dados pessoais em Usuários](../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md) |
| Transferir usuário ("Mudar propriedade, setor ou cargo.") | Linha que abre a transferência | Só com a permissão e a situação da seção 12.1 |
| Inativar usuário ("O acesso é bloqueado e o usuário sai das listas. O histórico é mantido e dá para reativar depois.") | Botão "Inativar", no fim da tela | Só para usuário ativo e para quem tem `users.users.inactivate` |

**Ações.** "Transferir usuário" só aparece para usuário ativo, em cadastro pendente ou bloqueado e para quem tem `users.users.transfer` (seção 12). "Inativar usuário" só aparece para usuário ativo e para quem tem `users.users.inactivate` (seção 11). Não há ação de excluir.

| Estado | Comportamento |
| --- | --- |
| Carregando | Blocos em esqueleto e "Carregando o usuário…" (USR 15.40) |
| Erro de carregamento | "Não foi possível carregar o usuário" / "Confira sua internet e tente novamente." e o botão "Tentar novamente" (USR 15.41) |
| Sem conexão | "Sem internet" / "Não foi possível carregar o usuário. Confira sua internet." e o botão "Tentar novamente" (USR 15.43) |
| Usuário não encontrado (`USER_NOT_FOUND`) ou sem acesso (`FORBIDDEN`: fora do escopo) | A tela não distingue os dois casos, conforme o ADR-007 e o ADR-019: "Usuário não encontrado" / "Este usuário não existe ou você não tem acesso a ele." e o botão "Voltar para usuários" (USR 15.42) |
| Usuário inativo | Um aviso diz "Usuário inativo" / "O acesso deste usuário está bloqueado. Alguns dados ficam escondidos.". "Dados do usuário" ("Contato e motivo da inativação.") mostra o e-mail, o telefone e o motivo, que é o que o contrato devolve, sem vínculo, CPF nem endereço, e sem as ações de transferir e inativar (USR 15.38, DEC-072 q3). No fim da tela, "Reativar usuário" só aparece para quem tem `users.users.reactivate` e abre o formulário do novo vínculo, descrito na [SPEC-016 — Edição e reativação de usuário](../../../specs/016-edicao-e-reativacao-de-usuario/spec.md) |
| Sem permissão para dados pessoais | O CPF, o e-mail e o telefone aparecem mascarados, e a linha "Endereço" não aparece. O subtítulo do bloco passa a "Onde trabalha e parte do contato e do CPF." (USR 15.37) |

> **PENDENTE:** o contrato deixa pendente a resposta do detalhe quando Estrutura Organizacional está indisponível e o gestor e os nomes do vínculo não podem ser resolvidos.

## 11. Inativação de usuário

**Frames:** botão "Inativar usuário" em [USR 04 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-4102), [USR 06 · Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2105-854), [USR 06.1 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3265), [USR 06.2 · Motivo ausente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-3307), [USR 06.3 · Bloqueio pelo último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-6377), [USR 06.4 · Indisponibilidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-6388), [USR 06.5 · Usuário já inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2326-6399), [USR 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3677) e os pop-ups [AUTH 05 · Pop-up — Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2165-1219) e [AUTH 05 · Pop-up — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2165-1244), que o Inventário de wireframes lista na seção USUÁRIOS. **Frames vigentes:** USR 15.44 a 15.59, na página da [SPEC-015 — Usuários: lista, convite, detalhe e inativação](../../../specs/015-usuarios-lista-convite-e-detalhe/spec.md).

**Permissão:** `users.users.inactivate`. O usuário está ativo. Sem a permissão, o pop-up do USR 15.54 diz "Sem permissão para esta ação" / "Você não tem permissão para inativar usuários. Fale com o administrador do SURA.", com "Entendi".

**Fluxo:**

1. O colaborador toca em "Inativar usuário" no detalhe.
2. A tela "Inativar usuário" ("O acesso será bloqueado, mas o histórico é mantido.") mostra o resumo do usuário (nome e "Cargo • Setor • Situação") e o bloco "Motivo da inativação" ("Informe por que o acesso está sendo encerrado."), com o campo de texto "Motivo" ("Escreva o motivo. Ele fica no histórico."). O rodapé informa "A inativação será registrada no histórico do usuário." A barra fixa tem "Cancelar" e "Inativar usuário".
3. O motivo é **obrigatório**, em texto livre e sem catálogo (contrato e decisão de Eduardo Kipper de 2026-10-06). Sem motivo, a inativação não é enviada, e o campo é indicado.
4. Ao tocar em "Inativar usuário", o aplicativo pede confirmação com o pop-up "Inativar <nome>?", "O acesso será bloqueado e o usuário sairá das listas. O histórico é mantido e dá para reativar depois.", com "Sim, inativar usuário" e "Manter ativo" (USR 15.47, com o texto da DEC-105 q4). A inativação só é enviada depois da confirmação.
5. O servidor encerra o vínculo, revoga as sessões na Auth API e só responde sucesso depois dessa confirmação. A tela mostra o pop-up "Usuário inativado" / "O acesso de <nome> foi bloqueado. O histórico continua disponível e dá para reativar quando quiser.", com "Voltar para usuários", que leva à lista (USR 15.49, com o texto da DEC-105 q4).

**Resultados:**

| Resultado | Comportamento |
| --- | --- |
| Inativado | A situação passa a inativa, e o usuário sai da lista padrão |
| Enviando | O botão mostra "Inativando…" e fica bloqueado; o campo e "Cancelar" ficam esmaecidos (USR 15.48) |
| Motivo ausente | `VALIDATION_ERROR` com `details.field` = `reason`; o campo fica em destaque, com "Informe o motivo da inativação." (USR 15.46), e o usuário não é alterado |
| Auth API indisponível | `SERVICE_UNAVAILABLE` (HTTP 503). A inativação **não** aparece como concluída. O pop-up diz "A inativação não foi concluída" / "O sistema não respondeu. O acesso de <nome> continua ativo. Você pode tentar novamente sem problema.", com "Tentar novamente", que repete o envio, e "Fechar", que volta ao formulário com o motivo mantido (USR 15.51, com o texto da DEC-105 q4). A repetição é segura |
| Sem conexão | Uma faixa diz "Sem internet. A inativação não foi enviada. O motivo continua aqui.", com "Tentar novamente" (USR 15.55) |
| Último responsável | `USER_IS_LAST_PROPERTY_MANAGER` (HTTP 409). A inativação é bloqueada, e a situação não muda. O pop-up diz "Não é possível inativar" / "<Nome> é a última pessoa responsável ativa pela propriedade <Propriedade>. Defina outro responsável antes de inativar.", com "Entendi" (USR 15.50, com a forma da DEC-078 q1) |
| Responsável principal | `USER_IS_PRIMARY_PROPERTY_MANAGER` (HTTP 409), no primeiro envio. Nada muda. A tela mostra, antes do motivo, um bloco "Novo principal da propriedade <nome>" por propriedade, com os responsáveis que ficam; sem a escolha, a inativação não segue (USR 15.56 e 15.57; PROP 13.24 a 13.26; DEC-072 q1) |
| Único administrador | `USER_ADMIN_MINIMUM`; o pop-up diz "Não é possível inativar" / "Não é possível inativar o único administrador.", com "Entendi" (USR 15.58, DEC-072 q2) |
| Trava de cargo | `FORBIDDEN` para quem tem a permissão; o pop-up diz "Não é possível inativar" / "Você só pode inativar quem tem cargo abaixo do seu.", com "Entendi" (USR 15.59, DEC-072 q2) |
| Já inativo | `USER_ALREADY_INACTIVE`; o pop-up diz "Este usuário já está inativo" / "O acesso de <Nome> já está bloqueado. Nenhuma ação é necessária.", com "Voltar aos detalhes" (USR 15.52) |
| Sem permissão | `FORBIDDEN` para quem não tem a permissão; pop-up do USR 15.54 |

> **Decisão:** pela [DEC-105](https://suricatotask.lovable.app/decisoes) q4, da UX/UI, de 2026-12-13: os textos da confirmação, do concluído e da indisponibilidade valem para qualquer pessoa, porque o cadastro não guarda gênero. Eles substituem os dos USR 15.47, 15.49 e 15.51.

## 12. Transferência de usuário

**Frames:** nenhum frame de Usuários cobre a transferência; todos os estados desta seção estão listados para desenho na seção 14.1, e os textos são propostos. Os frames de transferência da tela da propriedade ([PROP 10 · Colaboradores vinculados — Transferir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4601), [PROP 09.1 · Transferir — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4698) e [PROP 09.2 · Transferir — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4730)) foram usados só como padrão de texto da confirmação e do sucesso, porque divergem do contrato (seção 14.2).

**Fontes:** [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md); operações `transferUser`, `getJobTitleRoles`, `listRoles` e `getUserRoles` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml); ADR-016 e ADR-030. Implementação na [TASK-USER-017](../../09-tasks/backend/task-user-017-transferir-usuario.md) e na [TASK-USER-018](../../09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md).

**Permissão:** `users.users.transfer`, sem escopo ou com escopo `property` ou `sector` (ADR-030). A sugestão e a lista de perfis usam `getJobTitleRoles`, `listRoles` e `getUserRoles`, que exigem `users.roles.read`.

**Princípios** (contrato de Usuários e ADR-030):

1. A transferência é **imediata**: o vínculo anterior é encerrado e preservado no histórico, e o novo vale na resposta de sucesso. Nada aparece como transferido antes dela.
2. Propriedade, setor e cargo de destino são obrigatórios.
3. A transferência é ação sensível e exige confirmação (FEAT-USER-005).
4. O gestor não é escolhido: passa a ser derivado da estrutura do destino (`RN-ORG-118`).
5. A transferência nunca atribui nem remove o `admin`.

### 12.1 Ponto de entrada

1. No detalhe do usuário (seção 10), o colaborador toca em "Transferir usuário", no bloco Resumo.
2. O botão aparece para quem tem `users.users.transfer` e para usuário nas situações que o contrato transfere: ativo, cadastro pendente (`registration_pending`) e bloqueado (`blocked`). Não aparece para usuário inativo nem nas situações de convite (`invited`, `invitation_expired` e `invitation_cancelled`), que o contrato recusa com `USER_INVALID_STATE`.
3. O alcance e as travas do ADR-030 são verificados pelo servidor: com escopo, o vínculo atual do usuário (origem) e o destino precisam estar no alcance — com `property`, na propriedade de quem transfere; com `sector`, na propriedade e no setor de quem transfere —; o cargo atual do usuário precisa ser inferior ao de quem transfere; e um usuário com o `admin` só é transferido por quem também o tem. Quando recusam, a tela mostra o pop-up de sem permissão (12.5).

> **PENDENTE:** o contrato de Usuários não tem operação que informe ao aplicativo se o alcance e as travas do ADR-030 permitem transferir um usuário específico. Até isso ser definido, o botão depende só da permissão e da situação, e a recusa chega como `FORBIDDEN` depois do envio.

O contrato permite que a mesma operação dê vínculo oficial a um usuário que ainda não tem, como o administrador inicial (ADR-030). Como não há origem, só quem tem o `admin` faz essa transferência (decisão de Eduardo Kipper de 2026-10-23, no contrato). Nesse caso, o botão aparece só para quem tem o `admin`, e o bloco "Vínculo atual" (12.2) mostra "Sem vínculo oficial" (proposto).

A pré-condição da FEAT-USER-005 ("O usuário está ativo e tem vínculo oficial") não cobre o usuário em cadastro pendente, o bloqueado nem o sem vínculo oficial; esta seção segue o contrato, que tem precedência sobre a Feature Spec.

### 12.2 Escolha do destino

A tela "Transferir usuário" ("Escolha onde o colaborador vai trabalhar.", proposto) tem o link "Voltar", que retorna ao detalhe, e os botões "Cancelar" e "Transferir".

| Bloco | Conteúdo |
| --- | --- |
| Colaborador | Nome e situação do usuário, como no resumo da inativação |
| Vínculo atual ("Onde o colaborador trabalha hoje.") | Propriedade, setor e cargo atuais, só para leitura |
| Novo vínculo ("Escolha a propriedade, o setor e o cargo de destino.") | Campos de propriedade, setor e cargo de destino |
| Perfis do novo cargo | Só quando o cargo muda (12.3) |

Os campos de destino começam vazios, com só o que o escopo fixa já preenchido e travado, como no frame USR 19.08 (cenário 4 da história 4 da SPEC-019). As opções seguem as do convite (seção 5.1):

| Campo | Obrigatório | Opções e validação |
| --- | --- | --- |
| Propriedade | Sim | Só propriedades ativas dentro do escopo da permissão. Ao trocá-la, setor e cargo escolhidos são limpos |
| Setor | Sim | Só setores ativos na propriedade escolhida e dentro do escopo. Ao trocá-lo, o cargo escolhido é limpo |
| Cargo | Sim | Só cargos do setor escolhido. Com escopo `property` ou `sector`, só cargos inferiores ao cargo de quem transfere na árvore de cargos, dentro da propriedade de quem transfere ou, com `sector`, da propriedade e do setor de quem transfere; sem escopo, qualquer cargo do setor (ADR-030 e contrato de Usuários) |

Assim, só aparecem como destino as combinações válidas de propriedade, setor e cargo, e o cargo de destino respeita o alcance da permissão. O que o escopo fixa aparece preenchido e travado, como no convite. Se o servidor recusar mesmo assim, a tela segue a seção 12.5.

As opções, o que o escopo trava e o vínculo atual vêm da operação `getUserTransferOptions` do [contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), com os cargos já limitados no servidor ([SPEC-019 — Opções de filtro do servidor](../../../specs/019-opcoes-de-filtro-do-servidor/spec.md)).

**Destino que não é transferência.** Se a propriedade e o setor escolhidos forem os atuais, "Transferir" fica desabilitado, com a nota "Escolha uma propriedade ou um setor diferente do atual." (proposto). Isso cobre o destino igual ao vínculo atual, que o contrato recusa com `TRANSFER_SAME_DESTINATION`, e a troca de cargo no mesmo setor e na mesma propriedade, que está fora do escopo (seção 1) e continua pendente no contrato.

**Mensagens de validação**, junto ao campo, com os textos do convite: "Selecione a propriedade.", "Selecione o setor.", "Selecione o cargo.", "Este setor não está ativo nesta propriedade." e "Este cargo não pertence ao setor escolhido.".

### 12.3 Perfis quando o cargo muda

Quando o cargo de destino é diferente do atual, a tela mostra o bloco "Perfis do novo cargo" ("Confira os perfis que o colaborador vai ter no novo cargo.", proposto):

1. ao escolher o cargo, o aplicativo consulta `getJobTitleRoles` do cargo de destino e mostra "Carregando perfis…";
2. o bloco lista os perfis cadastrados (`listRoles`), com os perfis do cargo de destino já marcados como sugestão;
3. quem transfere confirma a sugestão ou ajusta, marcando e desmarcando perfis;
4. o `admin` não é oferecido. A nota fixa do bloco diz "Os perfis marcados substituem os perfis atuais do colaborador. O perfil de administrador não é alterado." (proposto);
5. ao confirmar, a lista marcada é enviada como `roles`.

| Situação | Comportamento |
| --- | --- |
| Cargo sem perfis | `getJobTitleRoles` devolve lista vazia, e não erro. Nenhum perfil aparece marcado, e o bloco mostra "Este cargo não tem perfis sugeridos. Marque ao menos um perfil." (proposto) |
| Nenhum perfil marcado, usuário sem o `admin` | "Transferir" fica desabilitado, e o bloco mostra "Marque ao menos um perfil." (proposto). Corresponde a `USER_WITHOUT_ROLES` (`RN-AUTH-12`) |
| Nenhum perfil marcado, usuário com o `admin` | O contrato aceita a lista vazia, e o usuário fica só com o `admin`. "Transferir" fica habilitado, e o bloco mostra "O colaborador ficará só com o perfil de administrador." (proposto). O aplicativo sabe se o usuário tem o `admin` pelos perfis dele (`getUserRoles`, que também exige `users.roles.read`) |
| Falha ao carregar os perfis | "Não foi possível carregar os perfis do cargo." e o botão "Tentar novamente" (proposto). "Transferir" fica desabilitado até a lista carregar |
| Cargo volta a ser o atual | O bloco some, e `roles` não é enviado; os perfis do colaborador não mudam (ADR-030) |

Quando só a propriedade ou o setor mudam e o cargo continua o mesmo, o bloco não aparece, e os perfis não mudam.

> **PENDENTE:** `getJobTitleRoles`, `listRoles` e `getUserRoles` exigem `users.roles.read`, que o contrato não associa a `users.users.transfer`. Definir o que a tela faz quando quem transfere não tem essa permissão e o cargo muda, já que sem a lista não é possível enviar `roles`.

### 12.4 Confirmação e sucesso

Ao tocar em "Transferir", o aplicativo pede confirmação, no padrão do PROP 09.1: "Transferir colaborador?" / "<Nome> passa para <Cargo> em <Setor>, na propriedade <Propriedade>. O vínculo atual será encerrado e mantido no histórico.", com "Transferir" e "Cancelar". Quando o cargo muda, o texto acrescenta "Os perfis marcados substituem os perfis atuais." (proposto). A transferência só é enviada depois da confirmação.

Durante o envio, o botão mostra "Transferindo…" e a tela fica bloqueada (4.2).

Só depois da resposta 200, no padrão do PROP 09.2, um pop-up diz "Colaborador transferido" / "<Nome> agora trabalha em <Setor>, na propriedade <Propriedade>.", com "Fechar" (proposto). "Fechar" leva ao detalhe do usuário, recarregado com o novo vínculo e o gestor derivado do destino. A lista de usuários mostra o novo vínculo na próxima consulta.

### 12.5 Erros e estados

| Resultado ou estado | Comportamento |
| --- | --- |
| `VALIDATION_ERROR` com `details.field` igual a `propertyId`, `sectorId` ou `jobTitleId` | O vínculo não muda. O campo indicado fica em destaque com a mensagem da seção 12.2 do caso; para propriedade, setor ou cargo inexistente, "Esta opção não está mais disponível. Escolha outra." (proposto) |
| `VALIDATION_ERROR` com `details.field` igual a `roles` | O bloco de perfis fica em destaque, com "Revise os perfis marcados." (proposto) |
| `USER_WITHOUT_ROLES` (HTTP 409, usuário sem o `admin`) | O bloco de perfis fica em destaque, com "Marque ao menos um perfil." |
| `FORBIDDEN` (sem a permissão, origem ou cargo de destino fora do alcance, ou uma das travas) | A transferência não é feita. Pop-up de sem permissão (4.2): "Sem permissão para esta ação" / "Seu perfil não permite esta transferência. Fale com o administrador do SURA.", com "Entendi" (proposto). A tela mantém o formulário |
| `TRANSFER_SAME_DESTINATION` (HTTP 409) | O destino é igual ao vínculo atual, e nada é gravado. Ocorre quando o detalhe estava desatualizado ou quando uma transferência anterior foi concluída sem que a resposta chegasse. O aplicativo recarrega o detalhe e mostra o pop-up "O colaborador já está neste vínculo" / "<Nome> já trabalha em <Setor>, na propriedade <Propriedade>. Nenhuma alteração foi feita.", com "Voltar aos detalhes" (proposto) |
| `USER_INVALID_STATE` (HTTP 409, convite pendente) | A mensagem do contrato, "Esta ação não está disponível para a situação atual do usuário.", com "Voltar aos detalhes", que recarrega o detalhe, como nos convites pendentes (seção 6) |
| `USER_ALREADY_INACTIVE` (HTTP 409) | Pop-up "Este usuário está inativo" / "<Nome> não tem vínculo para transferir.", com "Voltar aos detalhes", que recarrega o detalhe (proposto) |
| `USER_NOT_FOUND` (HTTP 404) | Estado do USR 04.3: "Usuário não encontrado ou sem acesso" e "Voltar para usuários" |
| `SERVICE_UNAVAILABLE` (HTTP 503: Estrutura Organizacional ou Auth API indisponível) | A transferência **não** aparece como concluída, e o vínculo e os perfis continuam os mesmos. Pop-up "Transferência indisponível" / "Não foi possível concluir agora. O vínculo atual foi mantido. Tente novamente em instantes.", com "Entendi"; a tela mantém o formulário para repetir (proposto) |
| Falha de conexão | Alerta no topo do formulário: "Não foi possível transferir o colaborador" / "Verifique sua conexão e tente novamente. Os dados foram mantidos." (proposto). Os erros do contrato acima nunca usam este texto |
| Sessão inválida | `AUTH_ACCESS_TOKEN_FAILED`, conforme 4.2 |
| Carregando opções | Os campos de destino mostram "Carregando…" e ficam desabilitados até as opções chegarem (proposto) |
| Erro ao carregar opções | "Não foi possível carregar as opções de destino." e o botão "Tentar novamente"; "Transferir" fica desabilitado (proposto) |
| Cancelar com alterações | "Descartar alterações?", conforme 4.2 |

**Repetição depois de falha de conexão.** Se a resposta se perder e a transferência for repetida para o mesmo destino, o contrato responde `TRANSFER_SAME_DESTINATION`, sem gravar novo histórico, e a tela segue a linha correspondente acima. A repetição não duplica a transferência.

## 13. Estados por tela

"X" indica o estado especificado nesta especificação; "—" indica que não se aplica. Os frames que faltam estão na seção 14.1.

| Estado | Convite | Convites pendentes | Autocadastro | Lista | Detalhe | Inativação | Transferência |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Carregando | — | X | X (consulta do CEP) | X | X | — | X (opções e perfis) |
| Vazio | — | X | — | X | — | — | X (cargo sem perfis) |
| Nenhum resultado | — | — | — | X | — | — | — |
| Erro | — | X | — | X | X | — | X |
| Sem permissão | X | X | — | X | X | X | X |
| Confirmação | X (data de admissão) | X (cancelar) | — | — | — | X | X |
| Falha no envio do convite | X | — | — | — | — | — | — |
| CEP não encontrado | — | — | X | — | — | — | — |
| Foto em verificação | — | — | X | — | — | — | — |
| Foto recusada | — | — | X | — | — | — | — |
| Indisponibilidade de serviço | X | X | X | X | — | X | X |
| Alteração salva | — | — | — | — | — | — | X (transferência concluída) |

## 14. Frames a desenhar e divergências dos frames

### 14.1 Estados sem frame

Os frames de Usuários cobrem o convite e seus estados, os convites pendentes, o autocadastro nas quatro etapas e seus estados, a lista, o detalhe, a inativação e as recusas por falta de permissão. Os textos dos estados abaixo estão propostos nas seções 5 a 12. Faltam os frames, para desenho antes da aprovação:

| Tela | Estados sem frame |
| --- | --- |
| Convite | Aviso "Continuar de onde parou?" (4.3); cargo sem perfil (`JOB_TITLE_WITHOUT_ROLES`), com e sem o link "Vincular perfis ao cargo" (5.6) |
| Convites pendentes | Reenviando; `USER_INVALID_STATE` |
| Autocadastro | Acesso às fotos do aparelho negado (8.2) |
| Lista | Opções de "Ordenar" e a direção ao trocar de critério (4.3) |
| Detalhe | Usuário sem vínculo oficial |
| Transferência | Formulário com vínculo atual e novo vínculo; campos travados pelo escopo; destino igual ao atual; mensagens de validação; perfis do novo cargo (carregando, sugestão marcada, cargo sem perfis, nenhum perfil marcado com e sem o `admin`, falha ao carregar); confirmação com e sem troca de cargo; transferindo; transferência concluída; sem permissão; colaborador já no vínculo; situação que não permite a transferência; usuário inativo; usuário sem vínculo oficial; indisponibilidade; falha de conexão; carregando e erro das opções; descartar alterações |

### 14.2 Divergências entre frames e fontes

| Frame | Divergência | Fonte |
| --- | --- | --- |
| USR 05, USR 05.1 e USR 07.2 | Desenham a edição dos dados de outro usuário, que não entra no MVP | DOC-072 |
| USR 15.01 | Não mostra o botão "Convites pendentes", abaixo da busca | DEC-105 q3 |
| USR 15.03 | O card do usuário inativo mostra cargo, setor e propriedade, que o contrato não devolve | `RN-USER-82` e `listUsers` |
| USR 15.08 | "Limpar (2)" conta as duas datas; os USR 15.07 e 15.09 contam o período como um filtro | Seção 9 |
| USR 15.17 a 15.35 e 15.06 a 15.08 | Ícone de calendário nos campos de data, sem seletor de data no aplicativo | [Plano da SPEC-015](../../../specs/015-usuarios-lista-convite-e-detalhe/plan.md) |
| USR 15.20, 15.26, 15.27, 15.50, 15.56 e 15.57 | Nome da propriedade e do setor com artigo ("no Hotel Batel", "da Recepção") | DEC-078 q1 |
| USR 15.47, 15.49 e 15.51 | Textos com gênero ("ela sairá das listas", "foi inativada", "continua ativa") | DEC-105 q4 |
| PROP 10, PROP 09.1 e PROP 09.2 | Transferem vários colaboradores de uma vez, a partir da tela da propriedade, só para outra propriedade, mantendo cargo e setor ("Todos os selecionados vão para ela e mantêm o cargo e o setor atuais."). O contrato transfere um usuário por vez, com propriedade, setor e cargo obrigatórios, e esta especificação põe a ação no detalhe do usuário. A Especificação de UX/UI de Estrutura Organizacional mantém pendente se a tela da propriedade oferece a transferência | `transferUser` no contrato de Usuários e FEAT-USER-005 |

## 15. Componentes do Design System

Os componentes abaixo são citados pelo nome do [Design System do SURA](../design-system/design-system-do-sura.md), conforme o papel de cada um; valores visuais permanecem no Figma e no Design System.

| Uso | Componente |
| --- | --- |
| Cabeçalho do aplicativo nas telas autenticadas | Navbar: Top |
| Campos de e-mail, nome, CPF, CEP e motivo | Input |
| Propriedade, setor, cargo e filtros | Dropdown |
| Perfis do novo cargo, na transferência | Checkbox |
| Ações da tela | Button |
| Cards de usuário e de convite | Card |
| Situação do usuário, selos e opções de status | Badge & Chip |
| Iniciais do usuário | Avatar |
| "Mostrar mais" das listas, no lugar da paginação (4.3) | **PENDENTE**: `Pagination` deixa de ser usado, e o componente do botão não está definido |
| Etapas do autocadastro | Stepper |
| Confirmações e resultados | Pop-Up |
| Avisos e erros | Alert |
| Carregando | Loader |

> **PENDENTE:** as camadas dos frames de Usuários usam nomes locais, como "Seletor" e "status-badge", e não indicam as instâncias do Design System. Confirmar com UX/UI o componente de cada uso.

## 16. Pendências

> **PENDENTE:** registrar para desenho os frames da seção 14.1 e ajustar os frames da seção 14.2 antes da aprovação desta especificação.

> **PENDENTE:** definir o que a ação **Voltar** faz na tela de nova senha e a Task de frontend da tela de nova senha.


> **PENDENTE:** definir se outros colaboradores com `users.invitations.create` no mesmo escopo veem, reenviam e cancelam os convites de quem convidou (FEAT-USER-012).

> **PENDENTE:** definir a resposta do detalhe com Estrutura Organizacional indisponível.

> **PENDENTE:** na transferência (seção 12), definir como o aplicativo conhece as travas do ADR-030 para um usuário específico, o escopo da permissão e a árvore de cargos que limitam o destino, e o comportamento sem `users.roles.read` quando o cargo muda.

> **PENDENTE:** a TASK-UX-019 pede os textos novos "no documento de mensagens de Usuários", mas esse documento não existe: as mensagens de Usuários ficam nesta especificação, e a pasta de conteúdo e mensagens só tem os e-mails do convite e as mensagens de senha, de Estrutura Organizacional e de Vínculos. Os textos da transferência ficam na seção 12, como os das seções 5 a 11, por decisão de Bianca Volpato em 2026-10-23. Cabe a Produto decidir se é criado um documento de mensagens de Usuários.

> **Resolvido:** a pendência da DOC-072 sobre a reativação foi encerrada. O [ADR-056 — Reativação de usuário](../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md) define como o usuário volta e quem reativa; a lista restritiva ainda não existe e não impede a reativação no MVP; e a [SPEC-016 — Edição e reativação de usuário](../../../specs/016-edicao-e-reativacao-de-usuario/spec.md) traz as telas e os textos (USR 16.04 a 16.16). Os frames dos pontos de entrada (USR 15.30 e 15.38) e os da reativação foram conferidos com a tela em 2026-12-15, sem bloqueio; as divergências de texto dos USR 16.04 a 16.16 seguem como pedido à UX/UI no [PR #195](https://github.com/SURA-Team/SURA/pull/195). Continuam a depender de ajuste no Figma os frames listados na seção 14.2 por causa da DOC-072.

## Referências

- [TASK-UX-012 — Especificar as telas de Usuários do MVP](../../09-tasks/ux-ui/task-ux-012-especificar-telas-de-usuarios.md);
- [TASK-USER-008 — Implementar as telas de usuários](../../09-tasks/frontend/task-user-008-telas-de-usuarios.md);
- [TASK-UX-019 — Especificar a transferência de usuário](../../09-tasks/ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md) e [TASK-USER-018 — Transferir usuário no aplicativo](../../09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md);
- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md);
- FEAT-USER-004, FEAT-USER-005, FEAT-USER-006, FEAT-USER-008, FEAT-USER-012 e FEAT-USER-013, citadas na seção 1;
- [Fluxo do Usuário — Convite e Primeiro Acesso](../userflows/fluxo-de-convite-e-primeiro-acesso.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml);
- [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md), origem da seção 4.3;
- [Referências do Figma](../figma/referencias-do-figma.md) e [Inventário de wireframes](../figma/inventario-de-wireframes.md).
