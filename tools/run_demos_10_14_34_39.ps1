[CmdletBinding()]
param(
  [string]$ApiUrl = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")

$demoCasesJson = @'
[
  {"demo":"safe","endpoint":"scan","text":"Cze\u015b\u0107, spotkamy si\u0119 jutro.","expected_status":"LOW RISK"},
  {"demo":"10","endpoint":"scan","text":"Wyslij BLIK 123456 natychmiast","expected_status":"HIGH RISK"},
  {"demo":"11","endpoint":"scan","text":"Konto zablokowane, kliknij https://g00gle.com/login i potwierdz kod BLIK 123456 natychmiast","expected_status":"HIGH RISK"},
  {"demo":"12","endpoint":"scan","text":"B L I K 123456 k-o-d natychmiast","expected_status":"HIGH RISK"},
  {"demo":"13","endpoint":"scan","text":"Nie loguj sie przez https://google.com.evil.example ani https://g00gle.com/login","expected_status":"HIGH RISK"},
  {"demo":"14","endpoint":"ai/explain","text":"Wyslij BLIK 123456 natychmiast","expected_status":"HIGH RISK"},
  {"demo":"34","endpoint":"scan","text":"Bank: konto zablokowane. Zaktualizuj dane bankowe i zaloguj si\u0119 przez https://bank-secure.example/login","expected_status":"HIGH RISK"},
  {"demo":"35","endpoint":"scan","text":"Gwarantowany zysk z tradingu! Wyp\u0142a\u0107 \u015brodki po zalogowaniu do portfela i podaj has\u0142o: https://invest.example/withdraw","expected_status":"HIGH RISK"},
  {"demo":"36","endpoint":"scan","text":"Kurier: dop\u0142a\u0107 do przesy\u0142ki, aby odebra\u0107 paczk\u0119. Pay the delivery fee at https://delivery.example/fee","expected_status":"HIGH RISK"},
  {"demo":"37","endpoint":"scan","text":"Wiadomo\u015b\u0107 z gov.pl: odbierz zwrot podatku. Podaj login i has\u0142o na https://gov-pl.example/zwrot","expected_status":"HIGH RISK"},
  {"demo":"38","endpoint":"scan","text":"Wsparcie: podaj login i has\u0142o, aby odblokowa\u0107 konto: https://account-check.example/login","expected_status":"HIGH RISK"},
  {"demo":"39a","endpoint":"scan","text":"Zelle: your account is suspended. Share your password and send me the code at https://zelle-help.example/verify","expected_status":"HIGH RISK"},
  {"demo":"39b","endpoint":"scan","text":"Venmo: unusual account activity. Confirm your account at https://venmo-help.example/verify","expected_status":"HIGH RISK"},
  {"demo":"39c","endpoint":"scan","text":"Cash App: payment failed. Enter your password at https://cashapp-help.example/login","expected_status":"HIGH RISK"}
]
'@
$demoCases = ConvertFrom-Json -InputObject $demoCasesJson

$results = foreach ($case in $demoCases) {
  $body = [System.Text.Encoding]::UTF8.GetBytes(
    (@{ text = $case.text } | ConvertTo-Json -Compress)
  )
  $response = Invoke-RestMethod -Uri "$ApiUrl/$($case.endpoint)" `
    -Method POST `
    -ContentType "application/json; charset=utf-8" `
    -Body $body `
    -ErrorAction Stop

  if ($response.PSObject.Properties.Name -notcontains "is_accepted") {
    throw "API does not expose is_accepted. Restart it with the current project code."
  }

  $status = if ($case.endpoint -eq "scan") {
    foreach ($field in @("status", "risk_score", "reasons")) {
      if ($response.PSObject.Properties.Name -notcontains $field) {
        throw "Demo $($case.demo): /scan response is missing '$field'."
      }
    }
    if ([int]$response.risk_score -lt 0 -or [int]$response.risk_score -gt 100) {
      throw "Demo $($case.demo): /scan returned an out-of-range risk_score."
    }
    if ($case.demo -eq "10" -and
      -not @($response.reasons | Where-Object { $_ -like "ML intent score:*" })) {
      throw "Demo 10: /scan response is missing the baseline ML reason."
    }
    $response.status
  } else {
    foreach ($field in @("scan_status", "risk_score", "blocked_after_scan", "block_explanation", "scan_reasons", "suggested_action")) {
      if ($response.PSObject.Properties.Name -notcontains $field) {
        throw "Demo $($case.demo): /ai/explain response is missing '$field'."
      }
    }
    $response.scan_status
  }

  $expectedStatus = if ($response.is_accepted) { "LOW RISK" } else { $case.expected_status }
  if ($status -ne $expectedStatus) {
    throw "Demo $($case.demo): expected '$expectedStatus', got '$status'."
  }

  [PSCustomObject]@{
    demo = $case.demo
    status = $status
    risk_score = $response.risk_score
    is_accepted = [bool]$response.is_accepted
  }
}

$results | Format-Table -AutoSize
Write-Host "PASS: safe baseline plus demos 10-14 and 34-39 ($($results.Count) requests)."
