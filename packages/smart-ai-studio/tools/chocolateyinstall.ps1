$ErrorActionPreference = 'Stop'
$installDir = Join-Path (Get-ToolsLocation) 'SmartAI'

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  UnzipLocation  = $installDir
  Url64bit       = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.8/SmartAI-Windows-x86_64-portable.zip'
  Checksum64     = '72f5f903689813ed9fac92af535a7d77908d08cd33a56ee63be94419a3ee5643'
  ChecksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

$app = Join-Path $installDir 'SmartAI-Windows'
$exe = Join-Path $app 'SmartAI.exe'
Install-BinFile -Name 'smartai' -Path $exe -UseStart
$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Smart AI Studio.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe -WorkingDirectory $app
Write-Host "Smart AI Studio is installed in $app. Models and chats are kept there across upgrades."
