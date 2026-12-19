$ErrorActionPreference = 'Stop'
$installDir = Join-Path (Get-ToolsLocation) 'SmartAI'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  UnzipLocation  = $installDir
  Url64bit       = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.1/SmartAI-Windows-x86_64-portable.zip'
  Checksum64     = '16d98433d2d4c48426847459a72bec380643c88ed68c96502e5e62c47321e8bc'
  ChecksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

$app = Join-Path $installDir 'SmartAI-Windows'
$exe = Join-Path $app 'SmartAI.exe'
Install-BinFile -Name 'smartai' -Path $exe -UseStart
$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Smart AI Studio.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe -WorkingDirectory $app
Write-Host "Smart AI Studio is installed in $app. Models and chats are kept there across upgrades."
