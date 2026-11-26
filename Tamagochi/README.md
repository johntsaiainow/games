# Tamagotchi Console

A retro virtual pet game for the Linux terminal, built with Python's standard-library `curses` module (zero external dependencies).

## Features

- **Full Lifecycle & Evolution**: Hatch an Egg into a Baby, Child, Teen, Adult (with 4 care-based forms: `Lumina`, `Mochi`, `Spark`, `Grump`), and Senior.
- **Classic Care Loop**:
  - **Meal (`F` / `1`)** and **Snack (`S` / `2`)** feeding with weight and tummy-ache mechanics
  - **Lights (`L` / `3`)** for sleep cycles and energy recovery
  - **Play (`P` / `4`)** with two LCD mini-games:
    1. **Left/Right Guess**: 5-round direction prediction game
    2. **Catch Falling Treats**: real-time dodge-and-catch game (`*` treats vs `X` bombs)
  - **Medicine (`M` / `5`)** to cure sickness
  - **Clean (`C` / `6`)** to flush away messes
  - **Discipline (`D` / `7`)** to train mischievous behavior
  - **Stats (`I` / `8`)** detailed care meter and milestone view
- **Persistent Save & Offline Simulation**: Automatically saves to `~/.local/share/tamagochi/save.json` and simulates elapsed time when you reopen the game.

## Running

Requires a Linux terminal of at least `54x22` characters and Python 3.

```bash
./tamagochi.py
```

Or via module invocation:

```bash
python3 -m tamagochi
```

### CLI Options

```text
--name NAME          Name for a new pet (default: Tama)
--save-file PATH     Custom JSON save file path
--reset              Start fresh with a new egg
--speed MULTIPLIER   Speed up pet time (e.g. --speed 5 for fast evolution)
--no-color           Disable terminal colors
```

## Controls

- **Select action**: `Left` / `Right` arrow keys, `Tab`, or `[` / `]`, then `Enter` / `Space`
- **Direct hotkeys**:
  - `1` or `F`: Meal
  - `2` or `S`: Snack
  - `3` or `L`: Toggle Lights
  - `4` or `P`: Play Mini-Game
  - `5` or `M`: Medicine
  - `6` or `C`: Clean
  - `7` or `D`: Discipline
  - `8` or `I`: Stats screen
  - `N`: Adopt a new egg (custom name)
  - `Q`: Save & Quit

## Testing

```bash
python3 -m unittest discover -s tests -v
```
