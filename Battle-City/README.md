# Brickline Defense

An unofficial Battle City–inspired browser game. Defend the relay, clear three original sectors, and play solo or with a friend on one keyboard. Graphics and sound effects are drawn or synthesized in code; no original ROM, sprites, music, or level layouts are included.

## Play

Open `index.html` directly in a browser after downloading or cloning the repository. No install, server, or internet connection is required. Alternatively, run `python3 -m http.server 8000` inside this folder and open `http://localhost:8000`.

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Move | Arrow keys | W, A, S, D |
| Fire | Space | F |
| Pause | P / Escape | P / Escape |

Touch buttons also control Player 1. Use **2 Players** for local co-op. Sound starts off and can be switched on at any time.

## How it works

- Protect the relay at the bottom. Any shot can break it, including yours.
- Break brick walls, take cover behind steel, and watch for tanks passing under brush. Water stops tanks, not shots.
- Bonus pickups appear after every third defeated enemy: **★** upgrades firepower and lets shots break steel, **S** grants a temporary shield, and **F** freezes enemy tanks briefly.
- Each player begins with three lives. Clear every enemy in the sector to advance. Lives and score carry over between sectors; power-ups do not.

## Test

From this folder, run `node --test tests/engine.test.cjs` with Node.js 18+.
