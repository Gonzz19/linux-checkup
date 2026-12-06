# linux-checkup

A friendly security checkup for Linux desktops, made for people who are new to Linux.

It looks at your computer, tells you in plain words what's wrong and why it matters, and fixes it if you say yes. Every change can be undone.

[Leer en español](README.es.md)

```
$ linux-checkup
linux-checkup 0.1.0 · Arch Linux · laptop
Read-only: nothing changes unless you run --fix.

  ✔ Firewall         ufw is active
  ✔ Open ports       Nothing is waiting for connections from the network
  ✔ Docker           No container opens ports to the network
  ✔ SSH server       Not running: nobody can log in to this computer remotely
  ✔ System updates   Last full upgrade 1 day ago, 10 packages waiting
  ⚠ Disk encryption  Not encrypted: /, /home
                     Why: If this laptop is lost or stolen, anyone can take out the disk
                     and read your files, browser sessions and saved passwords, without
                     knowing your password.
  ✔ Screen lock      hypridle is running

1 thing to look at.
```

## Why

Security tools for Linux, like [Lynis](https://github.com/CISOfy/lynis), are built for system administrators: hundreds of technical findings and no fixes. People coming from Windows need something else: a short list, in plain words, about the things that actually matter on a personal computer.

## Run it

It's a single Python file with no dependencies. Read it before you run it:

```bash
curl -fsSLO https://raw.githubusercontent.com/Gonzz19/linux-checkup/main/linux-checkup
less linux-checkup
python3 linux-checkup
```

Run it as your normal user. It asks for `sudo` only when it fixes something.

| Command | What it does |
|---|---|
| `linux-checkup` | Check and report. Changes nothing. |
| `linux-checkup --fix` | For each problem: shows the exact commands, asks, then runs them. |
| `linux-checkup --undo` | Reverts what `--fix` changed, one step at a time. |
| `linux-checkup --json` | Machine-readable output. |
| `linux-checkup --offline` | Skips checks that need the internet. |
| `linux-checkup --lang es` | Output in Spanish (picked from your system language by default). |

## What it checks

| Check | Looks for | Fix |
|---|---|---|
| Firewall | ufw, firewalld or nftables active | Turns on ufw: deny incoming, allow outgoing |
| Open ports | Programs listening for connections from the network | Advice |
| Docker | Containers publishing ports to the whole network, which bypasses ufw | Advice |
| SSH server | Running SSH server that accepts passwords or root logins | Turns it off (not offered over SSH) |
| System updates | Days since the last full upgrade, pending and security updates | Runs the system upgrade |
| Disk encryption | Whether `/` and `/home` sit on LUKS | Advice (needs a reinstall) |
| Screen lock | Automatic lock in GNOME, Cinnamon, KDE, Hyprland and Sway | Turns it on (GNOME, Cinnamon, KDE) |

Supported: Arch and Arch-based (EndeavourOS, Manjaro), Ubuntu and Ubuntu-based (Linux Mint, Pop!_OS), Debian.

## Rules it follows

1. Every finding says why it matters, in one or two lines.
2. It never changes anything without asking, and it shows the exact commands first.
3. Every change it can undo, it records for `--undo`.
4. One readable file, standard library only.

## Roadmap

- Hardware health: microphone that records silence, battery charge limit, NVIDIA GPU that never sleeps, Wi-Fi on DFS channels
- Fedora support
- More checks: Secure Boot, `sudo` without password, automatic updates on Arch
- Packages for the AUR and a `.deb`

## Contributing

Ideas and bug reports are welcome in the issues, especially "this problem cost me hours, it should be a check". Run the tests with:

```bash
python3 -m unittest discover -s tests
```

## License

MIT
