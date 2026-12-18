$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  UnzipLocation  = $toolsDir
  Url64bit       = 'https://github.com/Eabusham2/CMD-spy/releases/download/v1.1.72/CmdSpy-1.1.72-win-x64.zip'
  Checksum64     = '3c2fdfb9d3ce477d32433031ed742c311c864b3facae74218defc24c43b6fb0d'
  ChecksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# Only the app's own programs get commands; helper executables in the archive do not.
$keep = @('CmdSpy.exe')
Get-ChildItem -Path $toolsDir -Filter *.exe -Recurse |
  Where-Object { $keep -notcontains $_.FullName.Substring($toolsDir.Length).TrimStart('\') } |
  ForEach-Object { New-Item -Path "$($_.FullName).ignore" -ItemType File -Force | Out-Null }

$exe = Join-Path $toolsDir 'CmdSpy.exe'
# Desktop app: the shim should return right away instead of waiting for it to exit.
Set-Content -Path "$exe.gui" -Value '' -Encoding Ascii

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'CMD-spy.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
