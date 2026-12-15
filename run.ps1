<#
.SYNOPSIS
    Windows runner for Cron Scanner. Creates a virtual environment if possible, installs requirements, and runs the scanner.

.EXAMPLE
    # Install dependencies (venv if available, else user site) and exit
    ./run.ps1 -Install

    # Run with a crontab file (required on Windows)
    ./run.ps1 -File .\sample_crontab_windows.txt

    # Open the desktop GUI (optionally with a crontab file preselected)
    ./run.ps1 -Gui
    ./run.ps1 -Gui -File .\sample_crontab_windows.txt

    # Run with explicit options
    ./run.ps1 -File sample_crontab.txt -TimeSpan 2d -Format csv
    ./run.ps1 -File sample_crontab.txt -StartTime 2025-01-01 -EndTime 2025-01-07 -Format json -Output output.json

.NOTES
    - This script does not require manual activation of the virtual environment.
    - If a venv cannot be created, it falls back to user-level pip installation and adjusts PYTHONPATH.
#>

[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Run,
    [switch]$Uninstall,
    [switch]$Gui,
    [string]$File,
    [string]$StartTime,
    [string]$EndTime,
    [string]$TimeSpan,
    [ValidateSet('csv','json','xlsx','text','pdf','md','markdown')]
    [string]$Format = 'csv',
    [string]$Output
)

$ErrorActionPreference = 'Stop'

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ProjectDir 'venv-windows'
$VenvPython = Join-Path $VenvDir 'Scripts/python.exe'

function ConvertTo-AbsolutePath {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $Path }
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
}

$File = ConvertTo-AbsolutePath $File
$Output = ConvertTo-AbsolutePath $Output

function Test-NativeCommand {
    param(
        [string]$Path,
        [string[]]$Arguments
    )
    if (-not $Path -or -not (Test-Path -LiteralPath $Path)) { return $false }

    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $Path @Arguments *> $null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
}

function Test-PythonExecutable {
    param(
        [string]$Path,
        [switch]$BaseOnly
    )
    $versionCheck = 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
    if ($BaseOnly) {
        $versionCheck = 'import sys; sys.exit(0 if sys.version_info >= (3, 11) and sys.prefix == sys.base_prefix else 1)'
    }
    return Test-NativeCommand -Path $Path -Arguments @('-c', $versionCheck)
}

function Initialize-Python {
    $pythonCandidates = [System.Collections.Generic.List[string]]::new()

    try {
        py -0p 2>$null | ForEach-Object {
            if ($_ -match '([A-Za-z]:\\.*\\python\.exe)\s*$') {
                [void]$pythonCandidates.Add($Matches[1])
            }
        }
    } catch { }

    try {
        where.exe python 2>$null | ForEach-Object {
            if ($_) { [void]$pythonCandidates.Add($_.Trim()) }
        }
    } catch { }

    try {
        (Get-Command python -All -ErrorAction Stop).Source | ForEach-Object {
            if ($_) { [void]$pythonCandidates.Add($_) }
        }
    } catch { }

    Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe", 'C:\Program Files\Python*\python.exe', 'C:\Python*\python.exe' -ErrorAction SilentlyContinue | ForEach-Object {
        [void]$pythonCandidates.Add($_.FullName)
    }

    $script:PythonExe = $pythonCandidates |
        Where-Object { $_ } |
        Select-Object -Unique |
        Where-Object { Test-PythonExecutable $_ -BaseOnly } |
        Select-Object -First 1

    if (-not $script:PythonExe) {
        Write-Error 'A working Python 3.11 or newer executable was not found. Install Python 3 or repair the Python launcher and try again.'
    }
}

function Invoke-Py {
    param([string[]]$PyArgList)
    & $script:PythonExe @PyArgList
}

function Assert-NativeSuccess {
    param([string]$Action)
    if ($LASTEXITCODE -ne 0) {
        Write-Error "$Action failed with exit code $LASTEXITCODE."
    }
}

$UseVenv = $true

function Setup-Venv {
    param([string]$Dir)
    if (Test-Path -LiteralPath $Dir) {
        if (-not (Test-PythonExecutable $VenvPython)) {
            Write-Warning 'Existing virtual environment is incomplete or points to a missing Python. Recreating it.'
            Remove-Item -LiteralPath $Dir -Recurse -Force
        }
    }

    if (-not (Test-Path -LiteralPath $Dir)) {
        Write-Host 'Creating virtual environment...' -ForegroundColor Cyan
        try {
            Invoke-Py @('-m','venv', $Dir)
            Assert-NativeSuccess 'Virtual environment creation'
        } catch {
            Write-Warning 'Could not create a virtual environment (python venv module may be missing). Falling back to user-level installs.'
            if (Test-Path -LiteralPath $Dir) { Remove-Item -LiteralPath $Dir -Recurse -Force }
            $script:UseVenv = $false
        }
    }

    if ($script:UseVenv -and -not (Test-PythonExecutable $VenvPython)) {
        Write-Warning 'Virtual environment appears incomplete. Falling back to user-level installs.'
        if (Test-Path -LiteralPath $Dir) { Remove-Item -LiteralPath $Dir -Recurse -Force }
        $script:UseVenv = $false
    }
}

