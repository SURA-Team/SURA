# Guia de validação: Acesso por pastas em Arquivos

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-09

Roteiro para provar a spec de ponta a ponta no ambiente local (ADR-022). Os detalhes das operações estão no [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml) e no [modelo de dados](data-model.md); este guia não os repete.

## Pré-requisitos

- O ambiente da SPEC-001 no ar: Docker Compose (`infra/compose`) com `files-api`, `files-quarantine`, armazenamento de objetos local, `auth-api` e `users-api`.
- O gateway encaminhando `/api/v1/folders` ao `files-api`.
- `ORG_API_BASE_URL` do `files-api` apontando para o mock de Estrutura Organizacional, até a SPEC-013 e a SPEC-009 terem merge e o `org-api` implementar `getUserManagedUnits`. O mock responde pelos exemplos do contrato; para os cenários, prepare as respostas por pessoa.
- Pelo menos um perfil além do `admin` (`DEC-066` q1), com `files.files.read` e `files.files.create`, e estas pessoas:

| Pessoa | Perfil | Vínculo oficial | Responsável de |
| --- | --- | --- | --- |
| Ana | perfil comum | Sede, Financeiro | Sede, Financeiro |
| Bruno | perfil comum | Sede, Financeiro | — |
| Carla | perfil comum | Sede, Comercial | — |
| Diretoria | perfil com `files.folders.readAll` | Sede, Diretoria | — |
| Admin | `admin` | Sede, TI | — |

- Aplicativo em *development build* ou no modo mock (`apps/mobile/docs/mocks.md`) para as telas.

## Verificações automatizadas

```bash
python -m ruff check services/files-api/src services/files-api/tests
python -m pytest services/files-api
python -m pytest services/users-api
python -m pytest services/org-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
npx --yes @redocly/cli lint arquivos usuarios estrutura-organizacional
```

- Os testes de contrato conferem cada operação nova e alterada contra o contrato oficial.
- `tests/integration/test_visibility_parity.py` confere que o avaliador de domínio e o predicado SQL dão a mesma resposta para o mesmo conjunto de casos ([pesquisa, R4](research.md#r4-predicado-de-visibilidade)).

## Cenários

| # | Cenário | Como | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Criar pasta na sede (História 1) | Ana cria "Notas fiscais" na raiz | A pasta é do par Sede e Financeiro; aparece para Ana |
| 2 | Pasta sem acesso (FR-003, SC-001) | Carla lista e busca; depois abre a pasta e um arquivo dela pelo identificador | Não aparece na lista nem na busca; `getFolder` e `getFile` respondem 403 `FOLDER_ACCESS_DENIED` com `details.reason` |
| 3 | Nome repetido | Ana cria "notas FISCAIS" no mesmo nível | 409 `FOLDER_NAME_ALREADY_EXISTS` (`DEC-081` q2) |
| 4 | Concessão por setor (História 2, SC-002) | Ana concede `propertySector` Sede e Comercial; Carla lista em seguida | A pasta aparece para Carla na consulta seguinte; retirada, some na seguinte |
| 5 | Sem herança (FR-009) | Ana cria a subpasta "2026"; a pasta-mãe segue concedida a Sede e Comercial (cenário 4) | Carla vê "Notas fiscais", mas não "2026" |
| 6 | Acesso individual (História 3, SC-003) | Ana concede a Bruno, sem motivo; depois com motivo e `expiresAt` para daqui a 2 min | Sem motivo: 400. Com motivo: acessa; depois do vencimento, negado sem ação manual. Na passagem seguinte da `files-quarantine`, o vencimento aparece na auditoria |
| 7 | Concessão ao `admin` | Ana concede `role` `admin` | 400 `VALIDATION_ERROR` |
| 8 | Diretoria (História 4) | Diretoria lista e abre as pastas de Financeiro e Comercial | Acessa todas. O `admin` não recebe `files.folders.readAll` em `getUserAuthorization` |
| 9 | `admin` sem emergência (SC-005) | Admin abre a pasta | 403 `FOLDER_ACCESS_DENIED` |
| 10 | Emergência (História 5) | Admin abre a emergência com motivo; abre uma subpasta; tenta abrir outra emergência na mesma pasta; avança o relógio do teste 1 h | Acessa a pasta e a subpasta por 1 hora; a segunda abertura responde 409 `EMERGENCY_ACCESS_ALREADY_OPEN`; cada arquivo aberto vai para a auditoria; depois de 1 hora, negado, e o fim aparece na auditoria. Sem aviso aos responsáveis até a `DEC-060` |
| 11 | Acesso próprio do arquivo (FR-014) | Com a pasta concedida a Sede e Comercial, Ana muda o arquivo para `own`; depois retira do arquivo a concessão copiada e concede só a Bruno | Logo depois da troca, o arquivo tem a cópia da concessão da pasta e Carla continua abrindo (`DEC-080` q3). Depois do ajuste, Bruno abre e Carla não. Voltando para `folder`, as concessões do arquivo somem |
| 12 | Excluir pasta (História 6) | Ana exclui a pasta com a subpasta; depois a subpasta vazia | Primeiro 409 `FOLDER_NOT_EMPTY` com `hasSubfolders`; depois 204 |
| 13 | Envio na pasta (`DEC-066` q3) | Bruno envia pela pasta com acesso; Carla envia com o `folderId` dela pela API | Bruno: o arquivo nasce na pasta. Carla: 403 `FOLDER_ACCESS_DENIED`. `folderId` com outra finalidade: 400 |
| 14 | Arquivos fora de pastas | `searchFiles` com `withoutFolder=true` | Os arquivos `general` sem pasta, para quem tem `files.files.read` |
| 15 | Fonte fora do ar (*fail closed*) | Pare o mock de Estrutura e repita os cenários 2 e 4 | A listagem esconde só o que dependia dela; a abertura direta responde 503 `SERVICE_UNAVAILABLE`; nada é concedido |
| 16 | Renomear (`DEC-066` q2) | Ana renomeia a pasta | Novo nome na lista; item novo no histórico funcional |
| 17 | Conferência com o Figma | Telas ARQ 02.01 a 02.44 e 02.49, menos o que a `DEC-066` q2 tira | Resultado tela por tela na descrição do PR |
| 18 | Criar sem ser responsável (`DEC-080` q2) | Bruno lista a raiz e tenta criar uma pasta | `listFolders` devolve `canCreateFolder` falso; `createFolder` responde 403 `FOLDER_ACCESS_DENIED` com `details.reason: unitManager` |
| 19 | Subpasta sem a pasta-mãe (`DEC-081` q1, FR-022) | Ana retira a concessão de "Notas fiscais" a Sede e Comercial e concede a subpasta "2026" a Sede e Comercial; Carla lista a raiz | "2026" vem com `sharedWithoutParent` verdadeiro e `ownerUnit` Sede e Financeiro, sem o nome nem o caminho de "Notas fiscais"; Carla abre "2026", e `getFolder` de "Notas fiscais" responde 403 |
