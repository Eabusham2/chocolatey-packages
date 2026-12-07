$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/MaxPrioGames/releases/download/v1.0.3/MaxPrioGames-1.0.3-windows-x64-setup.exe'
  checksum64     = '57bbcbb5044af9ba9ec95ca36e3ddc53f97f15fa5a8373237d61f0fbd3e39e90'
  checksumType64 = 'sha256'
  softwareName   = 'MaxPrioGames*'
  silentArgs     = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
