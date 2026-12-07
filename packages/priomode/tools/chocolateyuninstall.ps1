$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'PrioMode.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
