$ErrorActionPreference = 'Stop'
$installDir = Join-Path (Get-ToolsLocation) 'SmartAI'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  UnzipLocation  = $installDir
  Url64bit       = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.0/SmartAI-Windows-x86_64-portable.zip'
  Checksum64     = '6ce68e4cab8fcbb664dffe8cd613a0e7d880e61471bbfaee1cd30edf88eac47f'
  ChecksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

$app = Join-Path $installDir 'SmartAI-Windows'
$exe = Join-Path $app 'SmartAI.exe'
Install-BinFile -Name 'smartai' -Path $exe -UseStart
$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Smart AI Studio.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe -WorkingDirectory $app
Write-Host "Smart AI Studio is installed in $app. Models and chats are kept there across upgrades."