function Ensure-Pip {
    if ($script:UseVenv) {
        if (-not (Test-NativeCommand -Path $VenvPython -Arguments @('-m','pip','--version'))) {
            Write-Host 'Bootstrapping pip with ensurepip...' -ForegroundColor Cyan
            & $VenvPython -m ensurepip --upgrade
            Assert-NativeSuccess 'Bootstrapping pip'
            if (-not (Test-NativeCommand -Path $VenvPython -Arguments @('-m','pip','--version'))) {
                Write-Error 'pip is unavailable in the virtual environment.'
            }
        }
    } else {
        if (-not (Test-NativeCommand -Path $script:PythonExe -Arguments @('-m','pip','--version'))) {
            Write-Host 'Bootstrapping pip with ensurepip...' -ForegroundColor Cyan
            if (-not (Test-NativeCommand -Path $script:PythonExe -Arguments @('-m','ensurepip','--upgrade'))) {
                Write-Error 'Failed to bootstrap pip automatically. Please install pip and re-run.'
            }
            if (-not (Test-NativeCommand -Path $script:PythonExe -Arguments @('-m','pip','--version'))) {
                Write-Error 'pip is unavailable for the selected Python interpreter.'
            }
        }
    }
}

function Install-Requirements {
    if ($script:UseVenv) {
        Write-Host 'Installing requirements into virtual environment...' -ForegroundColor Cyan
        & $VenvPython -m pip install -r (Join-Path $ProjectDir 'requirements.txt')
        Assert-NativeSuccess 'Installing requirements'
    } else {
        Write-Host 'Installing requirements into user site-packages...' -ForegroundColor Cyan
        Invoke-Py @('-m','pip','install','--user','-r', (Join-Path $ProjectDir 'requirements.txt'))
        Assert-NativeSuccess 'Installing requirements'

        $userSiteOutput = Invoke-Py @('-c','import site; print(site.getusersitepackages())')
        Assert-NativeSuccess 'Locating the Python user site-packages directory'
        $userSite = ($userSiteOutput | Select-Object -First 1)
        if ($userSite) {
            $userSite = $userSite.Trim()
            if ($userSite) {
                $env:PYTHONPATH = if ($env:PYTHONPATH) { "$userSite;$($env:PYTHONPATH)" } else { $userSite }
            }
        }
    }
}

function Run-Scanner {
    $argsList = @()
    if ($File)      { $argsList += @('--file', $File) }
    if ($StartTime) { $argsList += @('--start-time', $StartTime) }
    if ($EndTime)   { $argsList += @('--end-time', $EndTime) }
    if ($TimeSpan)  { $argsList += @('--time-span', $TimeSpan) }
    if ($Format)    { $argsList += @('--format', $Format.ToLowerInvariant()) }
    if ($Output)    { $argsList += @('--output', $Output) }

    if ($script:UseVenv) {
        & $VenvPython -m cron_scanner.scanner @argsList
    } else {
        $fullArgs = @('-m','cron_scanner.scanner') + $argsList
        Invoke-Py $fullArgs
    }
}

function Run-Gui {
    $argsList = @()
    if ($File) { $argsList += @('--file', $File) }
    if ($script:UseVenv) {
        & $VenvPython -m cron_scanner.gui @argsList
    } else {
        $fullArgs = @('-m','cron_scanner.gui') + $argsList
        Invoke-Py $fullArgs
    }
}

function Cleanup-Venv {
    if (Test-Path -LiteralPath $VenvDir) {
        Write-Host 'Removing virtual environment...' -ForegroundColor Yellow
        Remove-Item -LiteralPath $VenvDir -Recurse -Force
        Write-Host 'Virtual environment removed.' -ForegroundColor Green
    } else {
        Write-Host 'Virtual environment not found. Nothing to remove.' -ForegroundColor Yellow
    }
}

if (-not $Install -and -not $Run -and -not $Uninstall -and -not $Gui) {
    $Run = $true
}

$exitCode = 0
if ($Install) {
    Initialize-Python
    Setup-Venv -Dir $VenvDir
    Ensure-Pip
    Install-Requirements
    Write-Host "Installation complete. Run './run.ps1' to start the cron scanner." -ForegroundColor Green
} elseif ($Uninstall) {
    Cleanup-Venv
} elseif ($Gui) {
    Initialize-Python
    Setup-Venv -Dir $VenvDir
    Ensure-Pip
    Install-Requirements
    $env:PYTHONPATH = "$ProjectDir$(if ($env:PYTHONPATH) { ";$env:PYTHONPATH" })"
    Run-Gui
    $exitCode = $LASTEXITCODE
} elseif ($Run) {
    if (-not $File) {
        Write-Error '-File is required on Windows because there is no crontab command.'
    }
    Initialize-Python
    Setup-Venv -Dir $VenvDir
    Ensure-Pip
    Install-Requirements
    $env:PYTHONPATH = "$ProjectDir$(if ($env:PYTHONPATH) { ";$env:PYTHONPATH" })"
    Run-Scanner
    $exitCode = $LASTEXITCODE
}

exit $exitCode
