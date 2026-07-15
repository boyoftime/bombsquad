<p align="center">
  <img src="SplashScreen.scale-200.png" alt="BombSquad Creative Sandbox running on Windows" width="100%">
</p>

<h1 align="center">BombSquad Creative Sandbox for Windows</h1>

<p align="center">
  A separate, signed-out, local-only playground for BombSquad.<br>
  Enjoy local funds, unlockable content, profiles, and offline game modes without changing your normal account.
</p>

> [!IMPORTANT]
> This is an unofficial, fan-made mod. It does not include BombSquad or any of the game's original files. The sandbox is intentionally local-only: its funds, purchases, profiles, and progress are not real account items and are never synchronized to the cloud.

## What this mod does

Creative Sandbox launches BombSquad with its own isolated `config`, `mods`, and `cache` directories. Your normal BombSquad profile remains separate.

- Runs in a signed-out, local-only sandbox profile.
- Displays local token and ticket balances in the normal top-right meters.
- Provides a local sandbox store with characters and icons, plus Race, Ninja Fight, Meteor Shower, Target Practice, Easter Egg Hunt, Infinite Onslaught, Infinite Runaround, and the Lake Frigid map when they are available in the installed game version.
- Includes local token packs and a local Gold Pass option that can set both balances to `99,999,999`.
- Saves locally purchased content and customized player profiles inside the sandbox config.
- Allows local Single Player/Co-op, Campaign, Practice, Teams, and Free-for-All play without signing in.
- Makes the character, icon, game, and map **Get More** buttons open the local sandbox store.
- Lets you view locally cached achievement progress while signed out.
- Keeps online-only actions such as Gather, public parties, tournaments, cloud purchases, and score submission disabled while the sandbox is active.

## Requirements

- Windows 10 or Windows 11.
- A working Windows copy of BombSquad.
- Tested with **BombSquad 1.8.0a43, API 9**.
- No separate Python installation is required.

The launcher uses Windows PowerShell only to prepare the isolated sandbox configuration. BombSquad runs the Python plugin through its own bundled Python environment.

### Get the official game

Download the Windows version of BombSquad from the [official Ballistica downloads page](https://www.ballistica.net/downloads). This repository distributes only the Creative Sandbox mod and does not mirror BombSquad's proprietary game binaries or assets.

## Download and install

### Recommended: ready-to-use ZIP

1. Install or extract the official Windows game first.
2. Download [`BOMB SQUAD MOD PC.zip`](https://github.com/boyoftime/bombsquad/raw/refs/heads/main/BOMB%20SQUAD%20MOD%20PC.zip).
3. Extract the mod ZIP.
4. Open your BombSquad game directory—the folder containing `BombSquad.exe`.
5. Copy both extracted items into that directory:
   - `Launch Creative Sandbox.cmd`
   - the complete `CreativeSandbox` folder
6. Double-click `Launch Creative Sandbox.cmd`.

You can also use **Code → Download ZIP** on this repository. After extracting it, copy only `Launch Creative Sandbox.cmd` and the `CreativeSandbox` folder into the game directory.

Your final layout must look like this:

```text
BombSquad_Windows_1.8.0a43\
├── BombSquad.exe
├── Launch Creative Sandbox.cmd
└── CreativeSandbox\
    └── mods\
        └── creative_sandbox.py
```

Do not place the launcher inside `CreativeSandbox`, and do not place the plugin in the game's original `ba_data` directory.

## First launch

The launcher automatically creates these private local folders when they do not exist:

```text
CreativeSandbox\config\
CreativeSandbox\cache\
```

It then enables the plugin, marks the profile as Creative Sandbox, keeps the account signed out, and starts BombSquad with the isolated directories.

When the main menu appears:

1. Open the local Store from the store button.
2. Select **Get Local Funds** or use the local token cards.
3. Enable the local Gold Pass if you want the maximum local token and ticket balances.
4. Purchase the content you want from the Creative Sandbox Store.
5. Open **Play** and choose a local game mode.

Everything obtained in this mode exists only in the local sandbox.

> [!NOTE]
> Creative Sandbox blocks the normal online gameplay paths, but it is not a Windows network firewall. If you require absolutely zero network traffic, disconnect the computer from the internet or block `BombSquad.exe` in Windows Firewall while using the sandbox.

## Returning to normal online BombSquad

1. Exit BombSquad completely.
2. Make sure no `BombSquad.exe` process is still running.
3. Start the normal `BombSquad.exe` instead of the Creative Sandbox launcher.
4. Sign in normally if you want to use online services.

The launcher refuses to start when another BombSquad process is running. This prevents the normal and sandbox profiles from overlapping.

## Local saves and backups

Your sandbox funds, locally purchased items, player profiles, and settings are stored under:

```text
CreativeSandbox\config\
```

Back up that folder if you want to preserve your sandbox progress.

- Deleting `CreativeSandbox\cache` is safe; BombSquad recreates it.
- Deleting `CreativeSandbox\config` permanently resets local funds, purchases, profiles, and sandbox settings.
- The launcher can recreate a missing config folder, but it cannot restore data that was deleted.
- Do not upload or share your generated `config` or `cache` folders.

## Troubleshooting

### “BombSquad.exe was not found beside this launcher”

Move `Launch Creative Sandbox.cmd` into the exact folder containing `BombSquad.exe`.

### “The Creative Sandbox plugin is missing”

Confirm that this exact file exists:

```text
CreativeSandbox\mods\creative_sandbox.py
```

### “BombSquad is already running”

Close every BombSquad window and try again. If necessary, open Task Manager and end the remaining `BombSquad.exe` process.

### The game opens with a fresh sandbox

That is expected after deleting `CreativeSandbox\config`. Open the local Store and add local funds again. Keep a backup of the config folder if you want to preserve local progress.

### The mod does not work on another BombSquad version

This release was built and tested with BombSquad `1.8.0a43` using API 9. Internal game interfaces can change, so older or newer versions are not guaranteed to work.

## Repository contents

```text
.
├── BOMB SQUAD MOD PC.zip
├── CreativeSandbox\
│   └── mods\
│       └── creative_sandbox.py
├── Launch Creative Sandbox.cmd
├── SplashScreen.scale-200.png
├── .gitignore
└── README.md
```

No BombSquad executable, game assets, credentials, cloud saves, or personal configuration files are included.

## Disclaimer

Use this mod only for offline, local gameplay. BombSquad and its trademarks belong to their respective owners. This project is not affiliated with or endorsed by the official BombSquad developers.
