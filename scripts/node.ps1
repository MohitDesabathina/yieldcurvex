param([ValidateSet('online','offline')][string]$Mode='online')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$name='node-v24.22.3-win-x64'
$expected=((Get-Content node.lock | Where-Object { $_.EndsWith("$name.zip") }) -split ' ')[0]
New-Item -ItemType Directory -Force .tools | Out-Null
$file=".tools/$name.zip"
if (!(Test-Path $file)) {
    if ($Mode -eq 'offline'){throw 'Missing Node archive'}
    $ProgressPreference='SilentlyContinue'
    Invoke-WebRequest "https://nodejs.org/dist/v24.22.3/$name.zip" -UseBasicParsing -OutFile $file
}
if ((Get-FileHash $file).Hash -ne $expected){throw 'Node checksum mismatch'}
if (!(Test-Path ".tools/$name")){
    # Extract relative to the tool directory to avoid Windows PowerShell's legacy path limit.
    Push-Location .tools
    try {
        & "$env:SystemRoot/System32/tar.exe" -xf "$name.zip"
        if($LASTEXITCODE){throw 'Node extraction failed'}
    } finally {Pop-Location}
}
$env:PATH="$PSScriptRoot\.tools\$name;$env:PATH"
$env:npm_config_cache="$PSScriptRoot\.tools\npm"
$env:CI='true'
$env:HARDHAT_DISABLE_TELEMETRY_PROMPT='true'
if ((& ".tools/$name/node.exe" --version) -ne 'v24.22.3'){throw 'Invalid Node'}
Write-Output 'Node v24.22.3 ready'
