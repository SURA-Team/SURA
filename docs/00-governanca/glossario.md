---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Glossário do SURA

Este glossário reúne os termos cuja confusão já produziu decisão arquitetural. Ele **não cria definições**: cada termo aponta para o documento que o define, e é esse documento que vale como fonte. Em caso de divergência, prevalece a fonte.

Origem: [TASK-DOC-023 — Criar o glossário do vault](../09-tasks/documentacao/task-doc-023-criar-glossario-do-vault.md).

## Como ler

Cada termo traz:

- **Termo nos contratos:** como o termo aparece nos contratos públicos. Os nomes foram conferidos no [Contrato OpenAPI de Autenticação e Acessos](../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) e no [Contrato OpenAPI de Estrutura Organizacional](../04-contratos/openapi/estrutura-organizacional.openapi.yaml), que estão **em revisão**;
- **Definição:** o que a fonte diz, sem acréscimos;
- **Fonte:** o documento que define o termo e a situação dele.

Fontes com `status: em-revisao` estão marcadas como **fonte em revisão**: o termo pode ser consultado, mas a definição ainda não foi validada.

## Papel de autorização e cargo

Os dois conceitos têm **donos diferentes**: o papel de autorização pertence ao Serviço de Usuários, no braço de Perfis e Permissões, e o cargo pertence a Estrutura Organizacional, conforme o [ADR-007 — Modelo de autorização](../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md). Os dois aparecem juntos no cadastro do usuário. Antes do [ADR-020 — Catálogo de cargos em rota própria](../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), o termo `role` designava os dois, e desfazer a colisão exigiu renomear quatro elementos do contrato público. Por isso a distinção abaixo vale em todo o SURA: **`role` é sempre papel de autorização; cargo é sempre `jobTitle`**.

