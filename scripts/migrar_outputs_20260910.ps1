param([switch]$Aplicar, [switch]$Conferir)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$raizProjeto = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$baseSaidas = Join-Path $raizProjeto 'outputs'
$planoPath = Join-Path $raizProjeto 'docs/migracao_outputs_20260910.json'
$plano = Get-Content -LiteralPath $planoPath -Raw | ConvertFrom-Json

function Caminho-Seguro([string]$relativo) {
    $alvo = [IO.Path]::GetFullPath((Join-Path $baseSaidas $relativo))
    if (-not $alvo.StartsWith($baseSaidas + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) { throw "Fora de outputs: $alvo" }
    $atual = $alvo
    while ($atual -and $atual -ne $baseSaidas) {
        if (Test-Path -LiteralPath $atual) {
            if ((Get-Item -LiteralPath $atual -Force).Attributes -band
                    [IO.FileAttributes]::ReparsePoint) { throw "Link recusado: $atual" }
        }
        $atual = Split-Path -Parent $atual
    }
    return $alvo
}

function Inventario([string]$pasta) {
    $itens = @(Get-ChildItem -LiteralPath $pasta -Recurse -Force)
    foreach ($item in $itens) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Link recusado: $($item.FullName)"
        }
    }
    return @($itens | Where-Object { -not $_.PSIsContainer } | ForEach-Object {
        [ordered]@{
            arquivo = $_.FullName.Substring($pasta.Length + 1).Replace('\', '/')
            bytes = $_.Length
            sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()
        }
    })
}

function Conferir-Pasta([string]$pasta, $arquivos) {
    $atual = @(Inventario $pasta)
    if ($atual.Count -ne $arquivos.Count) { throw "Contagem divergente: $pasta" }
    $esperados = @{}
    foreach ($item in $arquivos) { $esperados[$item.arquivo] = $item.sha256 }
    foreach ($item in $atual) {
        if ($esperados[$item.arquivo] -ne $item.sha256) {
            throw "Hash divergente: $pasta/$($item.arquivo)"
        }
    }
}

function Conferir-Zip([string]$arquivo, $arquivos) {
    $zip = [IO.Compression.ZipFile]::OpenRead($arquivo)
    try {
        $entradas = @($zip.Entries | Where-Object { $_.Name -ne '' })
        if ($entradas.Count -ne $arquivos.Count) { throw "Contagem ZIP divergente" }
        foreach ($item in $arquivos) {
            $entrada = $zip.GetEntry($item.arquivo)
            if (-not $entrada -or $entrada.Length -ne $item.bytes) {
                throw "Entrada ZIP divergente: $($item.arquivo)"
            }
            $stream = $entrada.Open()
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
            finally { $stream.Dispose(); $sha.Dispose() }
            if ($hash.ToLower() -ne $item.sha256) { throw "Hash ZIP divergente" }
        }
    } finally { $zip.Dispose() }
}

$manifestoPath = Caminho-Seguro 'arquivo/migracao_20260910/manifesto.json'
if ($Aplicar -and $Conferir) { throw 'Use Aplicar ou Conferir, não ambos.' }
if ($Conferir) {
    $manifesto = Get-Content -LiteralPath $manifestoPath -Raw | ConvertFrom-Json
    foreach ($item in $manifesto.itens) {
        if ($item.estado -ne 'concluido') { throw "Item incompleto: $($item.origem)" }
        $destino = Caminho-Seguro $item.destino
        if ($item.modo -eq 'zip') {
            Conferir-Zip $destino @($item.arquivos)
            if ((Get-FileHash -LiteralPath $destino).Hash.ToLower() -ne $item.sha256_zip) {
                throw "Arquivo ZIP alterado: $destino"
            }
        } else { Conferir-Pasta $destino @($item.arquivos) }
    }
    Write-Output "$($manifesto.itens.Count) destinos íntegros, hashes conferidos."
    return
}
if (Test-Path -LiteralPath $manifestoPath) {
    throw 'Migração já iniciada. Consulte o manifesto; não sobrescreva os destinos.'
}
# Validar todos os caminhos antes da primeira mutação.
foreach ($item in $plano) {
    $origem = Caminho-Seguro $item.origem
    $destino = Caminho-Seguro $item.destino
    if ($destino.StartsWith($origem + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Não é permitido mover uma pasta para dentro de si mesma.'
    }
    if (-not (Test-Path -LiteralPath $origem -PathType Container)) {
        throw "Origem ausente: $origem"
    }
    if (Test-Path -LiteralPath $destino) { throw "Destino existente: $destino" }
    Write-Output "$($item.modo): $($item.origem) -> $($item.destino)"
}
if (-not $Aplicar) { return }

$manifesto = [ordered]@{ versao = 1; inicio = (Get-Date).ToString('o'); itens = @() }
New-Item -ItemType Directory -Path (Split-Path -Parent $manifestoPath) | Out-Null
foreach ($item in $plano) {
    $origem = Caminho-Seguro $item.origem
    $destino = Caminho-Seguro $item.destino
    $arquivos = @(Inventario $origem)
    $registro = [ordered]@{
        origem = $item.origem; destino = $item.destino; modo = $item.modo
        estado = 'inventariado'; arquivos = $arquivos
    }
    $manifesto.itens += $registro
    $manifesto | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $manifestoPath -Encoding utf8
    New-Item -ItemType Directory -Path (Split-Path -Parent $destino) -Force | Out-Null
    if ($item.modo -eq 'zip') {
        [IO.Compression.ZipFile]::CreateFromDirectory($origem, $destino,
            [IO.Compression.CompressionLevel]::Optimal, $false)
        Conferir-Zip $destino $arquivos
        Conferir-Pasta $origem $arquivos
        $registro.estado = 'zip_conferido'
        $registro.sha256_zip = (Get-FileHash -LiteralPath $destino).Hash.ToLower()
        $manifesto | ConvertTo-Json -Depth 12 |
            Set-Content -LiteralPath $manifestoPath -Encoding utf8
        # Origem absoluta validada dentro de outputs, conteúdo preservado no ZIP conferido.
        $origem = Caminho-Seguro $item.origem
        Remove-Item -LiteralPath $origem -Recurse -Force
    } elseif ($item.modo -eq 'mover') {
        Move-Item -LiteralPath $origem -Destination $destino
        Conferir-Pasta $destino $arquivos
    } else { throw "Modo desconhecido: $($item.modo)" }
    $registro.estado = 'concluido'
    $manifesto | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $manifestoPath -Encoding utf8
}
$manifesto.fim = (Get-Date).ToString('o')
$manifesto | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $manifestoPath -Encoding utf8
Write-Output "Manifesto: $manifestoPath"
