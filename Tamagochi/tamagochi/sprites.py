"""Animated ASCII/Unicode sprites for all Tamagotchi stages and moods."""

from __future__ import annotations

from typing import Dict, List


SpriteFrames = List[List[str]]


EGG_FRAMES: SpriteFrames = [
    [
        "    .---.    ",
        "   /  o  \\   ",
        "  | o   o |  ",
        "  |   o   |  ",
        "   \\_____/   ",
    ],
    [
        "    .---.    ",
        "   / o   \\   ",
        "  |   o   |  ",
        "  | o   o |  ",
        "   \\_____/   ",
    ],
    [
        "   .---.     ",
        "  /  o  \\    ",
        " | o   o |   ",
        " |   o   |   ",
        "  \\_____/    ",
    ],
    [
        "     .---.   ",
        "    /  o  \\  ",
        "   | o   o | ",
        "   |   o   | ",
        "    \\_____/  ",
    ],
]

BABY_SPRITES: Dict[str, SpriteFrames] = {
    "idle": [
        [
            "             ",
            "    .---.    ",
            "   ( ^.^ )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
        [
            "    .---.    ",
            "   ( ^.^ )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
            "             ",
        ],
    ],
    "happy": [
        [
            "  *  .---. * ",
            "   ( ^o^ )   ",
            "   \\(   )/   ",
            "    \"   \"    ",
            "             ",
        ],
        [
            "    .---.    ",
            " * ( ^w^ ) * ",
            "   /(   )\\   ",
            "    \"   \"    ",
            "             ",
        ],
    ],
    "sad": [
        [
            "             ",
            "    .---.    ",
            "   ( ;.; )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
        [
            "             ",
            "    .---.    ",
            "   ( T.T )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
    ],
    "sleeping": [
        [
            "         z   ",
            "    .---.    ",
            "   ( -.- )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
        [
            "       z  Z  ",
            "    .---.    ",
            "   ( -.- )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
    ],
    "sick": [
        [
            "     ~ ~     ",
            "    .---.    ",
            "   ( x_x )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
        [
            "    ~   ~    ",
            "    .---.    ",
            "   ( @_@ )   ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
    ],
    "eating": [
        [
            "             ",
            "    .---.    ",
            "   ( ^O^ ) @ ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
        [
            "             ",
            "    .---.    ",
            "   ( ^-^ )*  ",
            "   /(   )\\   ",
            "    \"   \"    ",
        ],
    ],
}

CHILD_SPRITES: Dict[str, SpriteFrames] = {
    "idle": [
        [
            "    /\\_/\\    ",
            "   ( o.o )   ",
            "   (  u  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
        [
            "             ",
            "    /\\_/\\    ",
            "   ( o.o )   ",
            "   (  w  )   ",
            "   /|d b|\\   ",
        ],
    ],
    "happy": [
        [
            "  * /\\_/\\ *  ",
            "   ( ^o^ )   ",
            "  \\(  w  )/  ",
            "    d   b    ",
            "             ",
        ],
        [
            "    /\\_/\\    ",
            " * ( ^-^ ) * ",
            "   (  v  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
    ],
    "sad": [
        [
            "    /\\_/\\    ",
            "   ( ;_; )   ",
            "   (  ~  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
        [
            "    /\\_/\\    ",
            "   ( u_u )   ",
            "   (  ~  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
    ],
    "sleeping": [
        [
            "          z  ",
            "    /\\_/\\    ",
            "   ( -.- )   ",
            "   (  _  )   ",
            "   /|d b|\\   ",
        ],
        [
            "        z  Z ",
            "    /\\_/\\    ",
            "   ( -.- )   ",
            "   (  _  )   ",
            "   /|d b|\\   ",
        ],
    ],
    "sick": [
        [
            "     !~!     ",
            "    /\\_/\\    ",
            "   ( x_x )   ",
            "   (  ~  )   ",
            "   /|d b|\\   ",
        ],
        [
            "    ! ~ !    ",
            "    /\\_/\\    ",
            "   ( @_@ )   ",
            "   (  ~  )   ",
            "   /|d b|\\   ",
        ],
    ],
    "eating": [
        [
            "    /\\_/\\    ",
            "   ( ^O^ ) @ ",
            "   (  u  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
        [
            "    /\\_/\\    ",
            "   ( ^-^ ) * ",
            "   (  w  )   ",
            "   /|   |\\   ",
            "    d   b    ",
        ],
    ],
}

TEEN_SPRITES: Dict[str, SpriteFrames] = {
    "idle": [
        [
            "    _/^\\_    ",
            "   / o.o \\   ",
            "  |   v   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
        [
            "             ",
            "    _/^\\_    ",
            "   / o.o \\   ",
            "  |  _v_  |  ",
            "   \\/| |\\/   ",
        ],
    ],
    "happy": [
        [
            " *  _/^\\_  * ",
            "   / ^o^ \\   ",
            " \\|   v   |/ ",
            "   \\_____/   ",
            "     | |     ",
        ],
        [
            "    _/^\\_    ",
            " * / ^w^ \\ * ",
            "  |   v   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
    "sad": [
        [
            "    _/^\\_    ",
            "   / ;_; \\   ",
            "  |   ^   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
        [
            "    _/^\\_    ",
            "   / T_T \\   ",
            "  |   ~   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
    "sleeping": [
        [
            "         z   ",
            "    _/^\\_    ",
            "   / -.- \\   ",
            "  |  ___  |  ",
            "   \\_____/   ",
        ],
        [
            "       z  Z  ",
            "    _/^\\_    ",
            "   / -.- \\   ",
            "  |  ___  |  ",
            "   \\_____/   ",
        ],
    ],
    "sick": [
        [
            "    ~ ! ~    ",
            "    _/^\\_    ",
            "   / x_x \\   ",
            "  |   ~   |  ",
            "   \\_____/   ",
        ],
        [
            "   ~  !  ~   ",
            "    _/^\\_    ",
            "   / @_@ \\   ",
            "  |   ~   |  ",
            "   \\_____/   ",
        ],
    ],
    "eating": [
        [
            "    _/^\\_    ",
            "   / ^O^ \\ @ ",
            "  |   v   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
        [
            "    _/^\\_    ",
            "   / ^-^ \\ * ",
            "  |   w   |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
}

ADULT_HEADERS: Dict[str, List[str]] = {
    # Lumina: crowned/starry well-cared-for adult
    "lumina": [
        "    . * .    ",
        "   /\\   /\\   ",
    ],
    # Mochi: round cozy balanced adult
    "mochi": [
        "    .---.    ",
        "   /     \\   ",
    ],
    # Spark: spiky playful athletic adult
    "spark": [
        "   \\|/ \\|/   ",
        "   /     \\   ",
    ],
    # Grump: horned mischievous adult
    "grump": [
        "   \\\\   //   ",
        "   /     \\   ",
    ],
    "classic": [
        "    .---.    ",
        "   /     \\   ",
    ],
}


def _build_adult_sprites(variant: str) -> Dict[str, SpriteFrames]:
    top0, top1 = ADULT_HEADERS.get(variant, ADULT_HEADERS["classic"])
    return {
        "idle": [
            [top0, top1, "  | o   o |  ", "  |  \\_/  |  ", "   \\_/ \\_/   "],
            ["             ", top0, "  | o   o |  ", "  |  ___  |  ", "   \\_/ \\_/   "],
        ],
        "happy": [
            [top0, " * \\ ^o^ / * ", "  |   v   |  ", "   \\_____/   ", "    d   b    "],
            [" *  " + top0.strip() + "  * ", "   / ^w^ \\   ", "  \\|  v  |/  ", "   \\_____/   ", "    d   b    "],
        ],
        "sad": [
            [top0, "   / ;_; \\   ", "  |   ~   |  ", "   \\_____/   ", "    d   b    "],
            [top0, "   / T_T \\   ", "  |  ___  |  ", "   \\_____/   ", "    d   b    "],
        ],
        "sleeping": [
            ["         z   ", top0, "   / -.- \\   ", "  |  ___  |  ", "   \\_____/   "],
            ["       z  Z  ", top0, "   / -.- \\   ", "  |  ___  |  ", "   \\_____/   "],
        ],
        "sick": [
            ["    ~ ! ~    ", top0, "   / x_x \\   ", "  |   ~   |  ", "   \\_____/   "],
            ["   ~  !  ~   ", top0, "   / @_@ \\   ", "  |   ~   |  ", "   \\_____/   "],
        ],
        "eating": [
            [top0, "   / ^O^ \\ @ ", "  |   v   |  ", "   \\_____/   ", "    d   b    "],
            [top0, "   / ^-^ \\ * ", "  |   w   |  ", "   \\_____/   ", "    d   b    "],
        ],
    }


SENIOR_SPRITES: Dict[str, SpriteFrames] = {
    "idle": [
        [
            "    .===.    ",
            "   / o.o \\   ",
            "  | ==w== |  ",
            "   \\_____/   ",
            "   /|   |\\   ",
        ],
        [
            "             ",
            "    .===.    ",
            "   / o.o \\   ",
            "  | ==v== |  ",
            "   \\/| |\\/   ",
        ],
    ],
    "happy": [
        [
            "  * .===. *  ",
            "   / ^o^ \\   ",
            "  \\|==w==|/  ",
            "   \\_____/   ",
            "     | |     ",
        ],
        [
            "    .===.    ",
            " * / ^-^ \\ * ",
            "  | ==v== |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
    "sad": [
        [
            "    .===.    ",
            "   / ;_; \\   ",
            "  | ==~== |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
        [
            "    .===.    ",
            "   / u_u \\   ",
            "  | ==~== |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
    "sleeping": [
        [
            "         z   ",
            "    .===.    ",
            "   / -.- \\   ",
            "  | ==_== |  ",
            "   \\_____/   ",
        ],
        [
            "       z  Z  ",
            "    .===.    ",
            "   / -.- \\   ",
            "  | ==_== |  ",
            "   \\_____/   ",
        ],
    ],
    "sick": [
        [
            "    ~ ! ~    ",
            "    .===.    ",
            "   / x_x \\   ",
            "  | ==~== |  ",
            "   \\_____/   ",
        ],
        [
            "   ~  !  ~   ",
            "    .===.    ",
            "   / @_@ \\   ",
            "  | ==~== |  ",
            "   \\_____/   ",
        ],
    ],
    "eating": [
        [
            "    .===.    ",
            "   / ^O^ \\ @ ",
            "  | ==w== |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
        [
            "    .===.    ",
            "   / ^-^ \\ * ",
            "  | ==v== |  ",
            "   \\_____/   ",
            "    /| |\\    ",
        ],
    ],
}

DEAD_SPRITES: SpriteFrames = [
    [
        "     ___     ",
        "    (   )    ",
        "  ~/(^.^)\\~  ",
        "     | |     ",
        "    RIP      ",
    ],
    [
        "     ___     ",
        "  ~ (   ) ~  ",
        "   /(^.^)\\   ",
        "     | |     ",
        "    RIP      ",
    ],
]


def get_sprite_frame(
    stage: str,
    mood: str,
    variant: str = "classic",
    frame_idx: int = 0,
    action_override: str | None = None,
) -> List[str]:
    """Return a 5-line ASCII sprite frame for the given pet stage, mood, and animation tick."""
    if stage == "dead" or mood == "dead":
        return DEAD_SPRITES[frame_idx % len(DEAD_SPRITES)]
    if stage == "egg":
        return EGG_FRAMES[frame_idx % len(EGG_FRAMES)]

    effective_mood = action_override or mood
    if stage == "baby":
        table = BABY_SPRITES
    elif stage == "child":
        table = CHILD_SPRITES
    elif stage == "teen":
        table = TEEN_SPRITES
    elif stage == "adult":
        table = _build_adult_sprites(variant)
    elif stage == "senior":
        table = SENIOR_SPRITES
    else:
        table = BABY_SPRITES

    frames = table.get(effective_mood) or table["idle"]
    return frames[frame_idx % len(frames)]
