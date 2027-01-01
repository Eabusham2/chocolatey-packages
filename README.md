# Chocolatey packages for Eabusham2's apps

[![Update, pack and publish](https://github.com/Eabusham2/chocolatey-packages/actions/workflows/packages.yml/badge.svg)](https://github.com/Eabusham2/chocolatey-packages/actions/workflows/packages.yml)

| Package | Install | App |
| --- | --- | --- |
| `priomode` | `choco install priomode` | [PrioMode](https://github.com/Eabusham2/PrioMode): game mode, Realtime priority for games and saved per-program priorities in one tray app |
| `drivetempmon` | `choco install drivetempmon` | [DriveTempMon](https://github.com/Eabusham2/DriveTempMon): HDD and SSD temperature monitor with alerts |
| `tempmountain` | `choco install tempmountain` | [TempMountain](https://github.com/Eabusham2/TempMountain): live graph of where your CPU's temperature, watts or any other sensor spends its time |
| `maxpriogames` | `choco install maxpriogames` | [MaxPrioGames](https://github.com/Eabusham2/MaxPrioGames): Realtime priority and full CPU affinity for recognized games |
| `gamemode` | `choco install gamemode` | [GameMode](https://github.com/Eabusham2/game-mode): one switch that keeps closing background programs, updaters and telemetry while you play |
| `cmd-spy` | `choco install cmd-spy` | [CMD-spy](https://github.com/Eabusham2/CMD-spy): logs every command prompt and PowerShell window that opens, even for a millisecond, and finds out why |
| `mangum-si` | `choco install mangum-si` | [Mangum SI](https://github.com/Eabusham2/Mangum-SI): a desktop workspace for your own SI that keeps one conversation and learns with you |
| `new-file-spy` | `choco install new-file-spy` | [FileSpy](https://github.com/Eabusham2/New-File-spy): alerts when files are dropped, autoruns or security settings change, or a suspicious program runs |
| `task-prio-memory` | `choco install task-prio-memory` | [Task Priority Memory](https://github.com/Eabusham2/task-prio-memory): remembers each program's CPU priority and affinity and re-applies them every time it starts |
| `whats-making-my-mouse-spin` | `choco install whats-making-my-mouse-spin` | [What's Making My Mouse Spin](https://github.com/Eabusham2/whats-making-my-mouse-spin): finds out which process is making your mouse cursor spin, and why |
| `smart-ai-studio` | `choco install smart-ai-studio` | [Smart AI Studio](https://github.com/Eabusham2/smart-ai-studio): a local AI reasoning and coding studio with streaming chat, a side-by-side canvas and model downloads on demand |

All packages are x64 only and need Windows 10 1809 or later. They download the official release files from GitHub and check them against their SHA256 hashes; nothing is bundled here.

- **PrioMode**, **GameMode**, **Task Priority Memory** and **What's Making My Mouse Spin** are single portable executables. The package downloads the program and adds a Start menu shortcut and a command (`priomode`, `gamemode`, `taskpriomemory`, `mouse_spin`).
- **CMD-spy** and **FileSpy** are portable ZIPs. The package unpacks them and adds a Start menu shortcut and commands (`cmdspy`; `filespy` for the window and `filespy-cli` for the command line).
- **DriveTempMon** and **MaxPrioGames** run their silent Inno Setup installers, which install to Program Files and register startup.
- **TempMountain** runs its silent Inno Setup installer, which installs to Program Files and adds a Start menu shortcut.
- **Smart AI Studio** is a large portable app with its own Python runtime. Builds above GitHub's 2 GB file limit are published in parts; the package downloads and checks each part, joins them and checks the result. It unpacks to the Chocolatey tools folder (`C:\tools\SmartAI` by default) so upgrades unpack over it and keep downloaded models and chats, and adds a Start menu shortcut and a `smartai` command. Uninstalling removes the program files and leaves your data. It is free for personal, non-commercial use.
- **Mangum SI** runs its installer silently for all users. Mangum SI is free for noncommercial use under the PolyForm Noncommercial License 1.0.0.

The FileSpy package is named `new-file-spy` because `filespy` belongs to a different program on the Chocolatey Community Repository.

## How it works

[`packages.yml`](.github/workflows/packages.yml) runs every 6 hours, on every push and on demand:

1. [`scripts/update.py`](scripts/update.py) checks each app's latest GitHub release and, if it is newer, updates the package's version, download URL and checksum (GitHub's SHA-256 digest of the file, or the release's `SHA256SUMS.txt`), then commits the change.
2. `choco pack` builds every package.
3. If the repository secret `CHOCO_API_KEY` is set, each package is pushed to the [Chocolatey Community Repository](https://community.chocolatey.org/). Versions that are already there are skipped.

New packages and new versions go through Chocolatey's automated checks and human moderation before they show up for everyone.

## winget

[`winget.yml`](.github/workflows/winget.yml) keeps the same apps current on winget. Once a day, and on demand, [`scripts/winget.py`](scripts/winget.py) compares each app's latest release with [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs) and opens a pull request for anything newer.

- **One pull request per app.** If an older version is still waiting, that pull request is closed and a new one replaces it, keeping the manifest changes made in the old one. If the new one can't be opened, the old one is reopened.
- **Approved versions are left to merge.** The newer version follows on the next run.
- **Closed versions stay closed.** A version whose pull request was closed without merging is sent again only with the `resubmit` option.
- **Single files only.** A release published in parts is skipped, because winget can't join them.

It needs the repository secret `WINGET_TOKEN`: a classic GitHub token with the `public_repo` scope. Without it, runs only report what they would submit. A new app's first version is submitted by hand, then added to `APPS` in the script.

## License

[MIT](LICENSE). Each app has its own license in its repository.
