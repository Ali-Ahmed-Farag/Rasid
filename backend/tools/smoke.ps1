# smoke بسيط: لازم الـ API (بورت 64495) والـ stub (بورت 8000) شغالين.
# الـ API لازم يتشغل بـ RASID_AI_SERVICE_KEY=stub-key وRASID_SQL_CONNECTION وRASID_JWT_SIGNING_KEY (32+ حرف).
param(
    [string]$Api = "http://localhost:64495",
    [string[]]$Messages = @("hello", "this is a scam", "maybe true", "unsure", "please fail")
)

$email = "smoke-$([guid]::NewGuid().ToString('N'))@example.com"
$register = Invoke-RestMethod -Method Post -Uri "$Api/api/auth/register" -ContentType "application/json" `
    -Body (@{ email = $email; password = "Passw0rdX"; displayName = "Smoke" } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($register.accessToken)"; "Accept-Language" = "en" }

foreach ($message in $Messages) {
    $scan = Invoke-RestMethod -Method Post -Uri "$Api/api/scans" -Headers $headers -ContentType "application/json" `
        -Body (@{ inputType = "Text"; content = $message } | ConvertTo-Json)

    $result = $null
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 2
        $result = Invoke-RestMethod -Uri "$Api/api/scans/$($scan.id)" -Headers $headers
        if ($result.status -in @("Completed", "Failed", "Cancelled")) { break }
    }

    "{0,-18} -> {1} {2} {3}" -f $message, $result.status, $result.verdict, $result.error.code
}