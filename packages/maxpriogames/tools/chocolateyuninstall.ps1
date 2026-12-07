$ErrorActionPreference = 'Stop'

[array]$keys = Get-UninstallRegistryKey -SoftwareName 'MaxPrioGames*'
if ($keys.Count -eq 1) {
  Uninstall-ChocolateyPackage -PackageName $env:ChocolateyPackageName -FileType 'exe' `
    -SilentArgs '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' `
    -File $keys[0].UninstallString.Trim('"') -ValidExitCodes @(0)
} elseif ($keys.Count -eq 0) {
  Write-Warning 'MaxPrioGames is already uninstalled.'
} else {
  Write-Warning "$($keys.Count) matches found for MaxPrioGames; uninstall it from Windows Settings instead."
}
