# smoke بسيط: لازم الـ API (بورت 64495) والـ stub (بورت 8000) شغالين.
# الـ API لازم يتشغل بـ RASID_AI_SERVICE_KEY=stub-key وRASID_SQL_CONNECTION وRASID_JWT_SIGNING_KEY (32+ حرف).
param(
    [string]$Api = "http://localhost:64495",
    [string[]]$Messages = @("hello", "this is a scam", "maybe true", "unsure", "please fail"),
    [string[]]$Images = @("safe", "stub:scam", "stub:maybe", "stub:unsure", "stub:fail")
)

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
