# Windows: .\testes\testar.ps1 -Url "https://SEU-N8N/webhook/suporte/chamado" -ApiKey "sua-chave" [-Cenario 02]
param([Parameter(Mandatory)][string]$Url, [Parameter(Mandatory)][string]$ApiKey, [string]$Cenario = "")
$dir = Join-Path $PSScriptRoot "cenarios"
Get-ChildItem $dir -Filter "$Cenario*.json" | ForEach-Object {
  Write-Host "=== $($_.Name)"
  try {
    $r = Invoke-WebRequest -Uri $Url -Method Post -ContentType "application/json; charset=utf-8" `
         -Headers @{ "X-API-Key" = $ApiKey } -Body ([System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8))
    Write-Host $r.Content; Write-Host "HTTP $($r.StatusCode)"
  } catch { Write-Host $_.Exception.Message }
  Start-Sleep -Seconds 3
}
