$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe = Join-Path $toolsDir 'GameMode.exe'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  FileFullPath   = $exe
  Url64bit       = 'https://github.com/Eabusham2/game-mode/releases/download/v3.1.2/GameMode.exe'
  Checksum64     = '9f99d5a2042169e756fae23370bb95026837665b7f8d7d439a746724e2aaf0c2'
  ChecksumType64 = 'sha256'
}
Get-ChocolateyWebFile @packageArgs

# Desktop app: the shim should return right away instead of waiting for it to exit.
Set-Content -Path "$exe.gui" -Value '' -Encoding Ascii

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'GameMode.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
