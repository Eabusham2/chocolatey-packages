# Chocolatey packages for Eabusham2's apps

[![Update, pack and publish](https://github.com/Eabusham2/chocolatey-packages/actions/workflows/packages.yml/badge.svg)](https://github.com/Eabusham2/chocolatey-packages/actions/workflows/packages.yml)

| Package | Install | App |
| --- | --- | --- |
| `priomode` | `choco install priomode` | [PrioMode](https://github.com/Eabusham2/PrioMode): game mode, Realtime priority for games and saved per-program priorities in one tray app |
| `drivetempmon` | `choco install drivetempmon` | [DriveTempMon](https://github.com/Eabusham2/DriveTempMon): HDD and SSD temperature monitor with alerts |
| `maxpriogames` | `choco install maxpriogames` | [MaxPrioGames](https://github.com/Eabusham2/MaxPrioGames): Realtime priority and full CPU affinity for recognized games |

All three are x64 only and need Windows 10 1809 or later. The packages download the official release files from GitHub and check them against their SHA256 hashes; nothing is bundled here.

- **PrioMode** is a single portable executable. The package downloads it, adds a Start menu shortcut and a `priomode` command.
- **DriveTempMon** and **MaxPrioGames** run their silent Inno Setup installers, which install to Program Files and register startup.

## How it works

[`packages.yml`](.github/workflows/packages.yml) runs every 6 hours, on every push and on demand:

1. [`scripts/update.py`](scripts/update.py) checks each app's latest GitHub release and, if it is newer, updates the package's version, download URL and checksum from the release's `SHA256SUMS.txt`, then commits the change.
2. `choco pack` builds every package.
3. If the repository secret `CHOCO_API_KEY` is set, each package is pushed to the [Chocolatey Community Repository](https://community.chocolatey.org/). Versions that are already there are skipped.

New packages and new versions go through Chocolatey's automated checks and human moderation before they show up for everyone.

## License

[MIT](LICENSE). Each app has its own license in its repository.
