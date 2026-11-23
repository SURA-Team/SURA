# Gera a visualização HTML dos contratos OpenAPI do SURA.
#
# Lê os contratos registrados no redocly.yaml e os contratos em elaboração em
# rascunhos/04-contratos/openapi/, e gera um HTML por contrato em
# docs/04-contratos/visualizacao/. A pasta é ignorada pelo Git: o YAML é a
# fonte, e o HTML deve ser gerado de novo sempre que o contrato mudar.
#
# Uso, a partir da raiz do repositório:
#   powershell -ExecutionPolicy Bypass -File scripts/gerar-visualizacao.ps1

$ErrorActionPreference = 'Stop'

$raiz = Split-Path -Parent $PSScriptRoot
$saida = Join-Path $raiz 'docs/04-contratos/visualizacao'
New-Item -ItemType Directory -Force -Path $saida | Out-Null

$contratos = @()

# Contratos do acervo, pelo apelido registrado no redocly.yaml.
$apelido = $null
foreach ($linha in Get-Content -Encoding UTF8 (Join-Path $raiz 'redocly.yaml')) {
    if ($linha -match '^\s{2}([\w-]+):\s*$') { $apelido = $Matches[1] }
    elseif ($apelido -and $linha -match '^\s+root:\s*(\S+)') {
        $contratos += [pscustomobject]@{ Nome = $apelido; Caminho = $Matches[1] }
        $apelido = $null
    }
}

# Contratos em elaboração na branch, com o prefixo rascunho-.
$pastaRascunhos = Join-Path $raiz 'rascunhos/04-contratos/openapi'
if (Test-Path $pastaRascunhos) {
    foreach ($arquivo in Get-ChildItem $pastaRascunhos -Filter '*.openapi.yaml') {
        $contratos += [pscustomobject]@{
            Nome    = 'rascunho-' + ($arquivo.Name -replace '\.openapi\.yaml$', '')
            Caminho = "rascunhos/04-contratos/openapi/$($arquivo.Name)"
        }
    }
}

$falhas = 0
Push-Location $raiz
try {
    foreach ($contrato in $contratos) {
        $destino = "docs/04-contratos/visualizacao/$($contrato.Nome).html"
        Write-Host "Gerando $destino a partir de $($contrato.Caminho)"
        & npx --yes @redocly/cli build-docs $contrato.Caminho -o $destino
        if ($LASTEXITCODE -ne 0) { $falhas++ }
    }
}
finally {
    Pop-Location
}

if ($falhas -gt 0) {
    Write-Error "$falhas contrato(s) não foram gerados."
    exit 1
}
Write-Host "Visualização gerada em docs/04-contratos/visualizacao/."
