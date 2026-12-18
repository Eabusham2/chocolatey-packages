# Close Smart AI Studio so its files can be replaced or removed.
Get-Process -Name 'SmartAI' -ErrorAction SilentlyContinue | Stop-Process -Force
