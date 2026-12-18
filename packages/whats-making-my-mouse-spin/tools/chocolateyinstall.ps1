$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe = Join-Path $toolsDir 'mouse_spin.exe'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  FileFullPath   = $exe
  Url64bit       = 'https://github.com/Eabusham2/whats-making-my-mouse-spin/releases/download/v1.1.0/mouse_spin.exe'
  Checksum64     = 'bd9e0c435ff32abf1c43dedd4aba340a787c2e8ceb6c8df84e8515e46912abfd'
  ChecksumType64 = 'sha256'
}
Get-ChocolateyWebFile @packageArgs

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'What''s Making My Mouse Spin.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
