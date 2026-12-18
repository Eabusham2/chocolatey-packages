$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/Mangum-SI/releases/download/v3.0.8/Mangum.SI-3.0.8-Windows-x64.exe'
  checksum64     = '90dd1e6ca70aa07cabae14c0a8d38da0f6eb01a20870e5676720b9080a7f4c62'
  checksumType64 = 'sha256'
  softwareName   = 'Mangum SI*'
  silentArgs     = '/S /allusers'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
