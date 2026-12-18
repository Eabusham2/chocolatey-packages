$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Task Priority Memory.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
