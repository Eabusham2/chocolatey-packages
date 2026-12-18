$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'FileSpy.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
