# Close Task Priority Memory so its files can be replaced or removed.
Get-Process -Name 'TaskPrioMemory' -ErrorAction SilentlyContinue | Stop-Process -Force
