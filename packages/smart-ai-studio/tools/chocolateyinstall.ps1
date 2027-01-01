$ErrorActionPreference = 'Stop'
$installDir = Join-Path (Get-ToolsLocation) 'SmartAI'

# GitHub limits a release file to 2 GB, so larger builds are published in parts.
# scripts/update.py rewrites this block for each release.
# BEGIN RELEASE FILES
$archiveSha256 = '309060b9246347ee464025e349cb03ea27bc6315898692fda91e6d7b4d8f4a03'
$parts = @(
  @{ Url = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.20/SmartAI-Windows-x86_64-portable.zip'; Sha256 = '309060b9246347ee464025e349cb03ea27bc6315898692fda91e6d7b4d8f4a03' }
)
# END RELEASE FILES

$work = Join-Path $env:TEMP "smart-ai-studio-$env:ChocolateyPackageVersion"
New-Item -Path $work -ItemType Directory -Force | Out-Null
try {
  # Download each part, check it and append it to the archive.
  $zip = Join-Path $work 'SmartAI.zip'
  $archive = [IO.File]::Open($zip, 'Create', 'Write', 'None')
  try {
    for ($i = 0; $i -lt $parts.Count; $i++) {
      $file = Join-Path $work ('part{0:d3}' -f $i)
      Get-ChocolateyWebFile -PackageName $env:ChocolateyPackageName -FileFullPath $file `
        -Url64bit $parts[$i].Url -Checksum64 $parts[$i].Sha256 -ChecksumType64 'sha256' | Out-Null
      $part = [IO.File]::OpenRead($file)
      try { $part.CopyTo($archive) } finally { $part.Dispose() }
      Remove-Item -Path $file -Force
    }
  } finally {
    $archive.Dispose()
  }
  Get-ChecksumValid -File $zip -Checksum $archiveSha256 -ChecksumType 'sha256'
  Get-ChocolateyUnzip -FileFullPath $zip -Destination $installDir -PackageName $env:ChocolateyPackageName | Out-Null
} finally {
  Remove-Item -Path $work -Recurse -Force -ErrorAction SilentlyContinue
}

$app = Join-Path $installDir 'SmartAI-Windows'
$exe = Join-Path $app 'SmartAI.exe'
Install-BinFile -Name 'smartai' -Path $exe -UseStart
$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Smart AI Studio.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath $exe -WorkingDirectory $app
Write-Host "Smart AI Studio is installed in $app. Models and chats are kept there across upgrades."
