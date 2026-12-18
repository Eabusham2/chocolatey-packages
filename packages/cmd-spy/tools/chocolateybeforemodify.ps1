# Close CMD-spy so its files can be replaced or removed.
Get-Process -Name 'CmdSpy' -ErrorAction SilentlyContinue | Stop-Process -Force
