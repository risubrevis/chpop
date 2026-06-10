<div align="center">

# 🍺 chpop

**The last round before you close the terminal.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/rust-2021-orange.svg)](https://www.rust-lang.org/)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-green.svg)](https://github.com/risubrevis/chpop/actions)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS-lightgrey.svg)]()

</div>

---

You typed `exit`. The session is over. But before the cursor blinks its last blink, **chpop** pops the cap off a cold ASCII beer, lets the foam rise, and sends you off with a satisfying *psst!* / *pop!*

> Every goodbye deserves a toast. One last animation. One last sip. Then you're free to go.

---

## ✨ How It Works

```mermaid
flowchart LR
    A["`👤 You type
    exit`"]
    --> B["`🍺 chpop intercepts
    via shell hook`"]
    --> C["`💨 Foam & fizz!
    ~2 s animation`"]
    --> D["`👋 Real exit runs
    session ends`"]
```

| Step | What happens |
|------|-------------|
| **Intercepts** | A shell function overrides `exit`, checks if `chpop` is installed, and calls it first. |
| **Pops** | The terminal enters the alternate screen, hides the cursor, and plays a short ASCII beer-bottle-opening animation (~2 s). Frames are **embedded in the binary** at compile time. |
| **Fizz** | Foam rises, gas escapes — then the terminal is restored cleanly. |
| **Exits** | The real built-in `exit` runs with your original arguments (exit code included). |

### ⏩ Quick Exit

Press **`q`**, **`Esc`**, or **`Ctrl+C`** to skip the animation if you're in a real rush. The terminal is always restored cleanly — even on panic — thanks to RAII guards with a `libc::tcsetattr` safety net.

---

## 📦 Install

### From Source

```bash
cargo build --release
ln -s "$(pwd)/target/release/chpop" ~/.local/bin/chpop
```

### Pre-built Packages (GitHub Releases)

Download the latest package for your platform from the [Releases page](https://github.com/risubrevis/chpop/releases):

| Package | Platform |
|---------|----------|
| `.deb` | Debian / Ubuntu |
| `.rpm` | Fedora / RHEL |
| `.pkg.tar.zst` | Arch Linux |
| `.tar.gz` | macOS (x86_64 & Apple Silicon) |

#### Debian / Ubuntu (`.deb`)

```bash
sudo dpkg -i chpop_*.deb
# or if dependencies are missing:
sudo apt-get install -f
```

#### Fedora / RHEL / openSUSE (`.rpm`)

```bash
sudo rpm -i chpop-*.rpm
```

#### Arch Linux (`.pkg.tar.zst`)

```bash
sudo pacman -U chpop-*.pkg.tar.zst
```

#### macOS (`.tar.gz`)

```bash
tar xzf chpop-*-macos-*.tar.gz
mv chpop /usr/local/bin/   # or ~/.local/bin/
```

> **Note:** macOS Gatekeeper may block unsigned binaries. If prompted, go to **System Settings → Privacy & Security** and click **Allow Anyway**.

---

## 🔌 Shell Integration (exit hook)

### Bash

Add to `~/.bashrc`:

```bash
# chpop: beer animation on terminal exit
exit() {
    if command -v chpop >/dev/null 2>&1; then
        chpop
    fi
    builtin exit "$@"
}
```

### Zsh

Add to `~/.zshrc`:

```bash
# chpop: beer animation on terminal exit
exit() {
    if command -v chpop >/dev/null 2>&1; then
        chpop
    fi
    builtin exit "$@"
}
```

### How it works

- The `exit` function overrides the shell's built-in command.
- Before ending the session, `chpop` is invoked.
- `builtin exit` calls the real built-in `exit`, forwarding all arguments (e.g. the exit code in `exit 0`).
- If `chpop` is not installed (`command -v` fails to find the binary), the step is skipped — nothing breaks.

---

## 🔨 Build

Make sure you have [Rust](https://www.rust-lang.org/tools/install) and Cargo installed, then:

```bash
cargo build --release
```

The build script (`build.rs`) **auto-discovers** `assets/*/anim.json` files and compiles all frame data into the binary. No manual configuration needed.

---

## 🎬 Adding New Animations

1. Create a directory `assets/<name>/`
2. Add an `anim.json` file:
   ```json
   { "name": "<name>", "fps_ms": 400 }
   ```
3. Add frame files `frame_000.txt`, `frame_001.txt`, …
4. `cargo build` — the animation is picked up automatically

---

## 📂 Project Structure

```
chpop/
├── Cargo.toml           ─ runtime + build dependencies
├── build.rs             ─ auto-discovers assets/*/anim.json, generates frame arrays
├── assets/
│   └── chpop/
│       ├── anim.json    ─ auto-generated metadata
│       └── frame_*.txt  ─ ASCII art frames
└── src/
    ├── main.rs          ─ entry point, SIGINT handler, animation launch
    ├── terminal.rs      ─ TerminalGuard (RAII alternate screen + raw mode + safety net)
    └── animation.rs     ─ frame rendering, centring, early-exit support
```

---

## ☕ Support & Donations

If `chpop` made your last terminal seconds a little more fun, consider throwing some crypto-dust to keep the fridge stocked. Every satoshi, gwei, and piconero buys another round!

| Coin | Network | Address |
|------|---------|---------|
| **Monero** | XMR | `89tK9E9LbwdCsnnZGFMJzU7yBRGaQ7hfPTeNXWCe2LW3G7kCkJWswhb2ieBkHFrBs2JfdsmumQ3nY9obQ6fxb4HzHpTjCjd` |
| **Bitcoin** | BTC | `bc1qh0t2u7d7u0pl2yzmxuq80verhlfxuj0r29lfv7` |
| **USDT** | Polygon | `0xe1aAE089F1b0A3b2649017A7E7afa720877409C8` |
| **USDC** | Polygon | `0xe1aAE089F1b0A3b2649017A7E7afa720877409C8` |
| **USDT** | TRON | `TMkxXPuxamSci19rSygy58QRjZ9vmLjqtu` |
| **Ethereum** | Arbitrum | `0xe1aAE089F1b0A3b2649017A7E7afa720877409C8` |

---

<div align="center">

**[Report Bug](https://github.com/risubrevis/chpop/issues) · [Request Feature](https://github.com/risubrevis/chpop/issues) · [Releases](https://github.com/risubrevis/chpop/releases)**

</div>
