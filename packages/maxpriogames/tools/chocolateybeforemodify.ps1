# Close MaxPrioGames so its files can be replaced or removed.
Get-Process -Name 'MaxPrioGames' -ErrorAction SilentlyContinue | Stop-Process -Force
