# Close What's Making My Mouse Spin so its files can be replaced or removed.
Get-Process -Name 'mouse_spin' -ErrorAction SilentlyContinue | Stop-Process -Force
