---
tipo: adr
status: aprovado
identificador: ADR-030
decisao: aceito
modulo:
  - usuarios
  - autenticacao-e-acessos
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-08 |
| Decisores | Tech Lead |
| Revisão | Revisa o [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md) quanto à origem do vínculo entre usuário e perfil. Revisto em 2026-10-09, antes do merge, com os perfis do cargo como modelo inicial, as travas da transferência e da inativação, o mínimo de dois administradores e a árvore de cargos mantida em Vínculos. Revisão de 2026-10-22: o registro de catálogo que inclui permissões passa a invalidar o cache de autorização dos usuários com o `admin`, por decisão do Tech Lead, a partir do teste da [TASK-USER-014](../../09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) e da [TASK-ARQ-006](../../09-tasks/backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md). Revisão de 2026-11-05: os cargos inferiores ativos deixam de impedir a inativação e a exclusão do cargo e herdam o cargo superior dele, por decisão do Tech Lead, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Revisão de 2026-12-09: o `admin` deixa de receber as permissões que o catálogo marca como fora do acesso implícito, começando por `files.folders.readAll`, e não acessa o conteúdo das pastas de Arquivos, conforme o [ADR-054 — Modelo de acesso às pastas de Arquivos](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) |

## Contexto

O [ADR-007](ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários dono do perfil, do vínculo entre perfil e permissão e do vínculo entre usuário e perfil. Ele também afirma que os perfis "não têm relação com a estrutura organizacional". O [ADR-013](ADR-013-identidade-e-papeis-na-autenticacao.md) e a `RN-AUTH-12` exigem que todo usuário tenha ao menos um perfil, sem o qual não autentica. Só o perfil `admin` existe desde a instalação.

A [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md) definiu o cadastro por convite: o convite leva apenas e-mail, propriedade, setor, cargo e data de admissão, e não há perfis padrão além do `admin`. Com isso, o convidado entra sem perfil e não consegue fazer o primeiro acesso. A [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) registra ainda que nada define como o primeiro usuário recebe o `admin` em um ambiente novo.

Na análise da [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), em 2026-10-08, o Tech Lead decidiu que:

- o perfil continua sendo responsabilidade do Serviço de Usuários, mas é vinculado ao cargo, e quem é convidado para um cargo recebe os perfis dele;
- quem convida só convida para cargos hierarquicamente inferiores ao seu, como o gerente que convida o recepcionista, mas nunca outro gerente;
- qualquer perfil com a permissão de convite sem escopo convida para qualquer cargo, para que os convites de cargos mais altos não dependam de uma única pessoa;
- a hierarquia de cargos é definida pelo próprio sistema.

Em 2026-10-09, na definição das telas de Vínculos com Produto e UX/UI, o Tech Lead completou a decisão:

- os perfis do cargo são um modelo inicial: o convidado recebe uma cópia deles, e mudar os perfis do cargo depois não altera quem já o ocupa;
- os perfis de uma pessoa específica, como o `admin`, são alterados na tela do usuário;
- todo cargo nasce com ao menos um perfil;
- a transferência sugere os perfis do novo cargo, e ninguém transfere ou inativa quem está acima dele na árvore de cargos;
- o SURA deve ter ao menos dois administradores;
- a árvore de cargos é mantida no menu Vínculos.

Em 2026-10-22, no teste da TASK-USER-014 e da TASK-ARQ-006, o administrador só recebeu as permissões dos catálogos `users` e `files`, registrados depois do primeiro acesso, quando a entrada dele no cache de autorização foi apagada à mão. O `admin` recebe todas as permissões registradas, mas a versão anterior desta decisão só invalidava o cache quando o registro descontinuava permissão, e a entrada do cache não expira. O Tech Lead decidiu que o registro que inclui permissões invalida o cache dos usuários com o `admin`.

A hierarquia entre pessoas, formada pelos responsáveis de propriedades e setores, não serve para o convite: o convidado ainda não ocupa posição nela, e a `RN-ORG-195` (em revisão) afirma que o cargo não determina subordinação entre pessoas.

## Decisão

### Perfis do usuário

Os perfis de um usuário ficam no **vínculo entre usuário e perfil**, mantido no Serviço de Usuários. Ele é a única fonte dos perfis do usuário no login.

Os **perfis do cargo** são um modelo, também mantido no Serviço de Usuários, que preenche esse vínculo em dois momentos:

| Momento | Efeito |
|---|---|
| Convite | O convidado recebe uma cópia dos perfis do cargo do convite |
| Transferência para outro cargo | A tela sugere os perfis do novo cargo, e quem transfere confirma ou ajusta antes de concluir. Ver [Transferência e inativação](#transferência-e-inativação) |

- Mudar os perfis de um cargo vale só para convites e transferências futuros. Quem já ocupa o cargo mantém os perfis que tem;
- os perfis de uma pessoa específica são alterados na tela do usuário, conforme a [FEAT-USER-011 — Vínculo de perfil ao usuário](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md). Toda atribuição e remoção gera evento de auditoria, conforme o [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md);
- o Serviço de Usuários guarda os perfis do cargo pelo identificador do cargo, que pertence a Estrutura Organizacional, sem replicar o cargo, conforme o [ADR-001](ADR-001-persistencia-por-microsservico.md). Como os perfis do usuário estão no vínculo entre usuário e perfil, a resolução dos perfis no login não consulta Estrutura Organizacional;
- um cargo pode ter vários perfis e nunca fica sem perfil;
- o usuário nunca fica sem perfil, conforme a `RN-AUTH-12`;
- um perfil vinculado a cargo ou a usuário não pode ser excluído.

### Cadastro do cargo

O cargo é cadastrado em Estrutura Organizacional, e os perfis dele no Serviço de Usuários. A tela de cadastro exige ao menos um perfil e grava em duas etapas: cria o cargo e, em seguida, grava os perfis dele.

- Se a segunda etapa falhar, o cargo fica sem perfil. A tela avisa e oferece concluir em Vínculos → Cargos;
- enquanto o cargo não tiver perfil, o convite para ele é recusado com `JOB_TITLE_WITHOUT_ROLES`, o que garante a `RN-AUTH-12` desde o primeiro acesso;
- não há operação nova entre os serviços: cada serviço mantém a própria parte.

### Perfil `admin`

- O `admin` recebe implicitamente todas as permissões registradas, sem escopo, inclusive as registradas depois, exceto as que o catálogo marca como fora do acesso implícito, como `files.folders.readAll`, e não acessa o conteúdo das pastas de Arquivos pelo perfil ([ADR-054](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md)). As permissões dele não são editáveis;
- o `admin` não pode ser vinculado a cargo: só chega ao usuário pela tela do usuário, nunca por convite nem por transferência;
- só quem tem o `admin` atribui ou remove o `admin`, inclusive o de outro administrador.

### Mínimo de dois administradores

O SURA deve ter **ao menos dois usuários ativos com o `admin`**, para que o acesso administrativo não dependa de uma única pessoa.

- O sistema recusa a remoção do `admin` e a inativação de um usuário com o `admin` quando a operação deixaria menos de dois administradores ativos. Quem sai precisa, antes, ter o `admin` atribuído a outra pessoa;
- enquanto houver um único administrador ativo, como logo depois da instalação, todo administrador vê, a cada acesso, um aviso fixo que pede a atribuição do `admin` a outra pessoa. O uso do sistema continua normalmente;
- o sistema nunca fica sem administrador.

### Hierarquia de cargos

- Cada cargo do catálogo de Estrutura Organizacional pode ter **um único cargo superior**, formando uma árvore. Um cargo sem superior fica no topo;
- a árvore é mantida em Vínculos → Cargos, por quem tem a permissão de editar cargos. O sistema recusa um cargo superior que forme ciclo, que seja o próprio cargo ou que esteja inativo;
- "cargo inferior" significa um cargo descendente na árvore, em qualquer nível. Cargos de ramos diferentes não se comparam. Para que um cargo alcance outro de outra área, como o RH sobre a gestão dos hotéis, o segundo precisa estar abaixo do primeiro na árvore;
- os cargos inferiores ativos não impedem a inativação nem a exclusão de um cargo. Cada cargo diretamente abaixo do cargo inativado ou excluído passa a ter como cargo superior o cargo superior dele: Gerente Financeiro > Analista Financeiro > Auxiliar Financeiro, com o Analista Financeiro inativado, vira Gerente Financeiro > Auxiliar Financeiro. Decisão do Tech Lead de 2026-10-31, confirmada por ele em 2026-11-05 para a inativação e para a exclusão (TASK-DOC-066). Quando o cargo inativado ou excluído está no topo da árvore, os cargos diretamente abaixo dele passam ao topo, por decisão do Tech Lead de 2026-11-09, na revisão do PR #240.
- mudar a árvore vale para convites, transferências e inativações futuros. Ninguém perde o cargo nem os perfis que já tem;
- a árvore de cargos é distinta da hierarquia de pessoas da `RN-ORG-190` e serve apenas para as travas do convite, da transferência e da inativação. A cadeia de gestão do escopo `managementChain` continua formada pelas pessoas.

### Convite

A permissão de convite tem dois alcances, no vocabulário do ADR-007:

| Vínculo da permissão no perfil | Pode convidar para |
|---|---|
| Sem escopo (irrestrita), em qualquer perfil | Qualquer cargo, em qualquer propriedade e setor |
| Escopo `property` ou `sector` | Somente cargos inferiores ao cargo de quem convida, dentro da própria propriedade ou do próprio setor |

- Quem tem a permissão com escopo e não tem vínculo oficial não convida;
- a recusa por cargo fora do alcance é falha de autorização: HTTP 403 com `FORBIDDEN`, conforme o [ADR-019](ADR-019-respostas-autorizacao.md).

### Transferência e inativação

A transferência usa os mesmos alcances do convite para o cargo de destino. Além disso, a transferência e a inativação de um usuário têm duas travas, que valem mesmo para a permissão sem escopo:

1. **Cargo inferior:** o cargo atual do usuário transferido ou inativado precisa ser inferior ao cargo de quem executa. Quem tem o `admin` não está sujeito a esta trava. Quem não tem vínculo oficial e não tem o `admin` não transfere nem inativa;
2. **Administrador:** um usuário com o `admin` só é transferido ou inativado por quem também tem o `admin`, respeitando o [mínimo de dois administradores](#mínimo-de-dois-administradores).

Na transferência para outro cargo:

- a tela sugere os perfis do novo cargo, e quem transfere confirma ou ajusta a lista antes de concluir;
- a transferência nunca atribui nem remove o `admin`;
- a transferência para outra propriedade ou outro setor, no mesmo cargo, não sugere mudança de perfis.

A recusa por qualquer das travas é falha de autorização: HTTP 403 com `FORBIDDEN`, conforme o ADR-019.

### Escopos aceitos por permissão

O catálogo que cada serviço registra informa, para cada permissão, quais escopos ela aceita. O vínculo entre perfil e permissão só aceita um desses escopos ou nenhum. A permissão de convite, por exemplo, aceita apenas `property` e `sector`.

### Administrador inicial

O primeiro administrador é **uma pessoa**, e não uma conta compartilhada, porque a auditoria do ADR-008 precisa identificar quem fez cada ação:

1. um comando de implantação do Serviço de Usuários recebe o e-mail do administrador, configurado por ambiente, e cria o usuário na situação `invited`, com o `admin` e sem vínculo oficial;
2. a senha temporária é emitida pela Auth API como em qualquer convite, conforme o [ADR-026](ADR-026-convite-e-credencial-temporaria.md);
3. o administrador faz o mesmo primeiro acesso e o mesmo autocadastro de qualquer convidado e, portanto, tem dados pessoais;
4. ele fica sem vínculo oficial até que a estrutura exista. Depois, quem tem a permissão de transferência pode lhe dar um vínculo. O vínculo oficial passa a ser opcional apenas para usuários com o `admin`;
5. enquanto ele for o único administrador, vale o aviso do [mínimo de dois administradores](#mínimo-de-dois-administradores);
6. o comando é idempotente: se o e-mail já pertence a um usuário, ele apenas garante a atribuição do `admin`. Executá-lo de novo, com outro e-mail, é o caminho de recuperação quando nenhum administrador consegue entrar. O acesso ao comando depende de acesso à infraestrutura, e cada execução gera evento de auditoria.

Não existe conta master nem senha compartilhada.

### Invalidação do cache de autorização

O Serviço de Usuários comunica a mudança à Auth API por uma operação interna, síncrona e idempotente, no mesmo padrão da revogação de sessões do [ADR-025](ADR-025-dados-de-usuario-na-autenticacao.md):

| Mudança | Usuários afetados |
|---|---|
| Permissões ou escopos de um perfil | Usuários com o perfil |
| Perfis de um usuário, convite, transferência ou inativação | O usuário |
| Registro de catálogo que descontinua permissão | Todos |
| Registro de catálogo que inclui permissão | Usuários com o `admin` |

Mudar os perfis de um cargo não invalida o cache de ninguém, porque não altera os perfis de quem já ocupa o cargo.

Só o `admin` é afetado pela inclusão, porque é o único perfil que recebe as permissões registradas sem que alguém as vincule a ele. Nos demais perfis, uma permissão nova só passa a valer quando é vinculada ao perfil, o que já invalida o cache dos usuários com o perfil. Um registro que inclui e descontinua permissões ao mesmo tempo invalida o cache de todos, o que abrange os administradores. Repetir o mesmo catálogo não inclui nem descontinua nada e não invalida o cache de ninguém.

A mudança só é dada como concluída depois que a Auth API confirma a invalidação. Se a Auth API estiver indisponível, a operação responde HTTP 503 com `SERVICE_UNAVAILABLE`, nada é alterado e a repetição é segura. Assim, o cache nunca concede uma permissão já retirada, coerente com o modo *fail closed* do ADR-007.

Permissões passam a valer na requisição seguinte. Perfis, por estarem no token, valem na renovação, conforme o ADR-013.

### Registro do catálogo de permissões

- Na implantação, cada serviço substitui o próprio catálogo por inteiro. O registro é idempotente;
- uma permissão que deixa de constar do catálogo é descontinuada: sai dos perfis em que estava, deixa de ser resolvida e não volta a ser concedida com o mesmo código;
- uma permissão incluída no catálogo passa a valer para o `admin` na requisição seguinte ao registro, conforme a [invalidação do cache de autorização](#invalidação-do-cache-de-autorização);
- um serviço só registra códigos do próprio prefixo.

### Permissão de auditoria

A permissão de consulta e exportação da auditoria exigida pelo ADR-008 é `auth.audit.read`, declarada e registrada pela Auth API, que faz a consulta (TASK-AUTH-021). Ela segue o padrão `<serviço>.<recurso>.<ação>` e não aceita escopo. Decisão do Tech Lead em 2026-10-08.

## Consequências

- O ADR-007 deixa de valer na frase "perfis não têm relação com a estrutura organizacional". A propriedade dos dados permanece como está: perfil, vínculo entre perfil e permissão, perfis do cargo e vínculo entre usuário e perfil no Serviço de Usuários; cargo e árvore de cargos em Estrutura Organizacional;
- o convidado entra com os perfis do cargo e consegue fazer o primeiro acesso, sem revisar o ADR-013 nem a `RN-AUTH-12`;
- os convites de cargos altos não dependem do `admin`: basta que algum perfil tenha a permissão de convite sem escopo;
- ninguém, além de um administrador, transfere ou inativa quem está acima dele na árvore, e nenhum usuário sem o `admin` tira o acesso de um administrador;
- o convite, a transferência e a inativação passam a consultar Estrutura Organizacional para validar a árvore de cargos. Com Estrutura Organizacional indisponível, essas operações não são feitas, como já acontece com a validação do vínculo;
- configurar a árvore de cargos passa a ser pré-requisito para os convites com escopo e para a transferência e a inativação por quem não tem o `admin`. Sem árvore, só os administradores transferem e inativam;
- como os perfis do cargo são copiados, o mesmo cargo pode ter ocupantes com perfis diferentes. Rever os perfis de quem já ocupa um cargo é feito pessoa a pessoa;
- um cargo pode ficar sem perfil se a segunda etapa do cadastro falhar, até ser concluído em Vínculos; nesse intervalo, ele não recebe convite;
- toda mudança de perfil de usuário depende da Auth API para ser concluída;
- o registro de catálogo que inclui permissões também depende da Auth API para ser concluído: com ela indisponível, a implantação recebe `SERVICE_UNAVAILABLE`, o catálogo não muda e o registro pode ser repetido. Por isso, a Auth API precisa estar disponível quando um serviço registrar permissões novas;
- a revisão de 2026-10-22 precisa ser refletida na operação `registerPermissionCatalog` do contrato OpenAPI de Usuários e no registro do catálogo implementado no Serviço de Usuários pela [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), já concluída. A Task que fará essa implementação ainda não existe;
- o vínculo oficial deixa de ser obrigatório para quem tem o `admin`, o que afeta o schema do usuário e as listagens por vínculo;
- a herança do cargo superior não muda quem estava abaixo de cada cargo que continua na árvore: os cargos inferiores do cargo removido continuam inferiores aos cargos acima dele. Só deixam de existir as travas que dependiam do cargo removido;
- com a revisão de 2026-11-05, a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` deixa de existir no contrato de Estrutura Organizacional, e a [TASK-ORG-057](../../09-tasks/backend/task-org-057-arvore-de-cargos.md), que a implementa, precisa ser revista;
- documentos que precisam refletir esta decisão: o [contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), o de [Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), o de [Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md), a TASK-USER-004, a TASK-AUTH-018, a TASK-AUTH-021, a [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md), a [FEAT-USER-006 — Inativação de usuário](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), a [FEAT-USER-012](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), a [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md), cujas pendências sobre o último perfil e sobre quem atribui o `admin` esta decisão resolve, a [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md), a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e a `RN-ORG-195`. Os documentos da subtask 041.7 da TASK-DOC-041 — o Fluxo de convite e primeiro acesso, o Mapa do Módulo, a TASK-USER-005, a TASK-USER-008 e a TASK-UX-012 — precisam incluir a trava pelo cargo inferior e o cargo sem perfil, e a pendência do Mapa do Módulo sobre quem atribui o perfil ao convidado passa a ser resolvida por esta decisão. As telas de Vínculos são tratadas na TASK-DOC-043.

## Alternativas consideradas

Sobre a origem do perfil:

- **Perfil informado no convite:** rejeitada porque exige escolher perfis a cada convite e contraria a decisão de 2026-10-06 sobre os dados do convite;
- **Usuário sem perfil até o fim do autocadastro:** rejeitada por exigir revisar o ADR-013 e a `RN-AUTH-12`, ambos aprovados;
- **Vínculo entre cargo e perfil em Estrutura Organizacional:** rejeitada porque recoloca Estrutura Organizacional no caminho do login, que o ADR-007 retirou, e divide o perfil e as permissões entre dois serviços;
- **Perfis do cargo aplicados continuamente aos ocupantes, como na versão de 2026-10-08:** rejeitada em 2026-10-09 porque uma mudança no cargo alteraria o acesso de todos os ocupantes de uma vez e porque a transferência trocaria os perfis sem confirmação;
- **Perfis do usuário separados por origem, do cargo e individuais:** rejeitada por acrescentar um conceito à tela e ao backend sem necessidade, já que a transferência passa a pedir confirmação.

Sobre o cadastro do cargo:

- **Cadastro do cargo com perfis numa operação única, com Estrutura Organizacional chamando o Serviço de Usuários:** rejeitada por criar uma chamada nova entre os serviços para um caso que o convite já protege com `JOB_TITLE_WITHOUT_ROLES`.

Sobre as travas:

- **Perfil marcado como restrito, convidado só pelo `admin`:** rejeitada por sobrecarregar o administrador;
- **Lista de cargos convidáveis por cargo:** rejeitada pelo volume de configuração a cada cargo novo;
- **Subconjunto de permissões de quem convida ou transfere:** rejeitada por ser difícil de calcular com escopos e de explicar na tela;
- **Nível numérico no cargo:** rejeitada porque compara cargos de áreas diferentes, como o gerente de cozinha e o recepcionista;
- **Hierarquia de pessoas:** rejeitada porque o convidado ainda não está nela;
- **Vários cargos superiores por cargo:** rejeitada em 2026-10-09 por simplicidade. A árvore com um único superior atende desde que a estrutura seja montada com as áreas que precisam agir sobre outras acima delas;
- **Transferência sem nenhuma relação com os perfis:** rejeitada porque deixaria quem muda de cargo com as permissões do cargo anterior até uma revisão manual.

Sobre o cargo com cargos inferiores ativos:

- **Recusar a inativação e a exclusão, como na versão de 2026-10-09:** substituída pela herança do cargo superior, por decisão do Tech Lead de 2026-11-05 (TASK-DOC-066);
- **Herança só na inativação, com a exclusão ainda recusada:** não escolhida pelo Tech Lead em 2026-11-05 (TASK-DOC-066).

Sobre os administradores:

- **Conta master compartilhada:** rejeitada porque a auditoria não identificaria quem agiu e porque a senha não teria dono;
- **Estrutura semente criada na instalação:** rejeitada por criar propriedade, setor e cargo que podem não corresponder à empresa;
- **Bloquear o uso do sistema enquanto houver um único administrador:** rejeitada porque impediria a configuração inicial da estrutura;
- **Comando de implantação com dois administradores:** rejeitada porque o segundo administrador pode ainda não estar definido na instalação; o aviso fixo cobre o intervalo.

Sobre a invalidação:

- **Tempo de vida curto no cache, sem aviso:** rejeitada porque o ADR-007 e o [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) exigem invalidação imediata;
- **Mensageria:** rejeitada porque está fora da arquitetura inicial, conforme a [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Critérios de revisão

Reavaliar se a árvore única de cargos não representar a empresa, por exemplo se um cargo precisar de superiores diferentes em propriedades diferentes, ou se o volume de usuários afetados por uma mudança de perfil tornar a invalidação síncrona lenta demais.

## Referências

- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-026 — Convite e credencial temporária](ADR-026-convite-e-credencial-temporaria.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-190` e `RN-ORG-195` (em revisão);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md).
