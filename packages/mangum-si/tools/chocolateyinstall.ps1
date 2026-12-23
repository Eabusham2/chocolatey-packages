$ErrorActionPreference = 'Stop'

$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  url64bit       = 'https://github.com/Eabusham2/Mangum-SI/releases/download/v3.0.9/Mangum.SI-3.0.9-Windows-x64.exe'
  checksum64     = '54e6e50823d7894fddf3d50c9ea8cb09c62d53023b62c79ef115e3a8762cf1b5'
  checksumType64 = 'sha256'
  softwareName   = 'Mangum SI*'
  silentArgs     = '/S /allusers'
  validExitCodes = @(0)
}
Install-ChocolateyPackage @packageArgs
