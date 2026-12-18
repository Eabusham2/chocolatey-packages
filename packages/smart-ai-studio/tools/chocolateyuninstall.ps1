$ErrorActionPreference = 'Stop'
$app = Join-Path (Join-Path (Get-ToolsLocation) 'SmartAI') 'SmartAI-Windows'

Uninstall-BinFile -Name 'smartai'
$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Smart AI Studio.lnk'
if (Test-Path $shortcut) { Remove-Item $shortcut -Force }

# Remove the program files but keep downloaded models, chats and settings.
$userData = @('data', 'preloaded_models', 'models', 'cache', 'caches', '.cache', '.env', 'logs', 'outputs', 'exports', 'artifacts', 'workspaces', 'custom_models.json', 'memory.db')
if (Test-Path $app) {
  Get-ChildItem -Path $app -Force | Where-Object { $userData -notcontains $_.Name } | Remove-Item -Recurse -Force
  if (Get-ChildItem -Path $app -Force) {
    Write-Host "Your Smart AI Studio models and data are still in $app. Delete that folder to remove them."
  } else {
    Remove-Item -Path (Split-Path -Parent $app) -Recurse -Force
  }
}
