[CmdletBinding()]
param(
  [string]$ApiUrl = "http://localhost:8000",
  [ValidateRange(1, 200)]
  [int]$Limit = 5
)

$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")

function Invoke-AntiScamRequest {
  param(
    [Parameter(Mandatory)]
    [string]$Path,
    [ValidateSet("GET", "POST")]
    [string]$Method = "GET",
    [object]$JsonBody
  )

  $request = @{
    Uri = "$ApiUrl$Path"
    Method = $Method
    ErrorAction = "Stop"
  }
  if ($PSBoundParameters.ContainsKey("JsonBody")) {
    $json = ConvertTo-Json -InputObject $JsonBody -Depth 20 -Compress
    $request.ContentType = "application/json; charset=utf-8"
    $request.Body = [System.Text.Encoding]::UTF8.GetBytes($json)
  }

  Invoke-RestMethod @request
}

function Assert-Equal {
  param(
    [object]$Expected,
    [object]$Actual,
    [string]$Message
  )

  if ($Expected -ne $Actual) {
    throw "$Message (expected: '$Expected'; actual: '$Actual')"
  }
}

$page = Invoke-AntiScamRequest -Path "/messages/suspicious?limit=$Limit&offset=0"
if ($null -eq $page.items) {
  throw "Odpowiedz API nie zawiera listy items."
}
$items = @($page.items)
if ($items.Count -eq 0) {
  throw "Brak zaimportowanych przykladow w PostgreSQL."
}

$sample = $items[0]
if ([string]::IsNullOrWhiteSpace([string]$sample.message)) {
  throw "Rekord z PostgreSQL nie zawiera tresci wiadomosci."
}
if ($null -eq $sample.scan_result) {
  throw "Rekord z PostgreSQL nie zawiera pola scan_result."
}

Write-Host "`nDemo 28: stronicowana lista wiadomosci ze skanem"
$items | ForEach-Object {
  [PSCustomObject]@{
    id = $_.id
    dataset = $_.source_dataset
    label = $_.source_label
    scan_status = $_.scan_result.status
    risk_score = $_.scan_result.risk_score
  }
} | Format-Table
$nextPage = Invoke-AntiScamRequest `
  -Path "/messages/suspicious?limit=$Limit&offset=$Limit"
$nextIds = ($nextPage.items | ForEach-Object { $_.id }) -join ", "
Write-Host "Total: $($page.total); next page IDs: $nextIds"
Write-Host "PASS: Demo 28"

Write-Host "`nDemo 29: etykieta zbioru a ocena skanera"
[PSCustomObject]@{
  id = $sample.id
  dataset = $sample.source_dataset
  source_label = $sample.source_label
  scanner_status = $sample.scan_result.status
  risk_score = $sample.scan_result.risk_score
} | Format-List
Write-Host "PASS: Demo 29 (etykieta i ocena sa prezentowane osobno)"

Write-Host "`nDemo 30: ponowne skanowanie wiadomosci z bazy"
$scan = Invoke-AntiScamRequest -Path "/scan" -Method "POST" -JsonBody @{
  text = $sample.message
}
Assert-Equal -Expected $sample.scan_result.status -Actual $scan.status `
  -Message "POST /scan zwrocil inny status niz scan_result"
Assert-Equal -Expected ([int]$sample.scan_result.risk_score) `
  -Actual ([int]$scan.risk_score) `
  -Message "POST /scan zwrocil inny risk_score niz scan_result"
$scan | Select-Object status, risk_score, reasons
Write-Host "PASS: Demo 30"

Write-Host "`nDemo 31: wyjasnienie AI/NLP dla tekstu z bazy"
$report = Invoke-AntiScamRequest -Path "/ai/explain" -Method "POST" -JsonBody @{
  text = $sample.message
}
Assert-Equal -Expected $scan.status -Actual $report.scan_status `
  -Message "POST /ai/explain zwrocil inny scan_status niz POST /scan"
Assert-Equal -Expected ([int]$scan.risk_score) -Actual ([int]$report.risk_score) `
  -Message "POST /ai/explain zwrocil inny risk_score niz POST /scan"
$report | Select-Object intent, emotion, scan_status, risk_score,
  blocked_after_scan, suggested_action
Write-Host "PASS: Demo 31"

Write-Host "`nDemo 32: wyjasnienie pobrane bezposrednio po ID"
$storedReport = Invoke-AntiScamRequest `
  -Path "/messages/suspicious/$($sample.id)/explain"
if ($null -eq $storedReport.explanation) {
  throw "Odpowiedz endpointu nie zawiera pola explanation."
}
Assert-Equal -Expected $sample.id -Actual $storedReport.id `
  -Message "Endpoint wyjasnienia zwrocil inne ID rekordu"
Assert-Equal -Expected $scan.status `
  -Actual $storedReport.explanation.scan_status `
  -Message "Wyjasnienie zwrocilo inny scan_status niz POST /scan"
Assert-Equal -Expected ([int]$scan.risk_score) `
  -Actual ([int]$storedReport.explanation.risk_score) `
  -Message "Wyjasnienie zwrocilo inny risk_score niz POST /scan"
[PSCustomObject]@{
  id = $storedReport.id
  dataset = $storedReport.source_dataset
  source_label = $storedReport.source_label
  scan_status = $storedReport.explanation.scan_status
  risk_score = $storedReport.explanation.risk_score
  blocked_after_scan = $storedReport.explanation.blocked_after_scan
} | Format-List
Write-Host "PASS: Demo 32"

Write-Host "`nWszystkie dema PostgreSQL 28-32 zakonczone powodzeniem."
