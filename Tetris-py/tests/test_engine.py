"""Unit tests for the Tetris game engine."""

import unittest

from tetris.engine import COLS, HIDDEN_ROWS, PIECE_NAMES, TOTAL_ROWS, TetrisEngine


class TestTetrisEngine(unittest.TestCase):
    def test_seven_bag_randomizer(self) -> None:
        engine = TetrisEngine(seed=42, next_count=3)
        drawn = [engine.current.kind]
        for i in range(13):
            # Spread drops across columns and clear board periodically so we don't top out.
            if i % 5 == 4:
                engine.board = [[None for _ in range(COLS)] for _ in range(TOTAL_ROWS)]
            engine.hard_drop()
            self.assertFalse(engine.game_over)
            drawn.append(engine.current.kind)
        self.assertEqual(set(drawn[:7]), set(PIECE_NAMES))
        self.assertEqual(set(drawn[7:14]), set(PIECE_NAMES))

    def test_movement_and_boundaries(self) -> None:
        engine = TetrisEngine(seed=1)
        while engine.move(0, -1):
            pass
        min_col = min(c for _, c in engine.current.cells())
        self.assertEqual(min_col, 0)
        self.assertFalse(engine.move(0, -1))

        while engine.move(0, 1):
            pass
        max_col = max(c for _, c in engine.current.cells())
        self.assertEqual(max_col, COLS - 1)
        self.assertFalse(engine.move(0, 1))

    def test_srs_wall_kick(self) -> None:
        engine = TetrisEngine(seed=0)
        engine.current.kind = "I"
        engine.current.rotation = 0
        engine.current.row = 5
        # Place I piece flush against right wall and rotate CW to vertical.
        engine.current.col = COLS - 4
        self.assertTrue(engine.rotate(1))
        self.assertEqual(engine.current.rotation, 1)
        for r, c in engine.current.cells():
            self.assertGreaterEqual(c, 0)
            self.assertLess(c, COLS)
            self.assertLess(r, TOTAL_ROWS)

        # Rotate against left wall from state 1 -> 2 -> 3.
        engine.current.col = -1
        self.assertTrue(engine.rotate(1))
        for _, c in engine.current.cells():
            self.assertGreaterEqual(c, 0)
            self.assertLess(c, COLS)

    def test_ghost_and_hard_drop_scoring(self) -> None:
        engine = TetrisEngine(seed=7)
        start_row = engine.current.row
        ghost = engine.ghost_row()
        self.assertGreater(ghost, start_row)

        dist = engine.hard_drop()
        self.assertEqual(dist, ghost - start_row)
        self.assertEqual(engine.score, dist * 2)

    def test_line_clear_tetris_and_level_progression(self) -> None:
        engine = TetrisEngine(seed=3)
        # Fill bottom 4 rows except column 0, then drop a vertical I piece into column 0.
        for r in range(TOTAL_ROWS - 4, TOTAL_ROWS):
            for c in range(1, COLS):
                engine.board[r][c] = "J"

        engine.current.kind = "I"
        engine.current.rotation = 1  # vertical at col offset 2
        engine.current.row = 2
        engine.current.col = -2  # occupies col 0

        engine.hard_drop()
        self.assertEqual(engine.lines, 4)
        self.assertTrue(engine.back_to_back)
        self.assertIn("TETRIS!", engine.last_event)
        # Bottom 4 rows should now be cleared.
        for c in range(COLS):
            self.assertIsNone(engine.board[TOTAL_ROWS - 1][c])

    def test_level_up_every_ten_lines(self) -> None:
        engine = TetrisEngine(seed=5)
        engine._apply_clear_scoring(4, False)
        engine._apply_clear_scoring(4, False)
        engine._apply_clear_scoring(2, False)
        self.assertEqual(engine.lines, 10)
        self.assertEqual(engine.level, 2)

    def test_hold_mechanics(self) -> None:
        engine = TetrisEngine(seed=9)
        first = engine.current.kind
        second = engine.queue[0]

        self.assertTrue(engine.hold())
        self.assertEqual(engine.hold_kind, first)
        self.assertEqual(engine.current.kind, second)
        self.assertTrue(engine.hold_used)
        # Cannot hold twice before locking.
        self.assertFalse(engine.hold())

        engine.hard_drop()
        self.assertFalse(engine.hold_used)
        third = engine.current.kind
        self.assertTrue(engine.hold())
        self.assertEqual(engine.hold_kind, third)
        self.assertEqual(engine.current.kind, first)

    def test_lock_delay_and_game_over(self) -> None:
        engine = TetrisEngine(seed=11)
        # Drop current piece onto floor without hard_drop, then advance time past lock delay.
        engine.current.row = engine.ghost_row()
        self.assertTrue(engine.is_grounded())
        self.assertIsNone(engine.step(0.25))
        cleared = engine.step(0.30)
        self.assertEqual(cleared, [])

        # Fill spawn columns (3..6) without completing full lines to trigger block-out on next spawn.
        for r in range(HIDDEN_ROWS + 2):
            for c in range(3, 7):
                engine.board[r][c] = "Z"
        engine.hard_drop()
        self.assertTrue(engine.game_over)

    def test_pause_blocks_actions(self) -> None:
        engine = TetrisEngine(seed=13)
        start_col = engine.current.col
        self.assertTrue(engine.toggle_pause())
        self.assertFalse(engine.move(0, -1))
        self.assertEqual(engine.current.col, start_col)
        self.assertEqual(engine.hard_drop(), 0)
        self.assertIsNone(engine.step(1.0))
        self.assertFalse(engine.toggle_pause())
        self.assertTrue(engine.move(0, -1))


if __name__ == "__main__":
    unittest.main()
