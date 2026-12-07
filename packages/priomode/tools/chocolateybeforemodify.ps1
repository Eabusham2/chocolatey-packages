# Close PrioMode so its files can be replaced or removed.
Get-Process -Name 'PrioMode' -ErrorAction SilentlyContinue | Stop-Process -Force
