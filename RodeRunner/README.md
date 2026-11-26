# Rode Runner

A classic **Lode Runner**-inspired puzzle-platformer built in Python with `pygame-ce`.

## Run the Game

```bash
uv run rode-runner
```

Or:

```bash
uv run python -m rode_runner
```

## Controls

| Action | Keys |
| :--- | :--- |
| Move Left / Right | `Left` / `Right` or `A` / `D` |
| Climb Ladder / Drop from Bar | `Up` / `Down` or `W` / `S` |
| Dig Brick Left | `Z`, `Q`, or `J` |
| Dig Brick Right | `X`, `E`, or `K` |
| Retry Current Level | `R` |
| Pause / Resume | `P` or `Esc` |
| Mute / Unmute Audio | `M` |

## Gameplay Tips

- Collect every gold chest (`$`) on the level to reveal the glowing emerald exit ladder (`E`).
- Dig brick floors (`Z`/`X`) to drop into lower vaults or trap pursuing guards inside holes.
- You can safely walk across the heads of guards trapped inside dug holes!
- Guards carrying gold drop their chest immediately if they fall into a dug hole.
- Watch out for hollow trapdoor bricks — they look like ordinary bricks until you step onto them!
