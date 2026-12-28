#!/bin/sh
# Gera o map das origens aceitas no CORS do gateway (TASK-INFRA-018) a partir de
# GATEWAY_CORS_ALLOWED_ORIGINS, lista separada por vírgula. Origem fora do
# formato http(s)://host[:porta] é ignorada, e não há curinga: as chamadas
# autenticadas levam Authorization.
set -eu

output=/etc/nginx/conf.d/00-cors-origins.conf

{
    echo 'map $http_origin $cors_allowed_origin {'
    echo '    default "";'
    echo "${GATEWAY_CORS_ALLOWED_ORIGINS:-}" | tr ',' '\n' | while read -r origin; do
        origin=$(printf '%s' "$origin" | tr -d '[:space:]')
        if [ -z "$origin" ]; then
            continue
        fi
        if printf '%s' "$origin" | grep -Eq '^https?://[A-Za-z0-9.-]+(:[0-9]+)?$'; then
            printf '    "%s" "%s";\n' "$origin" "$origin"
        else
            echo "cors-origins.sh: origem ignorada: $origin" >&2
        fi
    done
    echo '}'
} > "$output"
