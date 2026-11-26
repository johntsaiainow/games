"""Integrity and reachability tests for all handcrafted levels."""

from rode_runner.constants import GRID_COLS, GRID_ROWS
from rode_runner.engine import verify_level_reachability
from rode_runner.levels import LEVELS, parse_level


def test_all_levels_parse_and_have_valid_dimensions() -> None:
    assert len(LEVELS) == 8
    for idx, lvl in enumerate(LEVELS, start=1):
        assert lvl.number == idx
        assert len(lvl.rows) == GRID_ROWS
        for row in lvl.rows:
            assert len(row) == GRID_COLS
        parsed = parse_level(lvl)
        assert parsed.player_spawn is not None
        assert len(parsed.gold_spawns) >= 1
        assert len(parsed.exit_tiles) >= 1


def test_all_levels_are_reachable() -> None:
    for lvl in LEVELS:
        errors = verify_level_reachability(lvl)
        assert errors == [], f"Level {lvl.number} failed reachability: {errors}"
