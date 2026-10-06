#!/usr/bin/env sh
# Gera a visualização HTML dos contratos OpenAPI do SURA.
#
# Lê os contratos registrados no redocly.yaml e os contratos em elaboração em
# rascunhos/04-contratos/openapi/, e gera um HTML por contrato em
# docs/04-contratos/visualizacao/. A pasta é ignorada pelo Git: o YAML é a
# fonte, e o HTML deve ser gerado de novo sempre que o contrato mudar.
#
# Uso, a partir da raiz do repositório:
#   sh scripts/gerar-visualizacao.sh

set -u

raiz=$(cd "$(dirname "$0")/.." && pwd)
saida="docs/04-contratos/visualizacao"
cd "$raiz" || exit 1
mkdir -p "$saida"

falhas=0

gerar() {
  echo "Gerando $saida/$1.html a partir de $2"
  npx --yes @redocly/cli build-docs "$2" -o "$saida/$1.html" || falhas=$((falhas + 1))
}

# Contratos do acervo, pelo apelido registrado no redocly.yaml.
contratos=$(awk '
  /^  [A-Za-z0-9_-]+:[[:space:]]*$/ { sub(/:.*/, ""); sub(/^ +/, ""); apelido = $0; next }
  apelido != "" && /^[[:space:]]+root:/ { sub(/^[[:space:]]+root:[[:space:]]*/, ""); print apelido " " $0; apelido = "" }
' redocly.yaml)

while read -r nome caminho; do
  [ -n "$nome" ] && gerar "$nome" "$caminho"
done <<EOF
$contratos
EOF

# Contratos em elaboração na branch, com o prefixo rascunho-.
for arquivo in rascunhos/04-contratos/openapi/*.openapi.yaml; do
  [ -e "$arquivo" ] || continue
  nome=$(basename "$arquivo" .openapi.yaml)
  gerar "rascunho-$nome" "$arquivo"
done

if [ "$falhas" -gt 0 ]; then
  echo "$falhas contrato(s) não foram gerados." >&2
  exit 1
fi
echo "Visualização gerada em $saida/."
