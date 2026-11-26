"""Pure Python Tetris game engine with SRS rotation, 7-bag randomizer, hold, and ghost piece."""

from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Dict, List, Optional, Sequence, Tuple

COLS = 10
VISIBLE_ROWS = 20
HIDDEN_ROWS = 2
TOTAL_ROWS = VISIBLE_ROWS + HIDDEN_ROWS

PIECE_NAMES: Tuple[str, ...] = ("I", "O", "T", "S", "Z", "J", "L")

PIECE_COLORS: Dict[str, str] = {
    "I": "#00D8E6",
    "O": "#F0C808",
    "T": "#A64AC9",
    "S": "#38C172",
    "Z": "#E3342F",
    "J": "#3490DC",
    "L": "#F6993F",
}

# Bounding-box relative coordinates (row, col) for each piece in all 4 SRS rotation states (0=spawn, 1=R, 2=2, 3=L).
SHAPES: Dict[str, Tuple[Tuple[Tuple[int, int], ...], ...]] = {
    "I": (
        ((1, 0), (1, 1), (1, 2), (1, 3)),
        ((0, 2), (1, 2), (2, 2), (3, 2)),
        ((2, 0), (2, 1), (2, 2), (2, 3)),
        ((0, 1), (1, 1), (2, 1), (3, 1)),
    ),
    "O": (
        ((0, 1), (0, 2), (1, 1), (1, 2)),
        ((0, 1), (0, 2), (1, 1), (1, 2)),
        ((0, 1), (0, 2), (1, 1), (1, 2)),
        ((0, 1), (0, 2), (1, 1), (1, 2)),
    ),
    "T": (
        ((0, 1), (1, 0), (1, 1), (1, 2)),
        ((0, 1), (1, 1), (1, 2), (2, 1)),
        ((1, 0), (1, 1), (1, 2), (2, 1)),
        ((0, 1), (1, 0), (1, 1), (2, 1)),
    ),
    "S": (
        ((0, 1), (0, 2), (1, 0), (1, 1)),
        ((0, 1), (1, 1), (1, 2), (2, 2)),
        ((1, 1), (1, 2), (2, 0), (2, 1)),
        ((0, 0), (1, 0), (1, 1), (2, 1)),
    ),
    "Z": (
        ((0, 0), (0, 1), (1, 1), (1, 2)),
        ((0, 2), (1, 1), (1, 2), (2, 1)),
        ((1, 0), (1, 1), (2, 1), (2, 2)),
        ((0, 1), (1, 0), (1, 1), (2, 0)),
    ),
    "J": (
        ((0, 0), (1, 0), (1, 1), (1, 2)),
        ((0, 1), (0, 2), (1, 1), (2, 1)),
        ((1, 0), (1, 1), (1, 2), (2, 2)),
        ((0, 1), (1, 1), (2, 0), (2, 1)),
    ),
    "L": (
        ((0, 2), (1, 0), (1, 1), (1, 2)),
        ((0, 1), (1, 1), (2, 1), (2, 2)),
        ((1, 0), (1, 1), (1, 2), (2, 0)),
        ((0, 0), (0, 1), (1, 1), (2, 1)),
    ),
}

# Standard SRS wall kick offsets in (d_row, d_col) where positive d_row is downward and positive d_col is right.
# Converted from SRS (dx, dy) with y-up to grid (d_row = -dy, d_col = dx).
JLSTZ_KICKS: Dict[Tuple[int, int], Tuple[Tuple[int, int], ...]] = {
    (0, 1): ((0, 0), (0, -1), (-1, -1), (2, 0), (2, -1)),
    (1, 0): ((0, 0), (0, 1), (1, 1), (-2, 0), (-2, 1)),
    (1, 2): ((0, 0), (0, 1), (1, 1), (-2, 0), (-2, 1)),
    (2, 1): ((0, 0), (0, -1), (-1, -1), (2, 0), (2, -1)),
    (2, 3): ((0, 0), (0, 1), (-1, 1), (2, 0), (2, 1)),
    (3, 2): ((0, 0), (0, -1), (1, -1), (-2, 0), (-2, -1)),
    (3, 0): ((0, 0), (0, -1), (1, -1), (-2, 0), (-2, -1)),
    (0, 3): ((0, 0), (0, 1), (-1, 1), (2, 0), (2, 1)),
}

