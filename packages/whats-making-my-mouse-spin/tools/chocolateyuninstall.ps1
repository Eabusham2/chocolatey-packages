$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'What''s Making My Mouse Spin.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }
