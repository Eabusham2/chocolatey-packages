$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe = Join-Path $toolsDir 'PrioMode.exe'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  FileFullPath   = $exe
  Url64bit       = 'https://github.com/Eabusham2/PrioMode/releases/download/v1.0.7/PrioMode-1.0.7-windows-x64.exe'
  Checksum64     = '82398f4af39f0cfd663afebc427bb38bb97186a01ca50afaf875f2e7dc9e9317'
  ChecksumType64 = 'sha256'
}
Get-ChocolateyWebFile @packageArgs

# Desktop app: the shim should return right away instead of waiting for it to exit.
Set-Content -Path "$exe.gui" -Value '' -Encoding Ascii

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'PrioMode.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
