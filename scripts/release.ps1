#requires -Version 7
param([switch]$Online,[string]$StageBase='')
$ErrorActionPreference='Stop'
$src=(Resolve-Path "$PSScriptRoot/..").Path
$root=Join-Path $src ('.runtime/r-'+[guid]::NewGuid().ToString('N').Substring(0,10))
New-Item -ItemType Directory $root | Out-Null
Write-Output $root
function Get-SourceFiles([string]$base,[string]$prefix='') {
    foreach($file in Get-ChildItem -Force -LiteralPath $base) {
        if ($file.PSIsContainer -and $file.Name -in '.tools','.venv','__pycache__','.pytest_cache','node_modules','.runtime','vendor','dist','.git'){continue}
        if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked path $file"}
        if ($file.PSIsContainer) { Get-SourceFiles $file.FullName ($prefix+$file.Name+'/');continue }
        if ($file.Name -like '*.log' -or $file.Name -like '*.sqlite*' -or $file.Name -like '.env*'){continue}
        if ($file.Extension -notin '.csv','.jsx','.py','.manifest','.in','.toml','.sol','.ts','.tsx','.js','.mjs','.css','.html','.md','.ps1','.bat','.sh','.png','.lock','.json','.gitignore','.txt','.yml','.yaml','.xml' -and $file.Name -notin 'LICENSE','.gitignore'){throw "Review unexpected artifact $file"}
        $prefix+$file.Name
    }
}
function Get-Manifest([string]$base){
    [string[]]$names=Get-SourceFiles $base
    [array]::Sort($names,[StringComparer]::Ordinal)
    foreach($name in $names){
        $hash=(Get-FileHash -LiteralPath (Join-Path $base $name) -Algorithm SHA256).Hash
        "$hash  $name"
    }
}
$before=Get-Manifest $src
$before | Set-Content "$root/before.sha256" -Encoding utf8NoBOM
function Write-SourceZip([string]$output) {
    $zip=[IO.Compression.ZipFile]::Open($output,[IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($line in $before) {
            $name=$line.Substring(66)
            $entry=$zip.CreateEntry($name,[IO.Compression.CompressionLevel]::NoCompression)
            $entry.LastWriteTime=[DateTimeOffset]::new(2000,1,1,0,0,0,[TimeSpan]::Zero)
            $entry.ExternalAttributes=0
            $stream=$entry.Open()
            try {$stream.Write([IO.File]::ReadAllBytes((Join-Path $src $name)))} finally {$stream.Dispose()}
        }
    } finally {$zip.Dispose()}
}
function Invoke-Stage([string]$name,[string]$program,[string[]]$arguments,[string]$failure='') {
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $lines=& $program @arguments 2>&1
    $code=$LASTEXITCODE
    $lines | Set-Content "$root/$name.log"
    $record=[ordered]@{stage=$name;command="$program $arguments";exit=$code;ms=$timer.ElapsedMilliseconds;expectedFailure=$failure}
    $record|ConvertTo-Json -Compress|Add-Content "$root/commands.jsonl"
    Write-Output "$name exit=$code ms=$($record.ms)"
    if ($name.EndsWith('-fast') -and $record.ms -ge 60000){throw "Fast verification exceeded budget in $name"}
    if (($failure -and (!$code -or ($lines -join ' ') -notmatch $failure)) -or (!$failure -and $code)){
        $lines|Select-Object -Last 8|ForEach-Object {Write-Output "$_"}
        throw "Unexpected outcome $name"
    }
}
Write-SourceZip "$root/curves.zip"
Write-SourceZip "$root/repeat.zip"
$hash=(Get-FileHash "$root/curves.zip").Hash
if ($hash -ne (Get-FileHash "$root/repeat.zip").Hash){throw 'Zip mismatch'}
"$hash  curves.zip"|Set-Content "$root/zip.sha256"
$stage=$root
if ($StageBase) {
    $stage=Join-Path (Resolve-Path $StageBase).Path ('.test-'+(Split-Path $root -Leaf))
    New-Item -ItemType Directory $stage | Out-Null
    (Split-Path $stage -Leaf)|Set-Content "$root/staging.txt"
}
$cache="$src/.tools"
$archive=(Get-Content runtime.windows-x64.manifest -First 1).Split('|')[0]
foreach ($mode in 'missing','altered','online','offline') {
    if ($mode -eq 'online' -and !$Online){continue}
    $folder=Join-Path $stage "$mode café"
    [IO.Compression.ZipFile]::ExtractToDirectory("$root/curves.zip",$folder)
    if (Compare-Object $before (Get-Manifest $folder)){throw 'Extraction mismatch'}
    Push-Location $folder
    try {
        if ($mode -eq 'missing'){Invoke-Stage $mode ./setup.bat @('offline') 'Missing Python archive';continue}
        if ($mode -eq 'altered'){
            New-Item -ItemType Directory .tools/cache/runtime|Out-Null
            Set-Content ".tools/cache/runtime/$archive" 'invalid test bytes'
            Invoke-Stage $mode ./setup.bat @('offline') 'Python checksum mismatch'
            continue
        }
        if ($mode -eq 'offline'){
            New-Item -ItemType Directory .tools|Out-Null
            Copy-Item -LiteralPath "$cache/cache" -Destination .tools -Recurse
            Copy-Item "$cache/node-v24.22.3-win-x64.zip" .tools
            New-Item -ItemType Directory .tools/npm | Out-Null
            Copy-Item "$cache/npm/_cacache" .tools/npm -Recurse
        }
        Invoke-Stage "$mode-setup" ./setup.bat @($mode)
        Invoke-Stage "$mode-fast" ./verify.bat @('fast')
        Invoke-Stage "$mode-full" ./verify.bat @('full')
        $after=Get-Manifest $folder
        $after|Set-Content "$root/$mode-after.sha256"
        if (Compare-Object $before $after){throw "Source changed during $mode"}
        if ($mode -eq 'online'){$cache="$folder/.tools"}
    } finally {Pop-Location}
}
$original=Get-Manifest $src
$original|Set-Content "$root/after.sha256"
if (Compare-Object $before $original){throw 'Original source changed'}
Write-Output "PASS $($before.Count) files, deterministic ZIP $hash"
