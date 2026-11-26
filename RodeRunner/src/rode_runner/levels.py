"""Handcrafted levels and level parsing/validation for Rode Runner."""

from dataclasses import dataclass
from rode_runner.constants import GRID_COLS, GRID_ROWS, Tile


@dataclass(frozen=True)
class LevelDef:
    """Definition of a single playable level."""

    number: int
    name: str
    subtitle: str
    rows: tuple[str, ...]


# Legend:
#   . = Empty
#   # = Diggable Brick
#   @ = Indestructible Bedrock
#   H = Ladder
#   - = Monkey Bar
#   X = Trapdoor (looks like brick, entities fall through)
#   E = Exit Ladder (appears after all gold is collected)
#   $ = Gold Chest
#   P = Player Start
#   G = Guard Start
#
# All levels are strictly 28 columns x 16 rows.

LEVELS: tuple[LevelDef, ...] = (
    LevelDef(
        number=1,
        name="TRAINING VAULT",
        subtitle="Dig bricks with Z/X, trap guards, and grab all gold",
        rows=(
            "..............E.............",
            "..............E.............",
            "....$.........E.......$.....",
            "###H#########H#####H########",
            "...H.........H.....H........",
            "...H...G.....H-----H...$....",
            "...H######...H.....#######H.",
            "...H.........H............H.",
            "...H....$....H............H.",
            ".######H##########H#######H.",
            ".......H..........H.......H.",
            ".......H..G.......H...$...H.",
            ".......H------....H..#######",
            "..$....H.....P....H.........",
            "#####H#######H#######H######",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=2,
        name="TWIN TOWERS",
        subtitle="Swing across high bars and drop guards into the pit",
        rows=(
            ".............E..............",
            ".............E..............",
            "..$..........E..........$...",
            "#####H-------H-------H######",
            ".....H...............H......",
            ".....H..G.........G..H......",
            ".....H#####..$..#####H......",
            ".....H...............H......",
            "..$..H-------H-------H..$...",
            "####HH.......H.......HH#####",
            "....HH...$...H...$...HH.....",
            "....HH#######H#######HH.....",
            "....HH...............HH.....",
            ".G..HH.......P.......HH.....",
            "######H#############H#######",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=3,
        name="FALSE FLOOR MINE",
        subtitle="Watch your step — some bricks are hollow trapdoors!",
        rows=(
            "..........................E.",
            "..........................E.",
            "....$...............$.....E.",
            "..#####H#########H######H###",
            ".......H.........H......H...",
            ".......H..G......H......H...",
            "..$....H#####X#####.....H...",
            "#####H.H...........$....H...",
            ".....H.H-------..#####H.H...",
            ".....H.H..............H.H...",
            ".G...H.H...$......G...H.H...",
            "###X##.H######X#####..H.H...",
            ".......H..............H.H...",
            "...$...H.......P......H.H.$.",
            "######H###############H#####",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=4,
        name="STAIRWAY OF BRICK",
        subtitle="Dig multi-step shafts to carve your own path downward",
        rows=(
            "....E.......................",
            "....E.......................",
            "....E.......$...............",
            "....E...##########H.........",
            "....E.............H.........",
            ".#####H...G.......H....$....",
            "......H###########H#########",
            "..$...H...........H.........",
            "######H..######...H...G.....",
            "......H..######...H#########",
            "..$...H....$......H.........",
            "######H..######...H...$.....",
            "......H...........H#########",
            "..G...H.....P.....H.........",
            "######H###########H#########",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=5,
        name="HIGH-WIRE MAZE",
        subtitle="Master the monkey bars above patrolling sentries",
        rows=(
            ".............E..............",
            ".............E..............",
            "..$..........E..........$...",
            "####H--------H--------H#####",
            "....H.................H.....",
            "....H....$.......$....H.....",
            "....H..#####H.H#####..H.....",
            "....H.......H.H.......H.....",
            "....H---G---H.H---G---H.....",
            "....H.......H.H.......H.....",
            "..$.H..###..H.H..###..H.$...",
            "####H.......H.H.......H#####",
            "....H....$..H.H..$....H.....",
            ".G..H#######HPH#######H.....",
            "############################",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=6,
        name="PYRAMID HEIST",
        subtitle="Outsmart three guards across symmetrical vaults",
        rows=(
            ".............E..............",
            ".............E..............",
            ".............E.....$........",
            "...........#####H######.....",
            "..........H.....H.....H.....",
            "......$...H..G..H..G..H..$..",
            "....#####H######H######H####",
            "....H....H.............H....",
            "..$.H....H----..$..----H..$.",
            "####H....H.............H####",
            "....H....H..########...H....",
            "....H.G..H.............H....",
            "....H####H......$......H....",
            "....H....H......P......H....",
            "#####H#######H#####H########",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=7,
        name="THE GAUNTLET",
        subtitle="Trapdoors, narrow shafts, and relentless pursuit",
        rows=(
            "..........................E.",
            "..........................E.",
            "..$............$..........E.",
            "####H--------H####X####H####",
            "....H........H.........H....",
            "....H...G....H....G....H..$.",
            "....H######..H..#####..H####",
            "....H........H.........H....",
            "..$.H----....H----.....H....",
            "####H........H.........H....",
            "....H...$....H....$....H..G.",
            "....H#####X#####H#####.H####",
            "....H...........H......H....",
            ".G..H.....P.....H...$..H....",
            "#####H#########H######H#####",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
    LevelDef(
        number=8,
        name="GRAND CITADEL",
        subtitle="Final vault — claim every treasure and ascend to victory!",
        rows=(
            ".............E..............",
            ".............E..............",
            "..$..........E..........$...",
            "####H--------H--------H#####",
            "....H.................H.....",
            "....H..G.....$.....G..H.....",
            "....H#####X#####X#####H.....",
            "....H.................H.....",
            "..$.H----H.......H----H..$..",
            "####H....H...$...H....H#####",
            "....H....H#######H....H.....",
            "....H.G..H.......H.G..H.....",
            "....H####H..###..H####H.....",
            "..$.H....H...P...H....H..$..",
            "#####H#######H#######H######",
            "@@@@@@@@@@@@@@@@@@@@@@@@@@@@",
        ),
    ),
)


@dataclass
class ParsedLevel:
    """Parsed grid and spawn locations ready for simulation."""

    level_def: LevelDef
    grid: list[list[Tile]]
    player_spawn: tuple[int, int]
    guard_spawns: list[tuple[int, int]]
    gold_spawns: list[tuple[int, int]]
    exit_tiles: list[tuple[int, int]]


def parse_level(level_def: LevelDef) -> ParsedLevel:
    """Parse a LevelDef into a mutable tile grid and entity spawn coordinates."""
    if len(level_def.rows) != GRID_ROWS:
        raise ValueError(
            f"Level {level_def.number} ({level_def.name}) has {len(level_def.rows)} rows, expected {GRID_ROWS}"
        )

    grid: list[list[Tile]] = []
    player_spawn: tuple[int, int] | None = None
    guard_spawns: list[tuple[int, int]] = []
    gold_spawns: list[tuple[int, int]] = []
    exit_tiles: list[tuple[int, int]] = []

    for r, row_str in enumerate(level_def.rows):
        if len(row_str) != GRID_COLS:
            raise ValueError(
                f"Level {level_def.number} row {r} has length {len(row_str)}, expected {GRID_COLS}: {row_str!r}"
            )
        row_tiles: list[Tile] = []
        for c, ch in enumerate(row_str):
            if ch == "P":
                if player_spawn is not None:
                    raise ValueError(f"Level {level_def.number} has multiple player spawns")
                player_spawn = (c, r)
                row_tiles.append(Tile.EMPTY)
            elif ch == "G":
                guard_spawns.append((c, r))
                row_tiles.append(Tile.EMPTY)
            elif ch == "$":
                gold_spawns.append((c, r))
                row_tiles.append(Tile.EMPTY)
            elif ch == "E":
                exit_tiles.append((c, r))
                row_tiles.append(Tile.EXIT)
            elif ch in {t.value for t in Tile}:
                row_tiles.append(Tile(ch))
            else:
                raise ValueError(f"Invalid tile char {ch!r} in level {level_def.number} at ({c}, {r})")
        grid.append(row_tiles)

    if player_spawn is None:
        raise ValueError(f"Level {level_def.number} has no player spawn 'P'")
    if not gold_spawns:
        raise ValueError(f"Level {level_def.number} has no gold '$'")
    if not exit_tiles:
        raise ValueError(f"Level {level_def.number} has no exit ladder 'E'")

    return ParsedLevel(
        level_def=level_def,
        grid=grid,
        player_spawn=player_spawn,
        guard_spawns=guard_spawns,
        gold_spawns=gold_spawns,
        exit_tiles=exit_tiles,
    )
