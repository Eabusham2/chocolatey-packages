$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/TempMountain/releases/download/v1.0.0/TempMountain-1.0.0-windows-x64-setup.exe'
  checksum64     = '7f15a2b65cb0b39fdcc0a14f957f4023c3b2ae010194c478627b64fd952e65bd'
  checksumType64 = 'sha256'
  softwareName   = 'TempMountain*'
  silentArgs     = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
