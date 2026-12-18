import os
import subprocess
from app.config import LAUNCHER, LOGOS, ROOT, SHORTCUT_NAME


def ensure_desktop_shortcut() -> None:
    if os.name != "nt":
        return
    # Pass paths via environment, not via executable PowerShell source.
    env = dict(os.environ, EXTREME_TARGET=str(LAUNCHER), EXTREME_ROOT=str(ROOT),
               EXTREME_ICON=str(LOGOS / "Logo_2.ico"), EXTREME_LINK=SHORTCUT_NAME)
    script = r"""
$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (-not $desktop) { throw 'Desktop directory is unavailable.' }
$shell = New-Object -ComObject WScript.Shell
$path = Join-Path $desktop ($env:EXTREME_LINK + '.lnk')
$link = $shell.CreateShortcut($path)
if ((-not (Test-Path -LiteralPath $path)) -or
    ($link.TargetPath -ne $env:EXTREME_TARGET) -or
    ($link.WorkingDirectory -ne $env:EXTREME_ROOT) -or
    (($link.IconLocation -replace ',\s*0$', ',0') -ne ($env:EXTREME_ICON + ',0'))) {
    $link.TargetPath = $env:EXTREME_TARGET
    $link.WorkingDirectory = $env:EXTREME_ROOT
    $link.IconLocation = $env:EXTREME_ICON + ',0'
    $link.Description = 'ExTREME_TOOLBOX'
    $link.Save()
}
"""
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                   env=env, check=True, timeout=30, capture_output=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
