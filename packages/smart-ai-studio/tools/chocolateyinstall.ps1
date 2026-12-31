$ErrorActionPreference = 'Stop'
$installDir = Join-Path (Get-ToolsLocation) 'SmartAI'

# GitHub limits a release file to 2 GB, so larger builds are published in parts.
# scripts/update.py rewrites this block for each release.
# BEGIN RELEASE FILES
$archiveSha256 = '31b3e85564ca6904dd5e8a1da4a3ad6d1d4878c7fdcb0e9689e1d82983ea5232'
$parts = @(
  @{ Url = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.19/SmartAI-Windows-x86_64-portable.zip.part000'; Sha256 = '6ca095e161daa9a07a4fc8dd13d812f9053436a4030f089e3be61fdbd5fd117e' }
  @{ Url = 'https://github.com/Eabusham2/smart-ai-studio/releases/download/v2.3.19/SmartAI-Windows-x86_64-portable.zip.part001'; Sha256 = '80334410302f6da6bd6d8d1fad36f2747ebeb6c35eb653762f32558dba652e09' }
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
  if ((Get-FileHash -Path $zip -Algorithm SHA256).Hash -ne $archiveSha256) {
    throw 'The joined Smart AI Studio archive does not match its published checksum.'
  }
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