I_KICKS: Dict[Tuple[int, int], Tuple[Tuple[int, int], ...]] = {
    (0, 1): ((0, 0), (0, -2), (0, 1), (1, -2), (-2, 1)),
    (1, 0): ((0, 0), (0, 2), (0, -1), (-1, 2), (2, -1)),
    (1, 2): ((0, 0), (0, -1), (0, 2), (-2, -1), (1, 2)),
    (2, 1): ((0, 0), (0, 1), (0, -2), (2, 1), (-1, -2)),
    (2, 3): ((0, 0), (0, 2), (0, -1), (-1, 2), (2, -1)),
    (3, 2): ((0, 0), (0, -2), (0, 1), (1, -2), (-2, 1)),
    (3, 0): ((0, 0), (0, 1), (0, -2), (2, 1), (-1, -2)),
    (0, 3): ((0, 0), (0, -1), (0, 2), (-2, -1), (1, 2)),
}

LINE_CLEAR_SCORES: Dict[int, int] = {
    0: 0,
    1: 100,
    2: 300,
    3: 500,
    4: 800,
}

TSPIN_SCORES: Dict[int, int] = {
    0: 400,
    1: 800,
    2: 1200,
    3: 1600,
}


@dataclass
class Piece:
    """Active falling Tetromino state."""

    kind: str
    row: int
    col: int
    rotation: int = 0

    def cells(
        self,
        row: Optional[int] = None,
        col: Optional[int] = None,
        rotation: Optional[int] = None,
    ) -> List[Tuple[int, int]]:
        """Return occupied (row, col) coordinates for this piece."""
        r = self.row if row is None else row
        c = self.col if col is None else col
        rot = self.rotation if rotation is None else rotation % 4
        return [(r + dr, c + dc) for dr, dc in SHAPES[self.kind][rot]]


