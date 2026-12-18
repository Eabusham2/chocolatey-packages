# Close Mangum SI so its files can be replaced or removed.
Get-Process -Name 'Mangum SI' -ErrorAction SilentlyContinue | Stop-Process -Force
