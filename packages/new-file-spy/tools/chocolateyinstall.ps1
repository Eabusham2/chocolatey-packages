$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$packageArgs = @{
  PackageName    = $env:ChocolateyPackageName
  UnzipLocation  = $toolsDir
  Url64bit       = 'https://github.com/Eabusham2/New-File-spy/releases/download/v0.1.1/FileSpy-0.1.1-windows-x64.zip'
  Checksum64     = 'ab29143ec961f5cd7a4d3f4b31c1b1099b5dc084b83828f8ddd32e81618fd27e'
  ChecksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# Only the app's own programs get commands; helper executables in the archive do not.
$keep = @('FileSpy.exe', 'filespy-cli.exe')
Get-ChildItem -Path $toolsDir -Filter *.exe -Recurse |
  Where-Object { $keep -notcontains $_.FullName.Substring($toolsDir.Length).TrimStart('\') } |
  ForEach-Object { New-Item -Path "$($_.FullName).ignore" -ItemType File -Force | Out-Null }

$exe = Join-Path $toolsDir 'FileSpy.exe'
# Desktop app: the shim should return right away instead of waiting for it to exit.
Set-Content -Path "$exe.gui" -Value '' -Encoding Ascii

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'FileSpy.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe
