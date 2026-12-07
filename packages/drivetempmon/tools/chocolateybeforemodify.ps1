# Close DriveTempMon so its files can be replaced or removed.
Get-Process -Name 'DriveTempMon' -ErrorAction SilentlyContinue | Stop-Process -Force
