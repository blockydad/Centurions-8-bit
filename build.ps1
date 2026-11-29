[CmdletBinding()]
param(
    [switch]$RunAltirra,
    [switch]$Pal,
    [string]$FastBasicPath = "C:\Tools\fastbasic\fb.exe",
    [string]$AltirraPath = "C:\Tools\Altirra\Altirra64.exe"
)

$ErrorActionPreference = "Stop"
$StartTime = Get-Date

if (Test-Path .\VERSION) {
    Write-Host ("Build tag: {0}" -f (Get-Content .\VERSION -Raw).Trim()) -ForegroundColor Cyan
}

function Resolve-Tool {
    param([string]$Explicit, [string[]]$Names)
    if ($Explicit -and (Test-Path $Explicit)) { return (Resolve-Path $Explicit).Path }
    foreach ($n in $Names) {
        $cmd = Get-Command $n -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

$PythonExe = Resolve-Tool "" @("python.exe", "py.exe")
if (-not $PythonExe) { throw "Python 3 not found in PATH." }

$FbExe = Resolve-Tool $FastBasicPath @("fb.exe")
if (-not $FbExe) { throw "FastBasic cross-compiler not found. Check -FastBasicPath." }

# Integer target is REQUIRED: the fixed-point physics relies on integer
# division; the default floating-point target makes every position fractional.
$FbArgs = @("-t:atari-int")

Write-Host "`n[1/4] Generating assets..." -ForegroundColor Cyan
& $PythonExe tools\build_assets.py
if ($LASTEXITCODE -ne 0) { throw "Asset generation failed." }

Write-Host "`n[2/4] Compiling engine\centurions.bas ..." -ForegroundColor Cyan
$xex = Join-Path $PWD "engine\centurions.xex"
if (Test-Path $xex) { Remove-Item $xex -Force }

& $FbExe $FbArgs "engine\centurions.bas"
if ($LASTEXITCODE -ne 0) { throw "FastBasic compile failed. Fix the reported line - do not patch around it." }

if (-not (Test-Path $xex)) {
    # Some FastBasic versions emit next to the CWD or source dir; find it.
    $found = Get-ChildItem -Path ., .\engine -Filter "centurions.xex" -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($found) { $xex = $found.FullName } else {
        throw "centurions.xex not produced - build must fail loudly, never continue silently."
    }
}
$size = (Get-Item $xex).Length
if ($size -lt 1024) { throw "centurions.xex is only $size bytes - suspiciously small." }

# Title verification includes the instruction-level boot check, which runs
# the compiled engine - it must see the binary from THIS build, not a stale
# one from the previous run.
& $PythonExe tools\verify_title.py
if ($LASTEXITCODE -ne 0) { throw "Title verification failed." }

Write-Host "`n[3/4] Building cartridge..." -ForegroundColor Cyan
& $PythonExe tools\build_cart.py
if ($LASTEXITCODE -ne 0) { throw "Cart build failed." }
& $PythonExe tools\verify_cart.py
if ($LASTEXITCODE -ne 0) { throw "Cart verification failed." }
$cart = Join-Path $PWD "centurions.car"

Write-Host "`n[4/4] Done." -ForegroundColor Cyan
$Elapsed = ((Get-Date) - $StartTime).TotalSeconds
Write-Host ("BUILD SUCCEEDED in {0:N2}s -> {1} ({2} bytes) + centurions.car" -f $Elapsed, $xex, $size) -ForegroundColor Green

if ($RunAltirra) {
    $AltirraExe = Resolve-Tool $AltirraPath @("Altirra64.exe", "Altirra.exe")
    if (-not $AltirraExe) { Write-Warning "Altirra not found; built but not launched." }
    else {
        $mode = if ($Pal) { "/pal" } else { "/ntsc" }
        if (Test-Path $cart) {
            Start-Process -FilePath $AltirraExe -ArgumentList "/hardware:800xl /memsize:64K $mode `"$cart`""
        } else {
            Start-Process -FilePath $AltirraExe -ArgumentList "/hardware:800xl /memsize:64K $mode `"$xex`""
        }
    }
}