| Aspecto | Papel de autorização | Cargo |
| --- | --- | --- |
| Termo nos contratos | `role`; a lista `roles` no objeto `User` e no access token | `jobTitle`; `jobTitles`, `jobTitleIds`, `jobTitlesCount` e a rota `GET /job-titles` |
| O que é | Papel de autorização | Cargo organizacional |
| Dono | Usuários, no braço de Perfis e Permissões | Estrutura Organizacional |
| Fonte | [ADR-013 — Identidade e papéis na autenticação](../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e ADR-007 | ADR-020 |

### Papel de autorização

- **Termo nos contratos:** `role`, usado na lista `roles`.
- **Definição:** papel de autorização do usuário, isto é, o código de um perfil de acesso. `roles` traz os códigos dos perfis do usuário, em lista aberta: perfis são cadastrados sem limite de quantidade, os códigos são estáveis e em minúsculas, e o perfil `admin` existe desde a instalação, sem depender de cadastro. `roles` é sempre uma lista, nunca nula e nunca vazia, porque todo usuário precisa ter ao menos um perfil válido (`RN-AUTH-12`). `roles` viaja no access token, e uma mudança de papel passa a valer na renovação seguinte do token, em até 15 minutos. O cliente não trata um código desconhecido como erro.
- **Fonte:** ADR-013, seções "Objeto do usuário autenticado", "Vocabulário de papéis" e "Origem de `roles`"; ADR-007, seções "Propriedade dos dados" e "Perfis cadastráveis".

### Cargo

- **Termo nos contratos:** `jobTitle`; no contrato, `jobTitles` para os cargos resolvidos do setor, `jobTitleIds` para a lista de cargos do setor em `PUT /sectors/{id}/job-titles` (o cadastro do setor não aceita cargos, por decisão de 2026-10-09 registrada na [TASK-DOC-043](../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md)), `jobTitlesCount` para a contagem na propriedade e `GET /job-titles` para o catálogo.
- **Definição:** cargo organizacional. O catálogo de cargos pertence a Estrutura Organizacional e tem rota própria, com filtro opcional `sectorType`; a leitura exige a permissão `structures.jobTitles.read`. O módulo expõe o ciclo completo: consultar, cadastrar, editar, ativar, inativar e excluir cargo.
- **Definição complementar (fonte em revisão):** um cargo representa a função ocupada pelo usuário dentro de um setor. Ele é cadastrado no catálogo de cargos, sem setor, e pode constar da lista de cargos de vários setores (`RN-ORG-201`); não concede permissões, não define por si só o acesso ao sistema e não determina, isoladamente, posição hierárquica. Cargo e perfil de acesso são conceitos independentes.
- **Fonte:** ADR-020, seção "Rota própria e vocabulário"; definição complementar na [seção 4.3 das Regras de negócio de Estrutura Organizacional](../03-modulos/estrutura-organizacional/regras-de-negocio.md#43-cargo), **fonte em revisão**.

## Permissão e escopo

### Permissão

- **Termo nos contratos:** `permissions`, na rota `GET /auth/me/permissions`, que devolve objetos com `code` e `scope` opcional.
- **Definição:** uma permissão é irrestrita ou condicional a um escopo. Cada serviço declara em código as próprias permissões e as registra no Serviço de Usuários na implantação; o braço de Perfis e Permissões apenas as vincula a perfis, definindo o escopo de cada vínculo, e não cria permissões. A Auth API consulta o Serviço de Usuários, mantém o resultado em cache e o expõe ao restante do SURA; os serviços de domínio consultam a Auth API, nunca o Serviço de Usuários diretamente. Permissões **não** vão no access token: como podem depender do recurso acessado, são resolvidas a cada requisição. Uma mudança de permissão vale na requisição seguinte, por invalidação imediata do cache. Quando a permissão não pode ser resolvida, a operação é impedida com HTTP 503, em modo *fail closed*.
- **Fonte:** ADR-007, seções "Propriedade dos dados", "Registro das permissões", "Resolução em tempo de requisição", "Dados no access token", "Indisponibilidade" e "Invalidação".

### Escopo

- **Termo nos contratos:** `scope`.
- **Definição:** escopo a que uma permissão condicional está sujeita, definido no vínculo entre perfil e permissão. O vocabulário é uma enumeração fechada de cinco valores; acrescentar um valor exige alteração de contrato e novo ADR.

| Valor             | Significado                          |
| ----------------- | ------------------------------------ |
| `self`            | Apenas o próprio usuário             |
| `team`            | A equipe do usuário                  |
| `sector`          | O setor do usuário                   |
| `property`        | A propriedade do usuário             |
| `managementChain` | A cadeia de gestão abaixo do usuário |

Estrutura Organizacional, dona da hierarquia, é quem resolve quais registros pertencem à cadeia de gestão de um usuário.

- **Fonte:** ADR-007, seção "Escopo das permissões condicionais".

## Sessão e tokens

Os três termos estão definidos no [ADR-005 — Ciclo de vida dos tokens e sessões](../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

| Elemento | Validade |
| --- | --- |
| Access token | 15 minutos |
| Inatividade da sessão | 30 minutos |
| Teto absoluto da sessão | 12 horas |
| Refresh token | 7 dias |

### Sessão

- **Termo nos contratos:** `sessionId`, também presente como claim do access token.
- **Definição:** a sessão é **deslizante**, renovada pelo uso e não por confirmação do usuário. Cada requisição autenticada bem-sucedida renova a janela de inatividade de 30 minutos; 30 minutos sem nenhuma requisição encerram a sessão; independentemente da atividade, a sessão termina 12 horas após sua criação. Não existe confirmação de atividade, operação de ping nem aviso de expiração emitido pelo backend. A revogação pode ser feita por sessão, por dispositivo ou por usuário, e a inativação do usuário revoga imediatamente todas as sessões e refresh tokens.
- **Fonte:** ADR-005, seções "Validades", "Sessão deslizante" e "Mudança durante a sessão".

### Access token

- **Termo nos contratos:** `accessToken`.
- **Definição:** JWT assinado em RS256, com validade de 15 minutos. Somente a Auth API detém a chave privada; qualquer serviço verifica o token com a chave pública. Carrega as claims `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud`, e **não** carrega permissões.
- **Fonte:** ADR-005, seções "Assinatura e chaves" e "Access token".

### Refresh token

- **Termo nos contratos:** `refreshToken`.
- **Definição:** valor opaco, gerado por gerador criptograficamente seguro, com validade de 7 dias e vinculado a usuário, sessão e dispositivo. Somente o hash é persistido; o valor bruto nunca é gravado. É rotacionado a cada renovação bem-sucedida, e o uso de um token já substituído é tratado como suspeita de comprometimento, com a revogação da cadeia de tokens da sessão. Na renovação, uma sessão ativa recebe novo access token e tem a janela de inatividade renovada; uma sessão encerrada por inatividade ou pelo teto dá lugar a uma nova sessão.
- **Fonte:** ADR-005, seções "Refresh token e dispositivo" e "Renovação".

## Propriedade, setor e presença

O [ADR-017 — Presença multivalorada e vínculo atômico de setores](../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) define a presença e o vínculo entre setor e propriedade, mas não define propriedade nem setor. Essas duas definições vêm das Regras de negócio de Estrutura Organizacional, que são **fonte em revisão**.

### Propriedade

- **Termo nos contratos:** `Property`, nas rotas `/properties`.
- **Definição (fonte em revisão):** uma propriedade representa uma unidade física ou operacional da Rede Andrade. Pode representar hotel, sede administrativa, futuras sedes ou outras unidades operacionais que venham a existir. Não existe hierarquia de importância entre propriedades.
- **Fonte:** [seção 4.1 das Regras de negócio de Estrutura Organizacional](../03-modulos/estrutura-organizacional/regras-de-negocio.md#41-propriedade), **fonte em revisão**.

### Setor

- **Termo nos contratos:** `Sector`; `sectorIds` para os setores vinculados a uma propriedade.
- **Definição (fonte em revisão):** um setor é um cadastro global da organização. O setor não pertence diretamente a uma propriedade; sua disponibilidade em uma unidade é representada por um vínculo Setor × Propriedade.
- **Vínculo com a propriedade:** `PUT /properties/{id}/sectors` substitui a lista completa de `sectorIds` da propriedade em uma única operação, sem aplicação parcial.
- **Fonte:** [seção 4.2 das Regras de negócio de Estrutura Organizacional](../03-modulos/estrutura-organizacional/regras-de-negocio.md#42-setor), **fonte em revisão**; vínculo no ADR-017, seção "Substituição atômica dos vínculos".

### Presença

- **Termo nos contratos:** `presence`, como `sector.presence`.
- **Definição:** lista somente leitura, sempre calculada a partir dos tipos das propriedades vinculadas ao setor. Removido o último vínculo com propriedades de um tipo, esse tipo sai da lista; um setor sem vínculo algum tem lista vazia, e isso é estado válido. A presença não é armazenada de forma independente, de modo que não pode divergir dos vínculos.
- **Fonte:** ADR-017, seção "Presença derivada".

## Mock de cliente e mock de dependência

O SURA usa dois termos distintos para "mock", porque são coisas diferentes. Os dois estão definidos no [ADR-021 — Mocks de dependências entre serviços](../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), que trata apenas do mock de dependência.

| Termo | O que é |
| --- | --- |
| Mock de cliente | Backend simulado consumido pelo aplicativo, construído a partir das telas |
| Mock de dependência | Serviço dependente simulado, consumido por outro serviço |

### Mock de cliente

- **Termo nos contratos:** não se aplica; é termo de engenharia e não aparece nos contratos.
- **Definição:** backend simulado consumido pelo aplicativo, construído a partir das telas.
- **Fonte:** ADR-021, seção "Vocabulário".

### Mock de dependência

- **Termo nos contratos:** não se aplica; é termo de engenharia e não aparece nos contratos.
- **Definição:** serviço dependente simulado, consumido por outro serviço. É gerado a partir do contrato OpenAPI do serviço dependente e servido pelo Prism, nunca escrito à mão, e é exclusivo dos ambientes de desenvolvimento: não alcança homologação nem produção. Um mock não satisfaz critério de aceite sozinho.
- **Fonte:** ADR-021, seções "Vocabulário", "Forma" e "Limites de uso".

## Pendências

> **PENDENTE:** a TASK-DOC-023 pede que o glossário seja citado no Mapa das áreas e tenha rodapé para o mapa de Governança. A [seção 5.2 das Convenções do vault Obsidian](convencoes-do-vault-obsidian.md#52-navegação-por-área-e-por-módulo) descontinuou os mapas de área e de módulo e proíbe criar ou restaurar esses rodapés e links. Por isso, este glossário não tem rodapé de área nem foi registrado em mapa. Responsável pela decisão: quem aprovou a Task, Eduardo Kipper.

> **PENDENTE:** as definições de propriedade, de setor e a definição complementar de cargo vêm das Regras de negócio de Estrutura Organizacional, em revisão. Quando esse documento for aprovado, reconferir as definições e retirar a marcação de fonte em revisão.

## Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [ADR-007 — Modelo de autorização](../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-013 — Identidade e papéis na autenticação](../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [ADR-020 — Catálogo de cargos em rota própria](../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [ADR-021 — Mocks de dependências entre serviços](../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md)
- [Regras de negócio de Estrutura Organizacional](../03-modulos/estrutura-organizacional/regras-de-negocio.md), em revisão
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
