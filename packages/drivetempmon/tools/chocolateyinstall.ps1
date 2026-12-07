$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/DriveTempMon/releases/download/v1.0.3/DriveTempMon-1.0.3-windows-x64-setup.exe'
  checksum64     = '5fcd3842d78bb16ed3b797959afa553985554cd4831f810371b2180ee224eb9d'
  checksumType64 = 'sha256'
  softwareName   = 'DriveTempMon*'
  silentArgs     = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
