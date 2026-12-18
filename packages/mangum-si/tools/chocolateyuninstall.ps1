$ErrorActionPreference = 'Stop'

[array]$keys = Get-UninstallRegistryKey -SoftwareName 'Mangum SI*'
if ($keys.Count -eq 1) {
  # The uninstall string is a quoted path, sometimes followed by /allusers.
  $command = $keys[0].UninstallString
  if ($command -match '^\s*"([^"]+)"\s*(.*)$') { $file = $Matches[1]; $extra = $Matches[2] }
  else { $file = $command; $extra = '' }
  $silentArgs = "$extra /S".Trim()
  Uninstall-ChocolateyPackage -PackageName $env:ChocolateyPackageName -FileType 'exe' `
    -SilentArgs $silentArgs -File $file -ValidExitCodes @(0)
} elseif ($keys.Count -eq 0) {
  Write-Warning 'Mangum SI is already uninstalled.'
} else {
  Write-Warning "$($keys.Count) matches found for Mangum SI; uninstall it from Windows Settings instead."
}
