#!/usr/bin/env bash
# Um banco e um usuário por serviço, sem CONNECT nos demais (ADR-001).
# Só roda com o volume vazio; para recriar, use "down -v".
set -euo pipefail

# Serviços previstos no HLD geral do SURA, seção 5.3.
SERVICOS=(auth usuarios org arquivos chat tarefas notificacoes)

for servico in "${SERVICOS[@]}"; do
    variavel_senha="$(echo "${servico}" | tr '[:lower:]' '[:upper:]')_DB_PASSWORD"
    senha="${!variavel_senha:-}"
    if [[ -z "${senha}" ]]; then
        echo "Defina ${variavel_senha} em infra/compose/.env" >&2
        exit 1
    fi

    nome="sura_${servico}"
    echo "Criando banco lógico ${nome}"

    psql -v ON_ERROR_STOP=1 \
        --username "${POSTGRES_USER}" \
        --dbname "${POSTGRES_DB}" \
        -v nome="${nome}" \
        -v senha="${senha}" <<'SQL'
CREATE ROLE :"nome" LOGIN PASSWORD :'senha';
CREATE DATABASE :"nome" OWNER :"nome";
REVOKE ALL ON DATABASE :"nome" FROM PUBLIC;
GRANT CONNECT, TEMPORARY ON DATABASE :"nome" TO :"nome";
SQL
done

# Os bancos administrativos também não ficam abertos aos usuários dos serviços.
psql -v ON_ERROR_STOP=1 \
    --username "${POSTGRES_USER}" \
    --dbname "${POSTGRES_DB}" \
    -v banco="${POSTGRES_DB}" <<'SQL'
REVOKE ALL ON DATABASE :"banco" FROM PUBLIC;
REVOKE ALL ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
SQL
