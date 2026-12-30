param(
    [Parameter(Mandatory)][string]$Server,
    [Parameter(Mandatory)][string]$Weights,
    [ValidateSet('title-search', 'click-3071')][string]$Case = 'title-search',
    [ValidateSet('full', 'none')][string]$Feedback = 'full',
    [string]$ClickSource,
    [ValidateRange(1, 30)][int]$MaxSteps = 10,
    [ValidateRange(1024, 65535)][int]$Port = 18184,
    [string]$Runs = (Join-Path $PSScriptRoot 'runs')
)

$ErrorActionPreference = 'Stop'
$serverFile = Get-Item -LiteralPath $Server
$modelFile = Get-Item -LiteralPath $Weights
$runsDir = New-Item -ItemType Directory -Force -Path $Runs
$address = "http://127.0.0.1:$Port"
$modelName = $modelFile.BaseName
$token = [Guid]::NewGuid().ToString('N')
$logTag = [Guid]::NewGuid().ToString('N').Substring(0, 8)
$arguments = @(
    '--model', ('"{0}"' -f $modelFile.FullName),
    '--alias', ('"{0}"' -f $modelName),
    '--host', '127.0.0.1', '--port', $Port,
    '--ctx-size', '4096', '--parallel', '1', '--n-gpu-layers', '0',
    '--api-key', $token
)
$agentArgs = @(
    '-u', '-B', (Join-Path $PSScriptRoot 'agent.py'), '--base-url', "$address/v1",
    '--model', $modelName, '--case', $Case, '--feedback', $Feedback,
    '--max-steps', $MaxSteps, '--runs', $runsDir.FullName
)
if ($ClickSource) {
    $agentArgs += @('--click-source', $ClickSource)
}
$stderr = Join-Path $runsDir.FullName "$logTag-server.stderr.log"
$stdout = Join-Path $runsDir.FullName "$logTag-server.stdout.log"
$launch = @{
    FilePath = $serverFile.FullName
    ArgumentList = $arguments
    WorkingDirectory = $serverFile.DirectoryName
    WindowStyle = 'Hidden'
    PassThru = $true
    RedirectStandardOutput = $stdout
    RedirectStandardError = $stderr
}
$serverProcess = Start-Process @launch
$previousToken = $env:PROJECT_ONE_MODEL_TOKEN
try {
    $ready = $false
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        if ($serverProcess.HasExited) { throw "The local inference process exited. See $stderr" }
        $health = $null
        try {
            $health = Invoke-RestMethod -Uri "$address/health" -TimeoutSec 2 -Headers @{Authorization = "Bearer $token"}
        } catch {}
        if ($health.status -eq 'ok') {
            $ready = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "The local inference service did not become ready. See $stderr" }
    $env:PROJECT_ONE_MODEL_TOKEN = $token
    python @agentArgs
    exit $LASTEXITCODE
} finally {
    $env:PROJECT_ONE_MODEL_TOKEN = $previousToken
    if (-not $serverProcess.HasExited) { Stop-Process -InputObject $serverProcess }
}
