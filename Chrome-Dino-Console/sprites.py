"""ASCII/Unicode sprites and forgiving hitboxes for the Console Dino game."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class HitboxOffset:
    """Inset offsets (in terminal cells) from a sprite's bounding box."""

    left: int
    top: int
    right: int
    bottom: int


@dataclass(frozen=True)
class Sprite:
    """A multi-line sprite with its bounding dimensions and hitbox inset."""

    lines: Tuple[str, ...]
    hitbox: HitboxOffset

    @property
    def width(self) -> int:
        return max((len(line) for line in self.lines), default=0)

    @property
    def height(self) -> int:
        return len(self.lines)


# --- Dino Sprites (Standing/Running/Jumping/Crashed: 12x6, Ducking: 15x4) ---

_DINO_STAND_HITBOX = HitboxOffset(left=2, top=0, right=2, bottom=0)
_DINO_DUCK_HITBOX = HitboxOffset(left=2, top=0, right=1, bottom=0)

DINO_IDLE = Sprite(
    lines=(
        "      ▄████▄",
        "     ██▀████",
        "▄   ▄████▀▀ ",
        "█▄ ██████▄  ",
        " ▀██████▀   ",
        "   █  █     ",
    ),
    hitbox=_DINO_STAND_HITBOX,
)

DINO_RUN_FRAMES = (
    Sprite(
        lines=(
            "      ▄████▄",
            "     ██▀████",
            "▄   ▄████▀▀ ",
            "█▄ ██████▄  ",
            " ▀██████▀   ",
            "   ▀▄ █     ",
        ),
        hitbox=_DINO_STAND_HITBOX,
    ),
    Sprite(
        lines=(
            "      ▄████▄",
            "     ██▀████",
            "▄   ▄████▀▀ ",
            "█▄ ██████▄  ",
            " ▀██████▀   ",
            "   █  ▀▄    ",
        ),
        hitbox=_DINO_STAND_HITBOX,
    ),
)

DINO_JUMP = Sprite(
    lines=(
        "      ▄████▄",
        "     ██▀████",
        "▄   ▄████▀▀ ",
        "█▄ ██████▄  ",
        " ▀██████▀   ",
        "   ▀▄ ▀▄    ",
    ),
    hitbox=_DINO_STAND_HITBOX,
)

DINO_CRASH = Sprite(
    lines=(
        "      ▄████▄",
        "     ██x████",
        "▄   ▄████▀▀ ",
        "█▄ ██████▄  ",
        " ▀██████▀   ",
        "   █  █     ",
    ),
    hitbox=_DINO_STAND_HITBOX,
)

DINO_DUCK_FRAMES = (
    Sprite(
        lines=(
            "        ▄█████▄",
            "▄  ▄▄███▀██████",
            "▀███████▄██▀▀  ",
            "   ▀▄ █        ",
        ),
        hitbox=_DINO_DUCK_HITBOX,
    ),
    Sprite(
        lines=(
            "        ▄█████▄",
            "▄  ▄▄███▀██████",
            "▀███████▄██▀▀  ",
            "   █  ▀▄       ",
        ),
        hitbox=_DINO_DUCK_HITBOX,
    ),
)

# --- Obstacle Sprites ---

CACTUS_SMALL = Sprite(
    lines=(
        "▄ █ ▄",
        "▀███▀",
        "  █  ",
    ),
    hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
)

CACTUS_TALL = Sprite(
    lines=(
        "  █  ",
        "▄ █ ▄",
        "█ █ █",
        "▀███▀",
        "  █  ",
    ),
    hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
)

CACTUS_DOUBLE = Sprite(
    lines=(
        "  █   ▄  ",
        "▄ █ ▄ █ ▄",
        "▀███▀▄██▀",
        "  █   █  ",
    ),
    hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
)

CACTUS_TRIPLE = Sprite(
    lines=(
        " █  ▄█▄  █ ",
        "▄█▄ █ █ ▄█▄",
        "▀█▀ ▀█▀ ▀█▀",
        " █   █   █ ",
    ),
    hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
)

CACTUS_VARIANTS = (
    CACTUS_SMALL,
    CACTUS_TALL,
    CACTUS_DOUBLE,
    CACTUS_TRIPLE,
)

PTERO_FRAMES = (
    Sprite(
        lines=(
            "    ██▄  ",
            "▄▀██████▄",
            "    ▀▀   ",
        ),
        hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
    ),
    Sprite(
        lines=(
            "         ",
            "▄▀██████▄",
            "   ▄██▀  ",
        ),
        hitbox=HitboxOffset(left=1, top=0, right=1, bottom=0),
    ),
)

# --- Scenery ---

CLOUD_SPRITE = (
    "  ▄▄▄▄  ",
    "▄██████▄",
)

MOON_PHASES = (
    (" ▄█", " █ ", " ▀█"),
    (" ▄█▄", "████", " ▀█▀"),
)
