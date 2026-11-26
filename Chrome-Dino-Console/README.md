# Chrome Offline Dino (Linux Console)

A faithful terminal implementation of Chrome's offline T-Rex Runner built with Python's standard library (`curses`) — zero external dependencies.

## Features

- **Animated T-Rex**: Running leg cycle, jump pose, low-profile crouch/ducking animation, and stunned crash pose.
- **Obstacles**: Small, tall, double, and triple cacti, plus animated pterodactyls unlocked at score `250` across three altitudes (jump-over, duck/jump, and duck-under).
- **Physics & Controls**: Smooth 60 FPS loop, accelerating speed, forgiving inset hitboxes, and mid-air fast-fall.
- **Day / Night Cycle**: Automatic transition to starry night mode (with moon phases) every `700` points for `250` points.
- **Persistent High Score**: Saved automatically under `$XDG_STATE_HOME/chrome-dino-console/highscore` (default `~/.local/state/chrome-dino-console/highscore`).
- **100-Point Milestones**: Classic blinking score flash every 100 points, with optional terminal bell.
- **Resize-Safe**: Adapts to terminal resizing (`KEY_RESIZE`) and shows a clean prompt if the terminal is smaller than `50x15`.

## Requirements

- Linux console / terminal emulator with UTF-8 support
- Python 3.8+ (standard library only)

## Quick Start

```bash
python3 dino.py
```

Or directly:

```bash
./dino.py
```

### CLI Options

- `--light` — Use classic light-background day mode (inverts to dark at night)
- `--no-color` — Disable ANSI terminal colors
- `--sound` — Enable terminal bell on 100-point milestones
- `--speed <float>` — Initial speed multiplier (`0.5` to `2.5`, default `1.0`)

## Controls

| Key | Action |
| --- | --- |
| `Space` / `↑` / `W` / `K` | Jump (or Start / Resume) |
| `↓` / `S` / `J` | Duck (on ground) / Fast-Fall (in mid-air) |
| `P` | Pause / Resume |
| `R` / `Enter` | Restart after Game Over |
| `M` | Toggle milestone terminal bell |
| `Q` / `Esc` | Quit |

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
