# Python Tetris

A zero-dependency Python Tetris implementation built with `tkinter` and a standalone game engine.

## Features

- **Super Rotation System (SRS)** with wall kicks for all 7 Tetrominoes (`I`, `O`, `T`, `S`, `Z`, `J`, `L`)
- **7-bag randomizer**, **3-piece Next queue**, **Hold piece** (`C` / `Shift`), and **Ghost piece**
- **DAS/ARR** horizontal movement, **lock delay** with move/rotation reset cap, **Soft Drop**, and **Hard Drop**
- **Scoring**: Singles, Doubles, Triples, Tetrises, T-Spins, Back-to-Back bonuses, Combos, and persistent High Score (`~/.tetris_py_highscore.json`)

## Requirements

- Python 3.9+ with standard-library `tkinter`

## Run

```bash
python3 main.py
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Controls

| Action | Key(s) |
| --- | --- |
| Move Left / Right | `←` / `→` or `A` / `D` |
| Rotate Clockwise | `↑` / `X` / `W` |
| Rotate Counter-Clockwise | `Z` / `Ctrl` |
| Soft Drop | `↓` or `S` |
| Hard Drop | `Space` |
| Hold Piece | `C` or `Shift` |
| Pause / Resume | `P` or `Esc` |
| Restart | `R` |
