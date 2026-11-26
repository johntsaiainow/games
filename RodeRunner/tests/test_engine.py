"""Simulation tests for Rode Runner core mechanics."""

from rode_runner.constants import (
    FIXED_DT,
    GRID_COLS,
    HOLE_OPEN_TIME,
    SCORE_CRUSH_GUARD,
    SCORE_GOLD,
    SCORE_LEVEL_CLEAR,
    SCORE_TRAP_GUARD,
    Tile,
)
from rode_runner.engine import GameState, InputState
from rode_runner.levels import LevelDef


def _make_test_level(custom_rows: list[str]) -> LevelDef:
    assert len(custom_rows) == 16
    padded = tuple(r.ljust(GRID_COLS, ".")[:GRID_COLS] for r in custom_rows)
    return LevelDef(number=99, name="TEST", subtitle="Test level", rows=padded)


def _blank_rows() -> list[str]:
    rows = ["." * GRID_COLS for _ in range(15)]
    rows.append("@" * GRID_COLS)
    return rows


def test_dig_trap_crush_and_gold_drop() -> None:
    rows = _blank_rows()
    # Floor of bricks at row 14, player at (4, 13), gold at (7, 13), guard at (9, 13)
    rows[14] = "#" * GRID_COLS
    r13 = list("." * GRID_COLS)
    r13[4] = "P"
    r13[7] = "$"
    r13[9] = "G"
    r13[27] = "$"  # extra gold so level stays open
    rows[13] = "".join(r13)
    rows[0] = "E" + "." * (GRID_COLS - 1)

    state = GameState(_make_test_level(rows))

    # Player digs right at (5, 14)
    state.step(FIXED_DT, InputState(dig_right=True))
    assert (5, 14) in state.dug_holes
    assert "dig" in state.pop_sound_events()

    # Step simulation so guard walks left, picks up gold at (7, 13), and falls into dug hole (5, 14)
    trapped = False
    for _ in range(int(4.0 / FIXED_DT)):
        state.step(FIXED_DT, InputState())
        if state.guards[0].state == "TRAPPED":
            trapped = True
            break

    assert trapped, "Guard should walk into dug hole and get trapped"
    assert state.guards[0].trapped_hole == (5, 14)
    assert not state.guards[0].carrying_gold
    assert (5, 13) in state.gold_items  # Dropped directly above the hole
    assert state.score >= SCORE_TRAP_GUARD

    # Player walks right across trapped guard's head and collects dropped gold!
    for _ in range(int(1.2 / FIXED_DT)):
        state.step(FIXED_DT, InputState(right=True))

    assert (5, 13) not in state.gold_items
    assert not state.player_dead

    # Wait until hole refills and crushes the guard
    crushed = False
    for _ in range(int((HOLE_OPEN_TIME + 0.5) / FIXED_DT)):
        state.step(FIXED_DT, InputState())
        if state.guards[0].state == "RESPAWNING":
            crushed = True
            break

    assert crushed
    assert state.score >= SCORE_TRAP_GUARD + SCORE_CRUSH_GUARD


def test_cannot_dig_under_ladder_or_gold_or_solid() -> None:
    rows = _blank_rows()
    rows[14] = "#" * 10 + "@" + "#" * 17
    r13 = list("." * GRID_COLS)
    r13[4] = "P"
    r13[3] = "H"
    r13[5] = "$"
    rows[13] = "".join(r13)
    rows[0] = "E" + "." * (GRID_COLS - 1)

    state = GameState(_make_test_level(rows))
    state.step(FIXED_DT, InputState(dig_left=True))
    assert (3, 14) not in state.dug_holes  # Under ladder

    state.step(FIXED_DT, InputState(dig_right=True))
    assert (5, 14) not in state.dug_holes  # Under gold

    # Move onto (9, 13) and try digging solid '@' at (10, 14)
    state.player.x = 9.0
    state.step(FIXED_DT, InputState(dig_right=True))
    assert (10, 14) not in state.dug_holes


def test_trapdoor_causes_fall() -> None:
    rows = _blank_rows()
    rows[11] = "###X" + "#" * (GRID_COLS - 4)
    r10 = list("." * GRID_COLS)
    r10[2] = "P"
    r10[20] = "$"
    rows[10] = "".join(r10)
    rows[0] = "E" + "." * (GRID_COLS - 1)

    state = GameState(_make_test_level(rows))
    for _ in range(int(1.2 / FIXED_DT)):
        state.step(FIXED_DT, InputState(right=True))

    assert state.player.y > 11.5
    assert (3, 11) in state.triggered_trapdoors


def test_monkey_bar_traverse_and_drop() -> None:
    rows = _blank_rows()
    rows[8] = ".H-----" + "." * (GRID_COLS - 7)
    for rr in range(9, 14):
        rows[rr] = ".H" + "." * (GRID_COLS - 2)
    rows[14] = "#" * GRID_COLS
    r13 = list(rows[13])
    r13[1] = "P"
    r13[20] = "$"
    rows[13] = "".join(r13)
    rows[0] = "E" + "." * (GRID_COLS - 1)

    state = GameState(_make_test_level(rows))
    # Climb up ladder from (1, 13) to row 8
    for _ in range(int(1.15 / FIXED_DT)):
        state.step(FIXED_DT, InputState(up=True))
    assert abs(state.player.y - 8.0) < 0.25

    # Traverse right onto monkey bar
    for _ in range(int(0.8 / FIXED_DT)):
        state.step(FIXED_DT, InputState(right=True))
    assert state.player.x > 3.0
    assert abs(state.player.y - 8.0) < 0.2

    # Drop off monkey bar
    for _ in range(int(1.2 / FIXED_DT)):
        state.step(FIXED_DT, InputState(down=True))
    assert abs(state.player.y - 13.0) < 0.1


def test_collect_all_gold_reveals_exit_and_clears_level() -> None:
    rows = _blank_rows()
    rows[0] = "..E" + "." * (GRID_COLS - 3)
    rows[1] = "..E" + "." * (GRID_COLS - 3)
    rows[2] = "..E" + "." * (GRID_COLS - 3)
    rows[3] = "#H#" + "#" * (GRID_COLS - 3)
    rows[4] = ".H." + "." * (GRID_COLS - 3)
    r2 = list(rows[2])
    r2[1] = "P"
    r2[2] = "$"
    rows[2] = "".join(r2)

    state = GameState(_make_test_level(rows))
    assert not state.exit_revealed

    # Walk right onto (2, 2) to collect the only gold
    for _ in range(int(0.20 / FIXED_DT)):
        state.step(FIXED_DT, InputState(right=True))

    assert state.exit_revealed
    assert state.score == SCORE_GOLD
    assert Tile.LADDER == state.effective_tile(2, 1)

    # Climb exit ladder up to top
    for _ in range(int(1.0 / FIXED_DT)):
        state.step(FIXED_DT, InputState(up=True))

    assert state.level_cleared
    assert state.score == SCORE_GOLD + SCORE_LEVEL_CLEAR


def test_headless_app_smoke(monkeypatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from rode_runner.app import RodeRunnerApp

    app = RodeRunnerApp()
    app.start_new_run(0)
    app.screen_state = "PLAYING"
    app.run(max_frames=10)
