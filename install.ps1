# Installs dependencies, creates Startup + Desktop shortcuts, and launches the tray app.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $here 'fn_tray.pyw'

$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python) { throw 'Python 3 not found on PATH. Install it from python.org (tick "Add to PATH").' }
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'

Write-Host 'Installing dependencies...'
& $python -m pip install --user --quiet -r (Join-Path $here 'requirements.txt')

$ws = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('Desktop'))) {
    $lnk = $ws.CreateShortcut((Join-Path $dir 'MX Keys Fn Toggle.lnk'))
    $lnk.TargetPath = $pythonw
    $lnk.Arguments = "`"$script`""
    $lnk.WorkingDirectory = $here
    $lnk.Description = 'Tray toggle for MX Keys Fn-lock'
    $lnk.Save()
    Write-Host "Shortcut created: $dir"
}

Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*fn_tray.pyw*' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Process -FilePath $pythonw -ArgumentList "`"$script`"" -WorkingDirectory $here
Write-Host 'Running. Look for the F / ♪ icon in the system tray.'
