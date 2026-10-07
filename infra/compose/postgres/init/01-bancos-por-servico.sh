#!/usr/bin/env bash
# Cria um banco lógico e um usuário por serviço, espelhando o ADR-001
# (https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).
#
# Cada usuário é dono apenas do próprio banco. O privilégio CONNECT é retirado
# de PUBLIC, então o usuário de um serviço recebe "permission denied" ao tentar
# conectar no banco de outro serviço.
#
# O PostgreSQL só executa este script quando o volume de dados está vazio.
# Para recriar os bancos, derrube o ambiente com "down -v".
set -euo pipefail

# Serviços previstos no HLD geral do SURA, seção 5.3.
SERVICOS=(auth usuarios org arquivos chat tarefas)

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

# O banco administrativo também não fica aberto aos usuários dos serviços.
psql -v ON_ERROR_STOP=1 \
    --username "${POSTGRES_USER}" \
    --dbname "${POSTGRES_DB}" \
    -v banco="${POSTGRES_DB}" <<'SQL'
REVOKE ALL ON DATABASE :"banco" FROM PUBLIC;
SQL
