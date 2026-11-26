"""Interactive mini-games playable inside the Tamagotchi LCD screen."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class GuessGame:
    """Classic Tamagotchi Left/Right direction guessing mini-game (5 rounds)."""

    total_rounds: int = 5
    round_num: int = 1
    wins: int = 0
    finished: bool = False
    last_guess: Optional[str] = None
    actual_dir: Optional[str] = None
    last_round_won: Optional[bool] = None
    rng: random.Random = field(default_factory=random.Random)

    def guess(self, choice: str) -> Tuple[bool, str]:
        """Make a guess ('L' or 'R'). Returns (round_won, feedback_message)."""
        if self.finished:
            return False, "Game already finished."
        normalized = choice.upper()
        if normalized not in ("L", "R"):
            return False, "Choose Left [A/Left] or Right [D/Right]."

        self.last_guess = normalized
        self.actual_dir = self.rng.choice(["L", "R"])
        won = self.last_guess == self.actual_dir
        self.last_round_won = won
        if won:
            self.wins += 1

        if self.round_num >= self.total_rounds:
            self.finished = True
            msg = "Matched!" if won else f"Missed (was {self.actual_dir})!"
            return won, f"{msg} Final: {self.wins}/{self.total_rounds}"

        self.round_num += 1
        msg = "Matched!" if won else f"Oops, looked {self.actual_dir}!"
        return won, msg

    def overall_won(self) -> bool:
        """Return True if the player won at least 3 out of 5 rounds."""
        return self.wins >= 3


@dataclass
class FallingItem:
    """An item falling down the LCD column in the Catch Treats mini-game."""

    x: int
    y: int
    kind: str  # "treat" (+) or "bomb" (X)


@dataclass
class CatchGame:
    """Real-time Catch Falling Treats mini-game inside the LCD viewport."""

    width: int = 24
    height: int = 8
    player_x: int = 11
    score: int = 0
    lives: int = 3
    ticks_remaining: int = 180  # ~18 seconds at 10 FPS
    finished: bool = False
    items: List[FallingItem] = field(default_factory=list)
    tick_count: int = 0
    last_event: str = "Catch (*) treats! Dodge (X)!"
    rng: random.Random = field(default_factory=random.Random)

    def move(self, dx: int) -> None:
        """Move player basket/pet horizontally inside bounds."""
        if not self.finished:
            self.player_x = max(1, min(self.width - 2, self.player_x + dx))

    def step(self) -> None:
        """Advance falling items by one frame (moves items every 2 ticks)."""
        if self.finished:
            return
        self.tick_count += 1
        self.ticks_remaining = max(0, self.ticks_remaining - 1)

        # Spawn items periodically
        if self.tick_count % 5 == 1:
            kind = "bomb" if self.rng.random() < 0.28 else "treat"
            x = self.rng.randint(1, self.width - 2)
            self.items.append(FallingItem(x=x, y=0, kind=kind))

        # Move items downward every 2 ticks for playable speed
        if self.tick_count % 2 == 0:
            next_items: List[FallingItem] = []
            for item in self.items:
                item.y += 1
                if item.y >= self.height - 1:
                    # Check collision with 3-char wide pet catcher (player_x - 1 .. player_x + 1)
                    if abs(item.x - self.player_x) <= 1:
                        if item.kind == "treat":
                            self.score += 1
                            self.last_event = "Nice catch! +1"
                        else:
                            self.lives -= 1
                            self.last_event = "Ouch! Hit a bomb!"
                    continue
                next_items.append(item)
            self.items = next_items

        if self.lives <= 0 or self.ticks_remaining <= 0:
            self.finished = True

    def overall_won(self) -> bool:
        """Return True if player survived with score >= 4 (or survived all rounds with >= 3)."""
        return self.lives > 0 and self.score >= 3
