# Close FileSpy so its files can be replaced or removed.
Get-Process -Name 'FileSpy' -ErrorAction SilentlyContinue | Stop-Process -Force
