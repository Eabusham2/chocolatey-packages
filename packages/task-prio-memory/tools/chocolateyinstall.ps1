$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe = Join-Path $toolsDir 'TaskPrioMemory.exe'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  FileFullPath   = $exe
  Url64bit       = 'https://github.com/Eabusham2/task-prio-memory/releases/download/v1.1.0/TaskPrioMemory.exe'
  Checksum64     = 'ba932071893be1a37ac0bf982fec4d59d47427bffed6d72ca6375228a263105f'
  ChecksumType64 = 'sha256'
}
Get-ChocolateyWebFile @packageArgs

# Desktop app: the shim should return right away instead of waiting for it to exit.
Set-Content -Path "$exe.gui" -Value '' -Encoding Ascii

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Task Priority Memory.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
