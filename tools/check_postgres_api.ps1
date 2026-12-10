[CmdletBinding()]
param(
  [string]$ApiUrl = "http://localhost:8000",
  [ValidateRange(1, 200)]
  [int]$Limit = 20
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
  throw "Odpowiedź API nie zawiera listy items."
}
$items = @($page.items)
if ($items.Count -eq 0) {
  throw "Brak zaimportowanych przykładów w PostgreSQL."
}

$sample = $items[0]
if ([string]::IsNullOrWhiteSpace([string]$sample.message)) {
  throw "Rekord z PostgreSQL nie zawiera treści wiadomości."
}
if ($null -eq $sample.scan_result) {
  throw "Rekord z PostgreSQL nie zawiera pola scan_result."
}

$scan = Invoke-AntiScamRequest -Path "/scan" -Method "POST" -JsonBody @{
  text = $sample.message
}
Assert-Equal -Expected $sample.scan_result.status -Actual $scan.status `
  -Message "POST /scan zwrócił inny status niż scan_result z PostgreSQL"
Assert-Equal -Expected ([int]$sample.scan_result.risk_score) `
  -Actual ([int]$scan.risk_score) `
  -Message "POST /scan zwrócił inny risk_score niż scan_result z PostgreSQL"
Write-Host "PASS: PostgreSQL scan_result zgadza się z POST /scan."

$aiReport = Invoke-AntiScamRequest -Path "/ai/explain" -Method "POST" -JsonBody @{
  text = $sample.message
}
Assert-Equal -Expected $scan.status -Actual $aiReport.scan_status `
  -Message "POST /ai/explain zwrócił inny scan_status niż POST /scan"
Assert-Equal -Expected ([int]$scan.risk_score) -Actual ([int]$aiReport.risk_score) `
  -Message "POST /ai/explain zwrócił inny risk_score niż POST /scan"
if ($null -eq $aiReport.blocked_after_scan) {
  throw "Odpowiedź POST /ai/explain nie zawiera pola blocked_after_scan."
}
Write-Host "PASS: POST /ai/explain zgadza się z POST /scan dla tekstu z PostgreSQL."

$storedExplanation = Invoke-AntiScamRequest `
  -Path "/messages/suspicious/$($sample.id)/explain"
if ($null -eq $storedExplanation.explanation) {
  throw "Odpowiedź endpointu PostgreSQL nie zawiera pola explanation."
}
Assert-Equal -Expected $sample.id -Actual $storedExplanation.id `
  -Message "Endpoint wyjaśnienia zwrócił inne ID rekordu"
Assert-Equal -Expected $scan.status `
  -Actual $storedExplanation.explanation.scan_status `
  -Message "Wyjaśnienie rekordu z PostgreSQL zwróciło inny scan_status"
Assert-Equal -Expected ([int]$scan.risk_score) `
  -Actual ([int]$storedExplanation.explanation.risk_score) `
  -Message "Wyjaśnienie rekordu z PostgreSQL zwróciło inny risk_score"
Write-Host "PASS: Wyjaśnienie rekordu z PostgreSQL zgadza się z POST /scan."

Write-Host "Zaliczone: 3 testy; rekord ID $($sample.id), źródło $($sample.source_dataset)."
