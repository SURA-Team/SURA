---
tipo: adr
status: aprovado
identificador: ADR-007
decisao: aceito
modulo:
  - autenticacao-e-acessos
  - usuarios
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-007 — Modelo de autorização

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-02 |
| Decisores | Tech Lead |
| Revisão | Substitui a versão aceita em 2026-09-23 quanto à propriedade de perfil e permissão. Em 2026-11-24, acrescenta a seção "Avaliação do escopo nas operações" (SPEC-020), completada em 2026-11-25 pela decisão DEC-016 do Suricato. Em 2026-12-04, o [ADR-045 — Perfil restrito e Solicitações no Chat](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md) abre uma exceção à resolução em tempo de requisição, para o Chat ler as permissões `chat.*` de outros colaboradores |

## Contexto

A fonte legada usava de forma sobreposta os conceitos de perfil, permissão, cargo e hierarquia organizacional. A [seção 5.3 do HLD geral do SURA](../hld/hld-geral-sura.md#53-microsserviços) atribuía ao módulo de Autenticação e Acessos o controle de perfis e permissões; o HLD legado do módulo colocava essa gestão fora da Autenticação, com espelhamento na Auth API.

A [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) distingue permissão irrestrita (`P`) de permissão condicional (`C`), esta dependente de "próprio usuário, equipe, setor, propriedade, cadeia de gestão", e trata hierarquia como área própria.

A versão de 2026-09-23 deste ADR tornou Estrutura Organizacional proprietária de papel, permissão e vínculos de acesso, porque o escopo condicional depende de setor, propriedade e cadeia de gestão. Em 2026-10-02, o Tech Lead revisou essa decisão a partir do levantamento de funcionalidades da [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md):

- perfis de acesso são cadastráveis, sem quantidade limitada, e não têm relação com a estrutura organizacional;
- a gestão de perfis é um braço do módulo de Usuários, responsável apenas pelo perfil e pelos vínculos do perfil;
- cada módulo cria no sistema as próprias permissões, que são apenas vinculadas aos perfis.

O [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md) já coloca o Serviço de Usuários no caminho do login e da renovação, como fonte do e-mail e da situação do usuário.

## Decisão

### Propriedade dos dados

**O Serviço de Usuários, por meio do braço de Perfis e Permissões, é proprietário de:**

- perfil de acesso (`role`);
- vínculo entre perfil e permissão, com o escopo de cada permissão concedida;
- vínculo entre usuário e perfil.

**Cada serviço de domínio é proprietário da definição das próprias permissões.** O braço de Perfis e Permissões não cria permissões: ele vincula a perfis as permissões que os serviços registraram.

Estrutura Organizacional mantém cargos, setores, propriedades, vínculos organizacionais e hierarquia, e não é proprietária de perfil nem de permissão.

A Auth API **não** é proprietária desses dados. Ela os consulta no Serviço de Usuários e os expõe ao restante do SURA.

### Perfis cadastráveis

- Não há limite de quantidade de perfis. Novos perfis são cadastrados pela interface do braço de Perfis e Permissões;
- o perfil `admin` existe desde a instalação do Serviço de Usuários, sem depender de cadastro;
- o vocabulário de códigos de perfil e a forma como eles chegam ao token estão no [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md).

### Registro das permissões

- Cada serviço declara em código o catálogo das próprias permissões;
- na implantação, o serviço registra esse catálogo no Serviço de Usuários;
- pela interface, o administrador apenas vincula permissões registradas a perfis e define o escopo de cada vínculo. Não há cadastro manual de código de permissão;
- uma permissão nova só pode ser concedida depois da implantação do serviço que a declara.

O formato do código e a operação de registro pertencem ao contrato do Serviço de Usuários.

### Resolução em tempo de requisição

- A Auth API consulta o Serviço de Usuários e mantém o resultado em cache no Redis, conforme o [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- os serviços de domínio consultam a **Auth API**, nunca o Serviço de Usuários diretamente, para resolver autorização. A única exceção é a do [ADR-045](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md): o Chat lê no diretório interno do Serviço de Usuários as permissões `chat.*` de **outros** colaboradores, para aplicar a regra do perfil restrito; as de quem faz a requisição continuam vindo da Auth API;
- o Serviço de Usuários não recebe a carga de autorização de todas as requisições do sistema, e existe um único ponto de cache e de invalidação;
- cada serviço continua validando a autorização da operação que executa, como exige a [seção 7 do HLD geral do SURA](../hld/hld-geral-sura.md#7-segurança-e-lgpd). A validação do JWT na entrada não substitui essa verificação.

### Dados no access token

O access token carrega apenas `roles`, conforme o [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), com os códigos dos perfis do usuário, conforme o ADR-013. Permissões **não** vão no token: como podem ser condicionais a escopo, e o escopo depende do recurso acessado, elas não cabem em claim estática.

### Escopo das permissões condicionais

Uma permissão é irrestrita ou condicional a um escopo, definido no vínculo entre perfil e permissão. O vocabulário de escopo é uma enumeração fechada de cinco valores, derivada da matriz de permissões:

| Valor | Significado |
|---|---|
| `self` | Apenas o próprio usuário |
| `team` | A equipe do usuário |
| `sector` | O setor do usuário |
| `property` | A propriedade do usuário |
| `managementChain` | A cadeia de gestão abaixo do usuário |

A hierarquia e a cadeia de gestão participam da avaliação por meio de `managementChain`: é Estrutura Organizacional, dona da hierarquia, quem resolve quais registros pertencem à cadeia de um usuário.

Acrescentar um valor ao vocabulário exige alteração de contrato e novo ADR.

### Avaliação do escopo nas operações

Revisão de 2026-11-24, por decisões de Eduardo Kipper na [SPEC-020 — Escopo das permissões no backend e no aplicativo](../../../specs/020-escopo-de-permissoes/spec.md) e na decisão DOC-075 do Suricato, completada em 2026-11-25 pela decisão DEC-016 (q1 a q6), também de Eduardo Kipper, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):

- **Quem avalia:** cada serviço avalia o escopo da permissão exigida pela operação que executa, olhando o recurso acessado (DOC-075, q1). Se algum perfil concede a permissão sem escopo, ela vale sem escopo;
- **Alcance:** vem do vínculo oficial de quem faz a requisição, que pertence ao Serviço de Usuários ([ADR-016](ADR-016-mutacoes-colaboradores-servico-usuarios.md)). `property` alcança a propriedade do vínculo; `sector`, o par propriedade e setor do vínculo, porque o mesmo setor existe em várias propriedades ([ADR-017](ADR-017-presenca-e-vinculo-setores.md));
- **Como os outros serviços obtêm o vínculo:** pela operação interna `getUserOfficialLink` do contrato de Usuários, chamada só quando a permissão foi concedida apenas com escopo, sem cache, com o token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md). Se ela falhar, a operação responde HTTP 503, como na seção "Indisponibilidade";
- **Sem vínculo oficial:** quem tem a permissão só com escopo recebe HTTP 403 com `FORBIDDEN`, e não uma lista vazia. Pelo mesmo motivo, quem tem `structures.properties.manage` só com escopo e não tem vínculo não é candidato a responsável em nenhuma propriedade, e o responsável de uma propriedade nova precisa ter a permissão sem escopo;
- **Candidato a responsável:** a consulta de candidatos recebe a propriedade (`propertyId`) quando ela já existe. A concessão de `structures.properties.manage` só com escopo `property` conta apenas quando essa propriedade é a do vínculo oficial do candidato; sem a propriedade, só contam as concessões sem escopo (DEC-016, q4). Quem tem `structures.properties.read` só com escopo e tem vínculo pode consultar os candidatos sem informar a propriedade, como no cadastro de uma propriedade nova, e recebe só os candidatos com a permissão sem escopo. As opções do formulário de propriedade, que não apontam para nenhuma propriedade, são permitidas com vínculo e recusadas com HTTP 403 sem vínculo (DEC-016, q5);
- **Usuário inativo:** a inativação encerra o vínculo oficial, então o inativo fica fora do alcance de qualquer escopo e só é consultado por quem tem a permissão sem escopo;
- **Fora do alcance:** o recurso fora do alcance responde HTTP 403 com `FORBIDDEN` ([ADR-019](ADR-019-respostas-autorizacao.md)). Para quem tem a permissão só com escopo, o identificador inexistente também responde HTTP 403, para a resposta não revelar se o recurso existe; quem tem a permissão sem escopo continua recebendo HTTP 404 (DEC-016, q1);
- **Listagens:** trazem só o que está no alcance, com o total coerente com os itens, porque o alcance é uma condição da consulta, igual na página e no total. O filtro que aponta para fora do alcance, como outra propriedade ou a situação inativa, devolve a lista vazia, e não HTTP 403; o 403 fica para quem não tem vínculo oficial (DEC-016, q2);
- **Contagem de várias propriedades:** quando uma consulta pede várias propriedades e alguma está fora do alcance, o pedido inteiro é recusado com HTTP 403, sem contagem parcial. O serviço que repassa essa recusa a devolve como HTTP 403, com a permissão exigida que recebeu, e não como indisponibilidade. Por isso, as operações que somam várias propriedades, como a substituição dos setores de um tipo de propriedade, exigem `users.links.read` sem escopo (DEC-016, q3);
- **Registro sem propriedade:** o histórico do setor e o do cargo não pertencem a uma só propriedade, então `structures.history.read` com escopo `property` não dá acesso a eles; só a concessão sem escopo dá;
- **Aplicativo:** recebe `code` e `scope` em `GET /auth/me/permissions` e não oferece a ação que a pessoa não pode fazer: o botão some (DOC-075, q2). O servidor continua decidindo, e a recusa dele mostra o aviso de sem permissão. Se o aplicativo não consegue ler as permissões, nenhuma ação protegida aparece; se não consegue ler o vínculo oficial da própria pessoa, as concessões com escopo não valem para nenhuma ação, as concessões sem escopo continuam valendo, e a tela mostra o estado de erro (DEC-016, q6).

Os escopos aceitos por cada permissão ficam no catálogo do serviço que a declara, nas matrizes de permissões e nos contratos. Nenhuma permissão aceita hoje `self`, `team` ou `managementChain`; a regra deles será definida quando alguma permissão os aceitar.

### Indisponibilidade

Quando a permissão não puder ser resolvida — falha do Serviço de Usuários, do Redis ou da própria consulta —, a operação é impedida com HTTP 503, em modo *fail closed*, com o código `SERVICE_UNAVAILABLE` do ADR-025.

### Invalidação

- Mudança nas permissões ou nos escopos de um perfil invalida imediatamente o cache de autorização de todos os usuários vinculados a esse perfil;
- mudança no vínculo entre usuário e perfil invalida imediatamente o cache do usuário afetado;
- permissões passam a valer na requisição seguinte; papéis, por viverem no token, valem na renovação, conforme o ADR-005.

## Consequências

- A [seção 5.3 do HLD geral do SURA](../hld/hld-geral-sura.md#53-microsserviços) continua incorreta ao atribuir perfis e permissões à Autenticação. A correção prevista na [TASK-DOC-019](../../09-tasks/documentacao/task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md) passa a apontar o Serviço de Usuários como proprietário;
- o Serviço de Usuários passa a ser dependência de segurança do SURA inteiro, além de estar no caminho do login pelo ADR-025. Sua disponibilidade e seu monitoramento precisam ser compatíveis com essa posição;
- Estrutura Organizacional sai do caminho do login, mas continua necessária para resolver `managementChain`;
- o modo *fail closed* significa que uma indisponibilidade do Serviço de Usuários interrompe operações autorizadas em todo o sistema — é a escolha deliberada de negar em vez de arriscar autorizar indevidamente;
- a estratégia de invalidação do cache precisa alcançar todos os usuários de um perfil alterado, não apenas o usuário editado;
- todo serviço que protege operações precisa declarar e registrar o próprio catálogo de permissões antes que elas possam ser concedidas;
- `GET /auth/me/permissions` devolve objetos com `code` e `scope` opcional, conforme o [ADR-019](ADR-019-respostas-autorizacao.md), e o aplicativo pode antecipar restrições sem esperar um HTTP 403;
- com a avaliação do escopo, os serviços que não são donos do vínculo oficial passam a depender do Serviço de Usuários também para resolver o alcance de quem tem permissão só com escopo. Quem tem a permissão sem escopo, como o `admin`, não gera essa consulta;
- o termo `role` fica reservado ao perfil de autorização em todo o SURA; cargo organizacional usa `jobTitle`, conforme o [ADR-020](ADR-020-catalogo-cargos-rota-propria.md). Os dois conceitos passam a ter donos diferentes: perfil no Serviço de Usuários, cargo em Estrutura Organizacional;
- as entregas que atribuíam a Estrutura Organizacional a exposição de papéis e permissões à Auth API, a [TASK-ORG-007](../../09-tasks/backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md) e a [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), precisam ser revistas.

## Alternativas consideradas

- **Estrutura Organizacional como proprietária:** decisão da versão de 2026-09-23, substituída porque perfis passaram a ser cadastráveis e independentes da estrutura. Só a resolução de `managementChain` depende da hierarquia, e ela permanece em Estrutura Organizacional;
- **Autenticação e Acessos como proprietária:** rejeitada porque o ADR-025 limita a Auth API à credencial e às sessões, e os dados cadastrais de acesso ficariam fora do módulo de Usuários;
- **Módulo próprio de Perfis e Permissões, em serviço separado:** rejeitada por criar serviço, banco e implantação próprios para um dado que é atributo do usuário, quando a Auth API já consulta o Serviço de Usuários pelo ADR-025;
- **Módulo próprio com espelhamento no banco da Auth API:** sugestão da fonte legada, rejeitada por exigir sincronização e invalidação corretas entre dois bancos, contra a propriedade de dados do [ADR-001](ADR-001-persistencia-por-microsservico.md);
- **Permissões cadastradas pela interface:** rejeitada porque uma permissão só protege algo se o serviço verificar o código dela. Um código criado pela tela, sem serviço que o verifique, não tem efeito;
- **Cada serviço consultando o Serviço de Usuários diretamente:** rejeitada por concentrar carga nesse serviço e obrigar cada módulo a manter cache e invalidação próprios;
- **Gateway de API resolvendo e injetando permissões:** rejeitada por contrariar a exigência de que cada serviço valide a autorização da própria operação;
- **Permissões dentro do access token:** rejeitada por incompatibilidade com escopo condicional e por expor o vocabulário de permissões em token de longa circulação;
- **`scope` como texto livre:** rejeitada por não oferecer vocabulário estável entre módulos, que foi o problema de origem do ADR-020;
- **Sem `scope` no contrato:** rejeitada por devolver ao aplicativo apenas códigos, fazendo-o descobrir restrição somente ao receber HTTP 403;
- **Vínculo oficial nas permissões da Auth API:** rejeitada em 2026-11-24 porque a Auth API passaria a depender do vínculo e a invalidar o cache a cada transferência. Também foi rejeitado ampliar `getUserIdentity`, que misturaria dois propósitos numa operação;
- **Lista vazia para quem não tem vínculo oficial:** rejeitada em 2026-11-24 porque esconde um perfil com escopo concedido a quem não tem vínculo e passa a impressão de que não há registros;
- **Inativo alcançado pelo último vínculo:** rejeitada em 2026-11-24 porque obriga a consulta e a listagem a ler o histórico de vínculos. Quem precisa ver os inativos recebe a permissão sem escopo.

## Critérios de revisão

Reavaliar se a carga de autorização sobre o Serviço de Usuários exigir separação do braço de Perfis e Permissões em serviço próprio, se o modo *fail closed* mostrar-se incompatível com a disponibilidade esperada, ou se surgir necessidade de escopo fora dos cinco valores definidos.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3 e 7;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-09` e `RF-AUTH-21`;
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md);
- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md).
