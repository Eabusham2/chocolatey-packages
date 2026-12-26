$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/Mangum-SI/releases/download/v3.0.10/Mangum.SI-3.0.10-Windows-x64.exe'
  checksum64     = '31310b0b0f6a721c82989a5bb5d16f686efe3a003cd0abf34f00beb4dd6f31d0'
  checksumType64 = 'sha256'
  softwareName   = 'Mangum SI*'
  silentArgs     = '/S /allusers'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
