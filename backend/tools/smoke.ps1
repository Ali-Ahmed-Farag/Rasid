# smoke بسيط: لازم الـ API (بورت 64495) والـ stub (بورت 8000) شغالين.
# الـ API لازم يتشغل بـ RASID_AI_SERVICE_KEY=stub-key و RASID_AI_BASE_URL=http://localhost:8000 و وRASID_SQL_CONNECTION وRASID_JWT_SIGNING_KEY (32+ حرف).
# -Reports بيكمّل مسار البلاغ (G6) في بيئة Development، ومحتاج في الـ API كمان:
#   RASID_PII_PATTERNS_PATH وRASID_SEED_DEV_PASSWORD (حساب reviewer@rasid.local)
#   وRASID_INTERNAL_SERVICE_KEY (مختلف عن مفتاح الـ AI).
# وآخر اتنين لازم يكونوا متظبطين بنفس القيمة في الـ terminal اللي بيشغل السكريبت.
# إكمال الفحص (G7) محتاج في الـ API: RASID_TREND_HMAC_CURRENT وRASID_TREND_HMAC_KEYS.
# -Trends بيفحص صلاحيات stats/trends، ومحتاج RASID_SEED_DEV_PASSWORD. الأرقام نفسها بيملاها الـ DE.
param(
    [string]$Api = "http://localhost:64495",
    [string[]]$Messages = @("hello", "this is a scam", "maybe true", "unsure", "please fail"),
    [string[]]$Images = @("safe", "stub:scam", "stub:maybe", "stub:unsure", "stub:fail"),
    [switch]$Reports,
    [switch]$Trends,
    [string]$ReviewerEmail = "reviewer@rasid.local",
    [string]$ReviewerPassword = $env:RASID_SEED_DEV_PASSWORD,
    [string]$InternalKey = $env:RASID_INTERNAL_SERVICE_KEY
)

$ErrorActionPreference = "Stop"

if ($Reports -and (-not $ReviewerPassword -or -not $InternalKey)) {
    throw "-Reports needs RASID_SEED_DEV_PASSWORD and RASID_INTERNAL_SERVICE_KEY in this terminal."
}

if ($Trends -and -not $ReviewerPassword) {
    throw "-Trends needs RASID_SEED_DEV_PASSWORD in this terminal."
}

function Get-SmokeStatus([string]$Path, [hashtable]$Headers) {
    try {
        return [int](Invoke-WebRequest -UseBasicParsing -Uri "$Api$Path" -Headers $Headers).StatusCode
    }
    catch {
        if (-not $_.Exception.Response) { throw }
        return [int]$_.Exception.Response.StatusCode
    }
}

function Wait-SmokeScan([string]$Id) {
    $result = $null
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 2
        $result = Invoke-RestMethod -Uri "$Api/api/scans/$Id" -Headers $headers
        if ($result.status -in @("Completed", "Failed", "Cancelled")) { break }
    }
    return $result
}

# Header-only PNG (the API never decodes pixels). The marker goes in a tEXt chunk for the stub.
function New-SmokePng([string]$Marker) {
    $png = New-Object System.IO.MemoryStream
    $signature = [byte[]](0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A)
    $png.Write($signature, 0, $signature.Length)

    $chunks = @(
        @{ Type = "IHDR"; Data = [byte[]](0, 0, 0, 10, 0, 0, 0, 10, 8, 2, 0, 0, 0) },
        @{ Type = "tEXt"; Data = [Text.Encoding]::ASCII.GetBytes($Marker) },
        @{ Type = "IDAT"; Data = [byte[]]@() }
    )

    foreach ($chunk in $chunks) {
        $length = [BitConverter]::GetBytes([int]$chunk.Data.Length)
        [Array]::Reverse($length)
        $type = [Text.Encoding]::ASCII.GetBytes($chunk.Type)
        $png.Write($length, 0, 4)
        $png.Write($type, 0, 4)
        $png.Write([byte[]]$chunk.Data, 0, $chunk.Data.Length)
        $png.Write((New-Object byte[] 4), 0, 4)
    }

    return , $png.ToArray()
}

$email = "smoke-$([guid]::NewGuid().ToString('N'))@example.com"
$register = Invoke-RestMethod -Method Post -Uri "$Api/api/auth/register" -ContentType "application/json" `
    -Body (@{ email = $email; password = "Passw0rdX"; displayName = "Smoke" } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($register.accessToken)"; "Accept-Language" = "en" }

foreach ($message in $Messages) {
    $scan = Invoke-RestMethod -Method Post -Uri "$Api/api/scans" -Headers $headers -ContentType "application/json" `
        -Body (@{ inputType = "Text"; content = $message } | ConvertTo-Json)

    $result = Wait-SmokeScan $scan.id

    "{0,-18} -> {1} {2} {3}" -f $message, $result.status, $result.verdict, $result.error.code
}

Add-Type -AssemblyName System.Net.Http
$http = New-Object System.Net.Http.HttpClient
$http.DefaultRequestHeaders.Add("Authorization", "Bearer $($register.accessToken)")

