param(
    [string]$Raiz = (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent),
    [switch]$Conferir
)
$ErrorActionPreference = "Stop"
$raizSaidas = (Resolve-Path -LiteralPath $Raiz).Path.TrimEnd('\', '/')
$prefixoSaidas = $raizSaidas + [IO.Path]::DirectorySeparatorChar
$antigaSaidas = Join-Path $raizSaidas 'output'
$fonteSaidas = Join-Path $antigaSaidas 'pdf'
$destinoSaidas = Join-Path $raizSaidas 'outputs/documentacao/brkga'

function Conferir-CaminhoSaida([string]$Caminho) {
    $absolutoSaida = [IO.Path]::GetFullPath($Caminho)
    if (!$absolutoSaida.StartsWith($prefixoSaidas, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Caminho fora do repositório: $Caminho"
    }
    $ancestralSaida = $absolutoSaida
    while ($ancestralSaida -ne $raizSaidas) {
        if (Test-Path -LiteralPath $ancestralSaida) {
            $itemSaida = Get-Item -LiteralPath $ancestralSaida -Force
            if ($itemSaida.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Link ou junção exige conferência manual: $ancestralSaida"
            }
        }
        $ancestralSaida = Split-Path $ancestralSaida -Parent
    }
}

Conferir-CaminhoSaida $antigaSaidas
Conferir-CaminhoSaida $destinoSaidas
if (!(Test-Path -LiteralPath $antigaSaidas)) {
    Write-Output 'Nada a migrar: a pasta output não existe.'
    return
}
$filhosSaidas = @(Get-ChildItem -LiteralPath $antigaSaidas -Force)
if (@($filhosSaidas | Where-Object { $_.Name -ne 'pdf' -or !$_.PSIsContainer }).Count) {
    throw 'A pasta output contém material fora de pdf; conferir manualmente antes de mover.'
}
$itensSaidas = @(Get-ChildItem -LiteralPath $antigaSaidas -Recurse -Force)
$planoSaidas = @()
foreach ($itemSaida in $itensSaidas) {
    Conferir-CaminhoSaida $itemSaida.FullName
    if ($itemSaida.PSIsContainer) { continue }
    $relativoSaida = $itemSaida.FullName.Substring($fonteSaidas.Length + 1)
    $novoSaida = Join-Path $destinoSaidas $relativoSaida
    Conferir-CaminhoSaida $novoSaida
    $hashSaida = (Get-FileHash -LiteralPath $itemSaida.FullName -Algorithm SHA256).Hash
    if (Test-Path -LiteralPath $novoSaida) {
        if (!(Test-Path -LiteralPath $novoSaida -PathType Leaf) -or
            (Get-FileHash -LiteralPath $novoSaida -Algorithm SHA256).Hash -ne $hashSaida) {
            throw "Conteúdo divergente no destino; nada foi movido: $novoSaida"
        }
    }
    $planoSaidas += [pscustomobject]@{
        Origem = $itemSaida.FullName; Destino = $novoSaida; Hash = $hashSaida
    }
}
if ($Conferir) {
    $planoSaidas | Select-Object Origem, Destino
    return
}
foreach ($movimentoSaida in $planoSaidas) {
    $pastaSaida = Split-Path $movimentoSaida.Destino -Parent
    New-Item -ItemType Directory -Path $pastaSaida -Force | Out-Null
    if (!(Test-Path -LiteralPath $movimentoSaida.Destino)) {
        Copy-Item -LiteralPath $movimentoSaida.Origem -Destination $movimentoSaida.Destino
    }
    if ((Get-FileHash -LiteralPath $movimentoSaida.Origem -Algorithm SHA256).Hash -ne
        $movimentoSaida.Hash -or
        (Get-FileHash -LiteralPath $movimentoSaida.Destino -Algorithm SHA256).Hash -ne
        $movimentoSaida.Hash) {
        throw 'Arquivo alterado durante a migração; origem preservada.'
    }
    Remove-Item -LiteralPath $movimentoSaida.Origem
}
$diretoriosSaidas = @($itensSaidas | Where-Object PSIsContainer |
    Sort-Object { $_.FullName.Length } -Descending)
foreach ($diretorioSaida in $diretoriosSaidas) {
    if (@(Get-ChildItem -LiteralPath $diretorioSaida.FullName -Force).Count -eq 0) {
        Remove-Item -LiteralPath $diretorioSaida.FullName
    }
}
if (@(Get-ChildItem -LiteralPath $antigaSaidas -Force).Count -eq 0) {
    Remove-Item -LiteralPath $antigaSaidas
}
Write-Output "Unificados $($planoSaidas.Count) arquivos em $destinoSaidas; SHA-256 conferidos."
