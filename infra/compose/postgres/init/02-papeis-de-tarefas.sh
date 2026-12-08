#!/usr/bin/env bash
# Papéis do banco sura_tarefas além do dono (SPEC-035, data-model.md, "Papéis de banco"):
# sura_tarefas_app para o tasks-api e a reconciliação, e sura_tarefas_expurgo para a
# rotina de guarda (D14). Aqui só o LOGIN e o CONNECT no sura_tarefas; as permissões nas
# tabelas vêm da migração do tasks-api.
# Só roda com o volume vazio; para recriar, use "down -v".
set -euo pipefail

declare -A SENHAS=(
    [sura_tarefas_app]=TAREFAS_APP_DB_PASSWORD
    [sura_tarefas_expurgo]=TAREFAS_EXPURGO_DB_PASSWORD
)

for papel in sura_tarefas_app sura_tarefas_expurgo; do
    variavel_senha="${SENHAS[${papel}]}"
    senha="${!variavel_senha:-}"
    if [[ -z "${senha}" ]]; then
        echo "Defina ${variavel_senha} em infra/compose/.env" >&2
        exit 1
    fi

    echo "Criando o papel ${papel}"

    psql -v ON_ERROR_STOP=1 \
        --username "${POSTGRES_USER}" \
        --dbname "${POSTGRES_DB}" \
        -v papel="${papel}" \
        -v senha="${senha}" <<'SQL'
CREATE ROLE :"papel" LOGIN PASSWORD :'senha';
GRANT CONNECT ON DATABASE sura_tarefas TO :"papel";
SQL
done
