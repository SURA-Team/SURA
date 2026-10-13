# files-api — Arquivos

Serviço de Arquivos do SURA. Nesta versão, ele implementa o envio em duas etapas e o ciclo de vida da [TASK-ARQ-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), conforme o [ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) e o [contrato OpenAPI de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml).

## Rotas

| Operação | Rota | Situação no contrato |
| --- | --- | --- |
| `createFile` | `POST /api/v1/files` | Aprovada |
| `issueFileReadUrl` (interna) | `GET /api/v1/files/{fileId}/read-url` | Aprovada |
| `linkFile` (interna) | `PUT /api/v1/files/{fileId}/links/{resourceType}/{resourceId}` | Aprovada na revisão técnica (docs-sura#62), aguardando a promoção do contrato |
| `unlinkFile` (interna) | `DELETE /api/v1/files/{fileId}/links/{resourceType}/{resourceId}` | Aprovada na revisão técnica (docs-sura#62), aguardando a promoção do contrato |
| Health check | `GET /health` | — |

`createFile` exige a permissão `files.files.create`, valida `contentType` (JPEG, PNG, WebP ou HEIC) e `sizeBytes` (até 10.485.760 bytes) e responde HTTP 400 com `VALIDATION_ERROR` para tipo, tamanho, campo ausente, inválido ou desconhecido (ADR-011). O registro nasce `quarantined`, com o usuário autenticado como responsável, e a resposta traz o `fileId` e a URL assinada de escrita.

As operações internas são chamadas por outros serviços, como Estrutura Organizacional para a foto da propriedade. Elas exigem um access token aceito pela Auth API, mas nenhuma permissão de usuário: o consumidor autoriza o próprio recurso antes de chamar. A autenticação entre serviços ainda é PENDENTE no `docs-sura`; até ela existir, como na TASK-AUTH-031, as operações internas só respondem com `SURA_ENV` `local` ou `test`, e nos demais ambientes respondem HTTP 404, como rota inexistente.

## Envio do binário

O binário não passa pelo serviço (ADR-015). O cliente envia o conteúdo direto ao armazenamento:

```http
PUT {uploadUrl}
Content-Type: <contentType informado na criação>
Content-Length: <sizeBytes informado na criação>
```

A URL assina `Content-Type` e `Content-Length`. Um envio com outro tipo ou com tamanho diferente do declarado é recusado pelo próprio armazenamento, o que mantém o limite de 10 MB também no envio. A validade padrão é de 10 minutos (`FILES_UPLOAD_URL_TTL_SECONDS`).

## Leitura do conteúdo

`issueFileReadUrl` devolve uma URL assinada de `GET` que vale 15 minutos (ADR-015), só para arquivo `released`. Arquivo em quarentena recebe HTTP 409 com `FILE_IN_QUARANTINE`; arquivo inexistente ou removido, HTTP 404 com `FILE_NOT_FOUND`. A liberação do arquivo é da quarentena da TASK-ARQ-002: até ela existir, nenhum arquivo chega a `released`.

## Vínculos e rotina de órfãos

O consumidor informa que passou a usar o arquivo com `linkFile` e que deixou de usar com `unlinkFile`. As duas operações respondem HTTP 204 e são idempotentes, para permitir retentativa. Arquivo inexistente responde 404; vincular arquivo removido também.

A rotina de órfãos remove do armazenamento e marca como `removed` o arquivo que estiver sem vínculo há mais de 24 horas (ADR-015). A janela começa na criação do registro e recomeça a cada desvínculo. Cada execução faz uma passagem e termina; de dentro de `services/files-api`, com as mesmas variáveis do serviço:

```bash
python -m files_api.jobs.remove_orphan_files
```

Cada remoção bloqueia a linha do arquivo (`SELECT ... FOR UPDATE`), confere de novo se ele continua órfão, apaga o objeto e só então marca o registro `removed`. Vincular e desvincular bloqueiam a mesma linha, então um vínculo que chega durante a rotina espera e encontra o arquivo já removido (404), ou a rotina encontra o vínculo e não apaga. Desvincular remove o vínculo e recomeça a janela de 24 horas na mesma transação, gravando só `unlinked_at` e `updated_at`.

A saída é uma linha JSON por arquivo removido ou com falha e um resumo (`orphan_cleanup_finished`). O código de saída é 1 quando algum arquivo não pôde ser removido; ele volta na execução seguinte. O agendamento diário fica com o ambiente que executa o serviço.

## Conversão de HEIC

`HeicConversion` lê o HEIC recebido, grava na mesma chave o JPEG sem metadados (EXIF, geolocalização e perfil ICC), já com a orientação aplicada e com as cores convertidas para sRGB a partir do perfil embutido (fotos de iPhone vêm em Display P3), e atualiza o tipo e o tamanho do registro. O original não permanece no armazenamento. A conversão usa Pillow e pillow-heif, com qualidade JPEG 90.

O gatilho da conversão ainda não existe. Por decisão da revisão técnica da TASK-ARQ-001, a conversão fica dentro da verificação da quarentena do ADR-023, e o critério do HEIC passou para a TASK-ARQ-002, que define como o serviço sabe que o envio terminou.

## Como rodar

Da raiz do monorepo:

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/files-api[dev]"
python -m ruff check services/files-api/src services/files-api/tests services/files-api/alembic
python -m pytest services/files-api
uvicorn files_api.main:app --port 8030
```

Com PostgreSQL, defina `FILES_REPOSITORY_BACKEND=postgres` e `DATABASE_URL`, e aplique as migrations de dentro de `services/files-api`:

```bash
alembic upgrade head
```

As variáveis estão em [`.env.example`](.env.example). As do armazenamento (`S3_*`) têm os mesmos nomes do `infra/compose/.env.example`. As URLs de escrita e de leitura são assinadas com `S3_PUBLIC_ENDPOINT_URL`, o endereço que o navegador ou o aplicativo abre; as rotinas do serviço usam `S3_ENDPOINT_URL`.

### Testes de integração

`tests/integration` verifica, contra o armazenamento local da TASK-INFRA-003, o bloqueio de acesso sem assinatura, a validade de 15 minutos da URL de leitura, a recusa de envio diferente do declarado, a conversão de HEIC e a rotina de órfãos. Os testes são pulados sem `FILES_S3_INTEGRATION=1`. Com o S3 local de pé (`docker compose up -d s3 s3-init`, em `infra/compose`) e as variáveis `S3_*` do `infra/compose/.env` exportadas, com `S3_ENDPOINT_URL=http://localhost:9000`:

```bash
FILES_S3_INTEGRATION=1 python -m pytest services/files-api/tests/integration
```

Sem Docker, os mesmos testes rodam contra o binário do SeaweedFS na versão do Compose (`windows_amd64.zip` ou equivalente da [release 4.48](https://github.com/seaweedfs/seaweedfs/releases/tag/4.48)), com um arquivo de identidades igual ao gerado por `infra/compose/s3/iniciar-s3.sh`:

```bash
weed server -dir=<pasta-de-dados> -ip=localhost -ip.bind=127.0.0.1 -master.volumeSizeLimitMB=128 -s3 -s3.port=9000 -s3.config=<identidades.json>
echo "s3.bucket.create -name sura-arquivos-local" | weed shell -master=localhost:9333
```

No PowerShell, passe cada argumento entre aspas (`"-ip=localhost"`): sem elas, `-ip=127.0.0.1` chega ao `weed` cortado. Antes dos testes, `python infra/compose/s3/verificar_url_assinada.py` confirma que o armazenamento recusa assinatura adulterada e URL expirada.

`tests/integration/test_PostgresIntegration.py` roda as migrations e o repositório contra um PostgreSQL de verdade, incluindo o bloqueio da linha do arquivo com duas conexões ao mesmo tempo (vínculo × rotina de órfãos), que o SQLite dos testes de unidade ignora. Os testes são pulados sem `FILES_POSTGRES_URL`, que precisa de um usuário com permissão para criar bancos; cada teste cria e apaga o próprio banco:

```bash
FILES_POSTGRES_URL=postgresql://<usuario>:<senha>@localhost:5432/postgres python -m pytest services/files-api/tests/integration/test_PostgresIntegration.py
```

## Dependências de outros serviços

| Dependência | Uso | Situação |
| --- | --- | --- |
| Auth API | `GET /auth/me/permissions` (`getCurrentUserPermissions`), com o access token recebido, para resolver as permissões (ADR-007). Variáveis `AUTH_API_*` | Mesmo cliente do `org-api`: timeout, uma retentativa, circuit breaker e `X-Correlation-ID` (HLD geral, seção 5.4). Indisponível, a operação responde HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` (fail closed) |
| Armazenamento compatível com S3 | Assinatura das URLs de escrita e de leitura, calculada localmente, sem chamada de rede; leitura, gravação e remoção de objetos pelas rotinas de conversão e de órfãos | No ambiente local, o S3 da TASK-INFRA-003 |

## Limites desta versão

- O gatilho da conversão de HEIC é PENDENTE (TASK-ARQ-002); o caso de uso existe, mas ninguém o chama ainda.
- As operações internas não respondem fora de `local` e `test` até a autenticação entre serviços.
- `resourceType` é uma lista fechada do contrato (`property` e `userProfile`); um tipo novo entra por mudança no contrato. Fora da lista, a resposta é HTTP 400 com `VALIDATION_ERROR`.
- O contrato de Arquivos não declara HTTP 503; o serviço responde 503 quando a Auth API está indisponível, como o `org-api`.
- Um token aceito pela Auth API sem a claim `sub` é recusado com HTTP 401 no `createFile`, porque o registro exige o responsável pelo envio (`uploadedById`).
- Uma permissão condicional a escopo (`scope`) ainda não autoriza a operação: só a permissão irrestrita autoriza.
- O serviço ainda não tem Dockerfile nem entrada no Docker Compose.