class TetrisEngine:
    """Stateful Tetris rules engine decoupled from rendering."""

    LOCK_DELAY_SEC = 0.50
    MAX_LOCK_RESETS = 15

    def __init__(
        self,
        seed: Optional[int] = None,
        next_count: int = 3,
        start_level: int = 1,
    ) -> None:
        self._rng = random.Random(seed)
        self._next_count = next_count
        self._start_level = max(1, start_level)
        self.reset()

    def reset(self) -> None:
        """Reset board, queue, score, and active piece for a new game."""
        self.board: List[List[Optional[str]]] = [
            [None for _ in range(COLS)] for _ in range(TOTAL_ROWS)
        ]
        self._bag: List[str] = []
        self.queue: List[str] = [self._draw_from_bag() for _ in range(self._next_count)]
        self.hold_kind: Optional[str] = None
        self.hold_used: bool = False

        self.score: int = 0
        self.lines: int = 0
        self.level: int = self._start_level
        self.combo: int = -1
        self.back_to_back: bool = False
        self.last_event: str = ""

        self.game_over: bool = False
        self.paused: bool = False

        self._gravity_timer: float = 0.0
        self._lock_timer: float = 0.0
        self._lock_resets: int = 0
        self._last_move_was_rotation: bool = False
        self._last_kick_index: int = 0

        self.current: Piece = self._spawn_piece(self._pop_next())

    def _draw_from_bag(self) -> str:
        if not self._bag:
            self._bag = list(PIECE_NAMES)
            self._rng.shuffle(self._bag)
        return self._bag.pop()

    def _pop_next(self) -> str:
        kind = self.queue.pop(0)
        self.queue.append(self._draw_from_bag())
        return kind

    def _spawn_piece(self, kind: str) -> Piece:
        # Spawn centered horizontally at the top of the buffer (row 0 -> visible top at row 2).
        col = 3
        row = 0
        piece = Piece(kind=kind, row=row, col=col, rotation=0)
        if not self.is_valid_position(piece.cells()):
            self.game_over = True
        else:
            # Drop one row into visible top if space permits (standard guideline entry).
            if self.is_valid_position(piece.cells(row=row + 1)):
                piece.row = row + 1
        self._gravity_timer = 0.0
        self._lock_timer = 0.0
        self._lock_resets = 0
        self._last_move_was_rotation = False
        self._last_kick_index = 0
        return piece

    def gravity_interval(self) -> float:
        """Seconds per automatic 1-row gravity step based on current level."""
        lvl = self.level - 1
        return max(0.05, (0.8 - lvl * 0.007) ** lvl)

    def is_valid_position(self, cells: Sequence[Tuple[int, int]]) -> bool:
        """Check whether all cells are inside bounds and unoccupied."""
        for r, c in cells:
            if c < 0 or c >= COLS or r >= TOTAL_ROWS:
                return False
            if r >= 0 and self.board[r][c] is not None:
                return False
        return True

    def is_grounded(self) -> bool:
        """Return True if the current piece cannot move down by 1 row."""
        return not self.is_valid_position(self.current.cells(row=self.current.row + 1))

    def _on_piece_manipulated(self) -> None:
        """Reset lock delay timer if grounded and under the reset cap."""
        if self.is_grounded() and self._lock_resets < self.MAX_LOCK_RESETS:
            self._lock_timer = 0.0
            self._lock_resets += 1

    def move(self, d_row: int, d_col: int) -> bool:
        """Attempt to translate the active piece. Returns True if moved."""
        if self.game_over or self.paused:
            return False
        new_row = self.current.row + d_row
        new_col = self.current.col + d_col
        if self.is_valid_position(self.current.cells(row=new_row, col=new_col)):
            self.current.row = new_row
            self.current.col = new_col
            self._last_move_was_rotation = False
            if d_col != 0:
                self._on_piece_manipulated()
            elif d_row > 0:
                self._gravity_timer = 0.0
            return True
        return False

    def soft_drop(self) -> bool:
        """Move active piece down 1 row and award 1 point if successful."""
        if self.move(1, 0):
            self.score += 1
            return True
        return False

    def rotate(self, steps: int = 1) -> bool:
        """Rotate active piece using SRS wall kicks (steps=1 CW, steps=-1 CCW)."""
        if self.game_over or self.paused:
            return False
        if self.current.kind == "O":
            # O piece doesn't change footprint, still counts as rotation attempt no-op.
            return True

        old_rot = self.current.rotation
        new_rot = (old_rot + steps) % 4
        kick_table = I_KICKS if self.current.kind == "I" else JLSTZ_KICKS
        kicks = kick_table.get((old_rot, new_rot), ((0, 0),))

        for idx, (dr, dc) in enumerate(kicks):
            cand_row = self.current.row + dr
            cand_col = self.current.col + dc
            if self.is_valid_position(
                self.current.cells(row=cand_row, col=cand_col, rotation=new_rot)
            ):
                self.current.row = cand_row
                self.current.col = cand_col
                self.current.rotation = new_rot
                self._last_move_was_rotation = True
                self._last_kick_index = idx
                self._on_piece_manipulated()
                return True
        return False

    def ghost_row(self) -> int:
        """Compute the lowest valid row for the current piece."""
        r = self.current.row
        while self.is_valid_position(self.current.cells(row=r + 1)):
            r += 1
        return r

    def hard_drop(self) -> int:
        """Drop current piece immediately to ghost row, score 2/cell, and lock."""
        if self.game_over or self.paused:
            return 0
        target_row = self.ghost_row()
        distance = target_row - self.current.row
        if distance > 0:
            self.current.row = target_row
            self.score += distance * 2
            self._last_move_was_rotation = False
        self.lock_current_piece()
        return distance

    def hold(self) -> bool:
        """Swap current piece with hold slot (allowed once per locked piece)."""
        if self.game_over or self.paused or self.hold_used:
            return False
        current_kind = self.current.kind
        if self.hold_kind is None:
            self.hold_kind = current_kind
            self.current = self._spawn_piece(self._pop_next())
        else:
            swap_kind = self.hold_kind
            self.hold_kind = current_kind
            self.current = self._spawn_piece(swap_kind)
        self.hold_used = True
        return True

    def _detect_tspin(self) -> bool:
        """Check 3-corner rule for T-Spin when last action was rotating a T piece."""
        if self.current.kind != "T" or not self._last_move_was_rotation:
            return False
        corners = (
            (self.current.row, self.current.col),
            (self.current.row, self.current.col + 2),
            (self.current.row + 2, self.current.col),
            (self.current.row + 2, self.current.col + 2),
        )
        occupied = 0
        for r, c in corners:
            if c < 0 or c >= COLS or r >= TOTAL_ROWS or (r >= 0 and self.board[r][c] is not None):
                occupied += 1
        return occupied >= 3

    def lock_current_piece(self) -> List[int]:
        """Lock active piece onto the board, clear completed lines, and spawn next piece.

        Returns the list of visible row indices (0..VISIBLE_ROWS-1) that were cleared.
        """
        tspin = self._detect_tspin()
        cells = self.current.cells()

        # Lock-out check: if every cell locked completely above visible area.
        all_above_visible = all(r < HIDDEN_ROWS for r, _ in cells)
        for r, c in cells:
            if 0 <= r < TOTAL_ROWS and 0 <= c < COLS:
                self.board[r][c] = self.current.kind

        if all_above_visible:
            self.game_over = True
            return []

        cleared_total_indices: List[int] = []
        new_board: List[List[Optional[str]]] = []
        for idx, row in enumerate(self.board):
            if all(cell is not None for cell in row):
                cleared_total_indices.append(idx)
            else:
                new_board.append(row)

        num_cleared = len(cleared_total_indices)
        for _ in range(num_cleared):
            new_board.insert(0, [None for _ in range(COLS)])
        self.board = new_board

        self._apply_clear_scoring(num_cleared, tspin)
        self.hold_used = False
        self.current = self._spawn_piece(self._pop_next())

        return [idx - HIDDEN_ROWS for idx in cleared_total_indices if idx >= HIDDEN_ROWS]

    def _apply_clear_scoring(self, num_cleared: int, tspin: bool) -> None:
        if num_cleared == 0:
            self.combo = -1
            if tspin:
                self.score += TSPIN_SCORES[0] * self.level
                self.last_event = "T-SPIN!"
            else:
                self.last_event = ""
            return

        self.combo += 1
        difficult = tspin or num_cleared == 4

        base = TSPIN_SCORES.get(num_cleared, 1600) if tspin else LINE_CLEAR_SCORES.get(num_cleared, 800)
        b2b_applied = False
        if difficult and self.back_to_back:
            base = (base * 3) // 2
            b2b_applied = True

        points = base * self.level
        if self.combo > 0:
            points += 50 * self.combo * self.level

        self.score += points
        self.lines += num_cleared
        self.level = self._start_level + (self.lines // 10)
        self.back_to_back = difficult

        if tspin:
            label = {1: "T-SPIN SINGLE!", 2: "T-SPIN DOUBLE!", 3: "T-SPIN TRIPLE!"}.get(
                num_cleared, "T-SPIN!"
            )
        else:
            label = {1: "SINGLE", 2: "DOUBLE", 3: "TRIPLE", 4: "TETRIS!"}.get(num_cleared, "")

        parts = []
        if b2b_applied:
            parts.append("B2B")
        if label:
            parts.append(label)
        if self.combo > 0:
            parts.append(f"{self.combo}x COMBO")
        self.last_event = " ".join(parts)

    def step(self, dt: float) -> Optional[List[int]]:
        """Advance simulation by dt seconds. Returns cleared visible row indices if a piece locked."""
        if self.game_over or self.paused:
            return None

        if self.is_grounded():
            self._lock_timer += dt
            if self._lock_timer >= self.LOCK_DELAY_SEC:
                return self.lock_current_piece()
            return None

        self._lock_timer = 0.0
        self._gravity_timer += dt
        interval = self.gravity_interval()
        while self._gravity_timer >= interval:
            self._gravity_timer -= interval
            if not self.move(1, 0):
                break
            if self.is_grounded():
                self._gravity_timer = 0.0
                break
        return None

    def toggle_pause(self) -> bool:
        """Toggle pause state when game is active."""
        if not self.game_over:
            self.paused = not self.paused
        return self.paused

    def visible_board(self) -> List[List[Optional[str]]]:
        """Return the 20x10 visible slice of the board."""
        return [list(row) for row in self.board[HIDDEN_ROWS:]]
