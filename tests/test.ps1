# Windows: .\tests\test.ps1 -Url "https://YOUR-N8N/webhook/support/ticket" -ApiKey "your-key" [-Scenario 02]
param([Parameter(Mandatory)][string]$Url, [Parameter(Mandatory)][string]$ApiKey, [string]$Scenario = "")
$dir = Join-Path $PSScriptRoot "scenarios"
Get-ChildItem $dir -Filter "$Scenario*.json" | ForEach-Object {
  Write-Host "=== $($_.Name)"
  try {
    $r = Invoke-WebRequest -Uri $Url -Method Post -ContentType "application/json; charset=utf-8" `
         -Headers @{ "X-API-Key" = $ApiKey } -Body ([System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8))
    Write-Host $r.Content; Write-Host "HTTP $($r.StatusCode)"
  } catch { Write-Host $_.Exception.Message }
  Start-Sleep -Seconds 3
}