foreach ($image in $Images) {
    $part = New-Object System.Net.Http.ByteArrayContent -ArgumentList (, (New-SmokePng $image))
    $part.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse("image/png")
    $form = New-Object System.Net.Http.MultipartFormDataContent
    $form.Add($part, "file", "smoke.png")

    $response = $http.PostAsync("$Api/api/scans/image", $form).GetAwaiter().GetResult()
    $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
    if (-not $response.IsSuccessStatusCode) { throw "Upload failed: $([int]$response.StatusCode) $body" }

    $result = Wait-SmokeScan ($body | ConvertFrom-Json).id

    "{0,-18} -> {1} {2} {3}" -f "image $image", $result.status, $result.verdict, $result.error.code
}

$http.Dispose()

if ($Trends) {
    "--- trends ---"

    $trendsLogin = Invoke-RestMethod -Method Post -Uri "$Api/api/auth/login" -ContentType "application/json" `
        -Body (@{ email = $ReviewerEmail; password = $ReviewerPassword } | ConvertTo-Json)
    $trendsReviewer = @{ Authorization = "Bearer $($trendsLogin.accessToken)"; "Accept-Language" = "en" }

    $report = Invoke-RestMethod -Uri "$Api/api/admin/stats/trends" -Headers $trendsReviewer
    if (@($report.byCategory).Count -ne 3) { throw "Expected 3 categories, got $(@($report.byCategory).Count)." }
    "reviewer           -> 200 {0}..{1}, unclassified {2}, domains {3}" -f `
        $report.from, $report.to, $report.unclassifiedCount, @($report.topDomains).Count

    $forbidden = Get-SmokeStatus "/api/admin/stats/trends" $headers
    if ($forbidden -ne 403) { throw "Expected 403 for a user, got $forbidden." }
    "user               -> $forbidden"

    $badRange = Get-SmokeStatus "/api/admin/stats/trends?from=2026-01-02&to=2026-01-01" $trendsReviewer
    if ($badRange -ne 400) { throw "Expected 400 for a reversed range, got $badRange." }
    "reversed range     -> $badRange"
    "trends path OK"
}

if (-not $Reports) { return }

function Send-SmokeJson([string]$Method, [string]$Path, [hashtable]$Headers, $Body) {
    Invoke-RestMethod -Method $Method -Uri "$Api$Path" -Headers $Headers -ContentType "application/json" `
        -Body ($Body | ConvertTo-Json)
}

function Get-SmokeAccepted {
    $response = Invoke-WebRequest -UseBasicParsing -Uri "$Api/internal/reports/accepted?limit=500" `
        -Headers @{ "X-Service-Key" = $InternalKey }
    $items = $response.Content | ConvertFrom-Json
    "pending after this batch: {0}" -f ($response.Headers["X-Pending-Count"] -join "") | Write-Host
    return $items
}

"--- reports ---"

# Report 1 comes from a completed scan, report 2 from direct text.
$scan = Send-SmokeJson "Post" "/api/scans" $headers @{ inputType = "Text"; content = "this is a scam, send your wallet code now" }
$result = Wait-SmokeScan $scan.id
if ($result.status -ne "Completed") { throw "Scan did not complete: $($result.status)" }

$fromScan = Send-SmokeJson "Post" "/api/reports" $headers @{ scanId = $scan.id; consentGiven = $true }
$fromText = Send-SmokeJson "Post" "/api/reports" $headers @{ text = "smoke report: a suspicious prize message"; consentGiven = $true }
"created            -> {0} {1}" -f $fromScan.status, $fromText.status

$login = Send-SmokeJson "Post" "/api/auth/login" @{} @{ email = $ReviewerEmail; password = $ReviewerPassword }
$reviewer = @{ Authorization = "Bearer $($login.accessToken)"; "Accept-Language" = "en" }

# Report 1 keeps the category of its snapshot; report 2 has none, so the reviewer chooses it.
$first = Send-SmokeJson "Put" "/api/admin/reports/$($fromScan.id)/review" $reviewer @{ decision = "Accept" }
$second = Send-SmokeJson "Put" "/api/admin/reports/$($fromText.id)/review" $reviewer @{ decision = "Accept"; category = "Scam" }
"reviewed           -> {0} {1}" -f $first.status, $second.status

$ids = @($fromScan.id, $fromText.id)
$found = @(Get-SmokeAccepted | Where-Object { $ids -contains $_.reportId })
if ($found.Count -ne 2) { throw "Expected both reports in accepted, found $($found.Count)." }
"accepted           -> {0} of 2" -f $found.Count

$service = @{ "X-Service-Key" = $InternalKey }
Send-SmokeJson "Post" "/internal/reports/$($fromScan.id)/outcome" $service @{ outcome = "Ingested"; datasetVersion = "smoke-1" } | Out-Null
Send-SmokeJson "Post" "/internal/reports/$($fromText.id)/outcome" $service @{ outcome = "Discarded" } | Out-Null

$left = @(Get-SmokeAccepted | Where-Object { $ids -contains $_.reportId })
if ($left.Count -ne 0) { throw "Reports are still waiting after their outcome." }

$mine = Invoke-RestMethod -Uri "$Api/api/reports/mine" -Headers $headers
if ($mine.total -ne 0) { throw "Ingested and discarded reports must not be listed, found $($mine.total)." }

"outcomes           -> Ingested + Discarded, mine is empty"
"reports path OK"
