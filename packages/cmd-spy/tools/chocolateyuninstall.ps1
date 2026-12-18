$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'CMD-spy.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
