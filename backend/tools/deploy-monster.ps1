# Publishes rasid-api and syncs it to MonsterASP.NET with Web Deploy.
# The password is asked for on every run and is never stored.
param(
    [Parameter(Mandatory = $true)][string]$SiteId,
    [string]$PublishDir = 'D:\projects-frelance\Rasid-publish'
)

$ErrorActionPreference = 'Stop'

$msdeploy = 'C:\Program Files (x86)\IIS\Microsoft Web Deploy V3\msdeploy.exe'
if (-not (Test-Path $msdeploy)) {
    throw 'Web Deploy is not installed: https://aka.ms/webdeploydownload'
}

$project = Join-Path $PSScriptRoot '..\src\Rasid.Api\Rasid.Api.csproj'

if (Test-Path $PublishDir) {
    Remove-Item $PublishDir -Recurse -Force
}

dotnet publish $project -c Release -o $PublishDir
if ($LASTEXITCODE -ne 0) {
    throw 'dotnet publish failed.'
}

if (-not (Test-Path (Join-Path $PublishDir 'contracts\pii\patterns.json'))) {
    throw 'patterns.json is missing from the publish output.'
}

$secure = Read-Host 'Web Deploy password' -AsSecureString
$password = (New-Object System.Net.NetworkCredential('', $secure)).Password
$url = "https://$SiteId.siteasp.net:8172/msdeploy.axd?site=$SiteId"

# AppOffline stops the app while its files are replaced.
& $msdeploy '-verb:sync' "-source:contentPath=$PublishDir" "-dest:contentPath=$SiteId,computerName=$url,userName=$SiteId,password=$password,authtype=Basic,includeAcls=False" '-enableRule:AppOffline'
if ($LASTEXITCODE -ne 0) {
    throw 'Web Deploy failed.'
}
