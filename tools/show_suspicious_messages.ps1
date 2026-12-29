[CmdletBinding()]
param(
  [string]$ApiUrl = "http://localhost:8000",
  [ValidateRange(1, 200)]
  [int]$Limit = 200
)

$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")

function Invoke-AntiScamUtf8Get {
  param([Parameter(Mandatory)][string]$Uri)

  $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -ErrorAction Stop
  $json = [System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray())
  ConvertFrom-Json -InputObject $json
}

$messages = @()
$offset = 0
do {
  $page = Invoke-AntiScamUtf8Get `
    -Uri "$ApiUrl/messages/suspicious?limit=$Limit&offset=$offset"
  if ($null -eq $page.items) {
    throw "The API response does not contain an items list."
  }
  $messages += @($page.items)
  $offset += $page.items.Count
} while ($offset -lt $page.total -and $page.items.Count -gt 0)

if ($messages.Count -eq 0) {
  Write-Output "No suspicious messages found in PostgreSQL."
  return
}

foreach ($item in $messages) {
  Write-Output ("ID: {0} | source: {1} | label: {2} | accepted: {3} | scan: {4} ({5})" -f `
    $item.id,
    $item.source_dataset,
    $item.source_label,
    $item.is_accepted,
    $item.scan_result.status,
    $item.scan_result.risk_score)
  Write-Output $item.message
  Write-Output ""
}

Write-Output ("Displayed {0} suspicious messages." -f $messages.Count)
