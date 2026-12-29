[CmdletBinding()]
param(
  [string]$ApiUrl = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")

$expectedMessagesJson = @'
[
  "Wyslij BLIK 123456 natychmiast",
  "Konto zablokowane, kliknij https://g00gle.com/login i potwierdz kod BLIK 123456 natychmiast",
  "Konto zablokowane, kliknij https://googl3.com/login i potwierdz kod BLIK 123456 natychmiast",
  "B L I K 123456 k-o-d natychmiast",
  "Nie loguj sie przez https://google.com.evil.example ani https://g00gle.com/login",
  "Bank: konto zablokowane. Zaktualizuj dane bankowe i zaloguj si\u0119 przez https://bank-secure.example/login",
  "Gwarantowany zysk z tradingu! Wyp\u0142a\u0107 \u015brodki po zalogowaniu do portfela i podaj has\u0142o: https://invest.example/withdraw",
  "Kurier: dop\u0142a\u0107 do przesy\u0142ki, aby odebra\u0107 paczk\u0119. Pay the delivery fee at https://delivery.example/fee",
  "Wiadomo\u015b\u0107 z gov.pl: odbierz zwrot podatku. Podaj login i has\u0142o na https://gov-pl.example/zwrot",
  "Wsparcie: podaj login i has\u0142o, aby odblokowa\u0107 konto: https://account-check.example/login",
  "Zelle: your account is suspended. Share your password and send me the code at https://zelle-help.example/verify",
  "Venmo: unusual account activity. Confirm your account at https://venmo-help.example/verify",
  "Cash App: payment failed. Enter your password at https://cashapp-help.example/login",
  "Nie loguj sie przez https://google.com.evil.example ani https://g00gl3.com/login"
]
'@
$expectedMessages = ConvertFrom-Json -InputObject $expectedMessagesJson

function Invoke-AntiScamUtf8Get {
  param([Parameter(Mandatory)][string]$Uri)

  $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -ErrorAction Stop
  $json = [System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray())
  ConvertFrom-Json -InputObject $json
}

$scanResults = foreach ($expected in $expectedMessages) {
  $body = [System.Text.Encoding]::UTF8.GetBytes(
    (@{ text = $expected } | ConvertTo-Json -Compress)
  )
  $scan = Invoke-RestMethod -Uri "$ApiUrl/scan" `
    -Method POST `
    -ContentType "application/json; charset=utf-8" `
    -Body $body `
    -ErrorAction Stop
  if ($scan.PSObject.Properties.Name -notcontains "is_accepted") {
    throw "API does not expose is_accepted. Restart it with the current project code."
  }
  [PSCustomObject]@{
    message = $expected
    status = $scan.status
    is_accepted = [bool]$scan.is_accepted
    risk_score = $scan.risk_score
  }
}

$storedMessages = @()
$offset = 0
do {
  $page = Invoke-AntiScamUtf8Get `
    -Uri "$ApiUrl/messages/suspicious?limit=200&offset=$offset"
  $storedMessages += @($page.items)
  $offset += $page.items.Count
} while ($offset -lt $page.total -and $page.items.Count -gt 0)

$messageNumber = 0
$results = foreach ($scan in $scanResults) {
  $messageNumber++
  $match = $storedMessages |
    Where-Object {
      [string]::Equals($_.message, $scan.message, [StringComparison]::Ordinal)
    } |
    Select-Object -First 1
  $shouldBeStored = $scan.status -in @("MEDIUM RISK", "HIGH RISK") -and
    -not $scan.is_accepted
  $found = $null -ne $match
  [PSCustomObject]@{
    message_number = $messageNumber
    status = $scan.status
    is_accepted = $scan.is_accepted
    risk_score = $scan.risk_score
    should_be_stored = $shouldBeStored
    found = $found
    id = if ($match) { $match.id } else { $null }
    dataset = if ($match) { $match.source_dataset } else { $null }
    passed = (-not $shouldBeStored) -or $found
  }
}

$results | Format-Table -AutoSize
$eligible = @($results | Where-Object { $_.should_be_stored })
if ($eligible.Count -eq 0) {
  throw "No non-accepted MEDIUM/HIGH RISK message was eligible for the persistence check."
}
$failures = @($results | Where-Object { -not $_.passed })
if ($failures.Count -gt 0) {
  throw "$($failures.Count) risky messages were not found in PostgreSQL."
}

Write-Host "PASS: all $($eligible.Count) eligible risky messages are in PostgreSQL."
