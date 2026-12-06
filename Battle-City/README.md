# Brickline Defense

An unofficial Battle City–inspired browser game. Defend the relay, play three original Arcade sectors or the extended Classic cycle, and play solo or with a friend on one keyboard. Graphics and sound effects are drawn or synthesized in code; no original ROM, sprites, music, or level layouts are included.

## Play

Open `index.html` directly in a browser after downloading or cloning the repository. No install, server, or internet connection is required. Alternatively, run `python3 -m http.server 8000` inside this folder and open `http://localhost:8000`.

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Move | Arrow keys | W, A, S, D |
| Fire | Space | F |
| Pause | P / Escape | P / Escape |

Touch buttons also control Player 1. Use **2 Players** for local co-op. Sound starts off and can be switched on at any time.

## Arcade mode

The original three-sector version remains the default.

- Protect the relay at the bottom. Any shot can break it, including yours.
- Break brick walls, take cover behind steel, and watch for tanks passing under brush. Water stops tanks, not shots.
- Bonus pickups appear after every third defeated enemy: **★** upgrades firepower and lets shots break steel, **S** grants a temporary shield, and **F** freezes enemy tanks briefly.
- Each player begins with three lives. Clear every enemy in the sector to advance. Lives and score carry over between sectors; power-ups do not.

## Classic mode

Select **Classic** on the title screen. This is a clean-room interpretation of the supplied write-up, not verified NES ROM behavior.

- **Waves:** 20 enemies in each sector, up to four on screen. Enemies **4, 11, and 18** flash and drop one pickup when defeated. The six regular outcomes are selected from eight equal buckets: star ×2, grenade ×2, shovel, clock, helmet, and extra life. The optional **Prototype pickup** setting is off by default; it introduces a separate 1-in-32 roll for the instant max upgrade.
- **Enemy decisions:** Wander, chase, and base-focused states. A 60 Hz decision clock makes a **1/16** turn roll at a new open junction, **1/4** reversal roll on obstruction, and **1/32** shot roll per decision tick (subject to the firing cooldown). Four distinct enemy profiles vary speed and armor. State weights, cooldowns, slopes and durations are original tuning where the article gave no exact rule.
- **Difficulty:** Sectors 1–35 use distinct original layouts. Sectors 36–70 repeat the sequence at a higher speed. Two-player spawn cadence is faster. Advancing after sector 70 starts a fresh cycle at sector 1 and resets score and lives.
- **Terrain and co-op:** Brick breaks in quarters; a tank still needs the whole cell clear, but shells can pass through the missing pieces. Steel needs the third upgrade. Ice carries a moving tank briefly after release. A teammate hit stuns for two seconds without costing a life, unless the target is shielded.
- **Workshop and packing:** Edit the first Classic sector on the title screen. The editor keeps spawn lanes and the base area fixed. The map saves in the current browser when local storage is available. Each layout record is **91 bytes in this game’s own format**: one version byte and a 90-byte payload for the top 14 rows (17 cells per row, three bits per cell); the bottom three rows are reconstructed. This is not the cartridge's layout codec.

## Test

From this folder, run `node --test tests/*.test.cjs` with Node.js 18+.
