# Close GameMode so its files can be replaced or removed.
Get-Process -Name 'GameMode' -ErrorAction SilentlyContinue | Stop-Process -Force
