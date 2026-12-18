$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'GameMode.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
