# files-api — Arquivos

Serviço de Arquivos do SURA. Nesta versão, ele implementa a primeira etapa do envio em duas etapas da [TASK-ARQ-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), conforme o [ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) e o [contrato OpenAPI de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml).

## Rotas

| Operação | Rota |
| --- | --- |
| `createFile` | `POST /api/v1/files` |
| Health check | `GET /health` |

`createFile` exige a permissão `files.files.create`, valida `contentType` (JPEG, PNG, WebP ou HEIC) e `sizeBytes` (até 10.485.760 bytes) e responde HTTP 400 com `VALIDATION_ERROR` para tipo, tamanho, campo ausente, inválido ou desconhecido (ADR-011). O registro nasce `quarantined`, com o usuário autenticado como responsável, e a resposta traz o `fileId` e a URL assinada de escrita.

## Envio do binário

O binário não passa pelo serviço (ADR-015). O cliente envia o conteúdo direto ao armazenamento:

```http
PUT {uploadUrl}
Content-Type: <contentType informado na criação>
Content-Length: <sizeBytes informado na criação>
```

A URL assina `Content-Type` e `Content-Length`. Um envio com outro tipo ou com tamanho diferente do declarado é recusado pelo próprio armazenamento, o que mantém o limite de 10 MB também no envio. A validade padrão é de 10 minutos (`FILES_UPLOAD_URL_TTL_SECONDS`).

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

As variáveis estão em [`.env.example`](.env.example). As do armazenamento (`S3_*`) têm os mesmos nomes do `infra/compose/.env.example`; a URL de escrita é assinada com `S3_PUBLIC_ENDPOINT_URL`, o endereço que o navegador ou o aplicativo abre.

## Dependências de outros serviços

| Dependência | Uso | Situação |
| --- | --- | --- |
| Auth API | `GET /auth/me/permissions` (`getCurrentUserPermissions`), com o access token recebido, para resolver as permissões (ADR-007). Variáveis `AUTH_API_*` | Mesmo cliente do `org-api`: timeout, uma retentativa, circuit breaker e `X-Correlation-ID` (HLD geral, seção 5.4). Indisponível, a operação responde HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` (fail closed) |
| Armazenamento compatível com S3 | Assinatura da URL de escrita, calculada localmente, sem chamada de rede | No ambiente local, o S3 da TASK-INFRA-003 |

## Limites desta versão

- Conversão de HEIC, URL de leitura, rotina de órfãos e o vínculo do arquivo dependem de decisões registradas como PENDENTE no pull request da TASK-ARQ-001 e ainda não estão implementados.
- O contrato de Arquivos não declara HTTP 503 no `createFile`; o serviço responde 503 quando a Auth API está indisponível, como o `org-api`.
- Um token aceito pela Auth API sem a claim `sub` é recusado com HTTP 401, porque o registro exige o responsável pelo envio (`uploadedById`).
- Uma permissão condicional a escopo (`scope`) ainda não autoriza a operação: só a permissão irrestrita autoriza.
- Docker e Docker Compose do serviço ficam para depois do merge da TASK-INFRA-003, que traz o armazenamento compatível com S3 ao ambiente local.
