"""Tkinter GUI frontend for Python Tetris."""

from __future__ import annotations

import json
from pathlib import Path
import time
import tkinter as tk
from typing import Dict, Optional, Set

from tetris.engine import (
    COLS,
    HIDDEN_ROWS,
    PIECE_COLORS,
    SHAPES,
    VISIBLE_ROWS,
    TetrisEngine,
)

CELL_SIZE = 32
BOARD_WIDTH = COLS * CELL_SIZE
BOARD_HEIGHT = VISIBLE_ROWS * CELL_SIZE
PREVIEW_CELL = 20

BG_DARK = "#0F121A"
PANEL_BG = "#161B26"
BOARD_BG = "#0B0E14"
GRID_LINE = "#1C2333"
BORDER_COLOR = "#2B354B"
TEXT_PRIMARY = "#E6EDF7"
TEXT_MUTED = "#8A97B2"
ACCENT = "#4FD1C5"
BANNER_GOLD = "#F6C945"


def _shade_hex(hex_color: str, factor: float) -> str:
    """Scale RGB channels of a #RRGGBB hex string by factor."""
    raw = hex_color.lstrip("#")
    r = min(255, max(0, int(int(raw[0:2], 16) * factor)))
    g = min(255, max(0, int(int(raw[2:4], 16) * factor)))
    b = min(255, max(0, int(int(raw[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


class TetrisApp:
    """Tkinter application wrapping TetrisEngine with DAS/ARR controls and crisp rendering."""

    FRAME_MS = 16
    DAS_SEC = 0.14
    ARR_SEC = 0.035
    SOFT_DROP_SEC = 0.04

    def __init__(self, high_score_path: Optional[Path] = None) -> None:
        self.root = tk.Tk()
        self.root.title("Tetris")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)

        self.high_score_path = high_score_path or (Path.home() / ".tetris_py_highscore.json")
        self.high_score = self._load_high_score()
        self.engine = TetrisEngine(next_count=3)

        self._pressed_keys: Set[str] = set()
        self._horiz_dir: int = 0
        self._das_timer: float = 0.0
        self._arr_timer: float = 0.0
        self._das_active: bool = False
        self._soft_drop_timer: float = 0.0
        self._banner_timer: float = 0.0
        self._banner_text: str = ""
        self._last_tick = time.monotonic()

        self._build_ui()
        self._bind_events()
        self._render()
        self.root.after(self.FRAME_MS, self._game_loop)

    def _load_high_score(self) -> int:
        try:
            data = json.loads(self.high_score_path.read_text(encoding="utf-8"))
            return max(0, int(data.get("high_score", 0)))
        except (OSError, ValueError, TypeError):
            return 0

    def _save_high_score(self) -> None:
        if self.engine.score <= self.high_score:
            return
        self.high_score = self.engine.score
        try:
            self.high_score_path.write_text(
                json.dumps({"high_score": self.high_score}), encoding="utf-8"
            )
        except OSError:
            pass

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=BG_DARK, padx=18, pady=18)
        outer.pack()

        # Left column: Hold + Controls
        left_col = tk.Frame(outer, bg=BG_DARK)
        left_col.grid(row=0, column=0, sticky="n", padx=(0, 16))

        self.hold_canvas = self._make_preview_box(left_col, "HOLD")

        controls_box = tk.Frame(
            left_col,
            bg=PANEL_BG,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        controls_box.pack(fill="x", pady=(14, 0))
        tk.Label(
            controls_box,
            text="CONTROLS",
            fg=TEXT_MUTED,
            bg=PANEL_BG,
            font=("Helvetica", 9, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        controls = [
            ("Move", "← / → or A / D"),
            ("Rotate CW", "↑ / X / W"),
            ("Rotate CCW", "Z"),
            ("Soft Drop", "↓ or S"),
            ("Hard Drop", "Space"),
            ("Hold", "C / Shift"),
            ("Pause", "P / Esc"),
            ("Restart", "R"),
        ]
        for action, keys in controls:
            row = tk.Frame(controls_box, bg=PANEL_BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=action, fg=TEXT_MUTED, bg=PANEL_BG, font=("Helvetica", 9)).pack(
                side="left"
            )
            tk.Label(row, text=keys, fg=TEXT_PRIMARY, bg=PANEL_BG, font=("Helvetica", 9, "bold")).pack(
                side="right"
            )

        # Center: Main playfield canvas
        board_frame = tk.Frame(
            outer,
            bg=BORDER_COLOR,
            padx=2,
            pady=2,
        )
        board_frame.grid(row=0, column=1, sticky="n")

        self.board_canvas = tk.Canvas(
            board_frame,
            width=BOARD_WIDTH,
            height=BOARD_HEIGHT,
            bg=BOARD_BG,
            highlightthickness=0,
        )
        self.board_canvas.pack()

        # Right column: Next queue + Stats + Buttons
        right_col = tk.Frame(outer, bg=BG_DARK)
        right_col.grid(row=0, column=2, sticky="n", padx=(16, 0))

        self.next_canvas = self._make_preview_box(right_col, "NEXT", height=250)

        stats_box = tk.Frame(
            right_col,
            bg=PANEL_BG,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        stats_box.pack(fill="x", pady=(14, 0))

        self._stat_vars: Dict[str, tk.StringVar] = {}
        for label in ("SCORE", "HIGH SCORE", "LEVEL", "LINES"):
            tk.Label(
                stats_box,
                text=label,
                fg=TEXT_MUTED,
                bg=PANEL_BG,
                font=("Helvetica", 9, "bold"),
            ).pack(anchor="w")
            var = tk.StringVar(value="0")
            self._stat_vars[label] = var
            tk.Label(
                stats_box,
                textvariable=var,
                fg=ACCENT if label == "SCORE" else TEXT_PRIMARY,
                bg=PANEL_BG,
                font=("Helvetica", 15, "bold"),
            ).pack(anchor="w", pady=(0, 8))

        btn_row = tk.Frame(right_col, bg=BG_DARK)
        btn_row.pack(fill="x", pady=(12, 0))

        self.pause_btn = tk.Button(
            btn_row,
            text="Pause",
            command=self._on_pause,
            bg=PANEL_BG,
            fg=TEXT_PRIMARY,
            activebackground=BORDER_COLOR,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            padx=10,
            pady=6,
            font=("Helvetica", 10, "bold"),
            takefocus=0,
        )
        self.pause_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        restart_btn = tk.Button(
            btn_row,
            text="Restart",
            command=self._on_restart,
            bg=PANEL_BG,
            fg=TEXT_PRIMARY,
            activebackground=BORDER_COLOR,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            padx=10,
            pady=6,
            font=("Helvetica", 10, "bold"),
            takefocus=0,
        )
        restart_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

    def _make_preview_box(self, parent: tk.Widget, title: str, height: int = 96) -> tk.Canvas:
        frame = tk.Frame(
            parent,
            bg=PANEL_BG,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        frame.pack(fill="x")
        tk.Label(
            frame,
            text=title,
            fg=TEXT_MUTED,
            bg=PANEL_BG,
            font=("Helvetica", 9, "bold"),
        ).pack(anchor="w", pady=(0, 6))
        canvas = tk.Canvas(
            frame,
            width=120,
            height=height,
            bg=BOARD_BG,
            highlightthickness=0,
        )
        canvas.pack()
        return canvas

    def _bind_events(self) -> None:
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.bind("<KeyRelease>", self._on_key_release)

    def _on_key_press(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        is_repeat = key in self._pressed_keys
        self._pressed_keys.add(key)

        if key in ("p", "escape") and not is_repeat:
            self._on_pause()
            return
        if key == "r" and not is_repeat:
            self._on_restart()
            return

        if self.engine.game_over or self.engine.paused:
            return

        if key in ("left", "a") and not is_repeat:
            self.engine.move(0, -1)
            self._horiz_dir = -1
            self._das_timer = 0.0
            self._arr_timer = 0.0
            self._das_active = False
        elif key in ("right", "d") and not is_repeat:
            self.engine.move(0, 1)
            self._horiz_dir = 1
            self._das_timer = 0.0
            self._arr_timer = 0.0
            self._das_active = False
        elif key in ("down", "s") and not is_repeat:
            self.engine.soft_drop()
            self._soft_drop_timer = 0.0
        elif key in ("up", "x", "w") and not is_repeat:
            self.engine.rotate(1)
        elif key in ("z", "control_l", "control_r") and not is_repeat:
            self.engine.rotate(-1)
        elif key == "space" and not is_repeat:
            self.engine.hard_drop()
            self._after_potential_lock()
        elif key in ("c", "shift_l", "shift_r") and not is_repeat:
            self.engine.hold()

        self._render()

    def _on_key_release(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        self._pressed_keys.discard(key)

        left_held = bool(self._pressed_keys & {"left", "a"})
        right_held = bool(self._pressed_keys & {"right", "d"})
        if left_held and not right_held:
            self._horiz_dir = -1
            self._das_timer = 0.0
            self._das_active = False
        elif right_held and not left_held:
            self._horiz_dir = 1
            self._das_timer = 0.0
            self._das_active = False
        elif not left_held and not right_held:
            self._horiz_dir = 0
            self._das_active = False

    def _on_pause(self) -> None:
        paused = self.engine.toggle_pause()
        self.pause_btn.configure(text="Resume" if paused else "Pause")
        self._render()

    def _on_restart(self) -> None:
        self._save_high_score()
        self.engine.reset()
        self._banner_text = ""
        self._banner_timer = 0.0
        self.pause_btn.configure(text="Pause")
        self._render()

    def _after_potential_lock(self) -> None:
        self._save_high_score()
        if self.engine.last_event:
            self._banner_text = self.engine.last_event
            self._banner_timer = 1.4

    def _handle_held_keys(self, dt: float) -> None:
        if self.engine.game_over or self.engine.paused:
            return

        if self._horiz_dir != 0:
            if not self._das_active:
                self._das_timer += dt
                if self._das_timer >= self.DAS_SEC:
                    self._das_active = True
                    self._arr_timer = 0.0
                    self.engine.move(0, self._horiz_dir)
            else:
                self._arr_timer += dt
                while self._arr_timer >= self.ARR_SEC:
                    self._arr_timer -= self.ARR_SEC
                    if not self.engine.move(0, self._horiz_dir):
                        break

        if self._pressed_keys & {"down", "s"}:
            self._soft_drop_timer += dt
            while self._soft_drop_timer >= self.SOFT_DROP_SEC:
                self._soft_drop_timer -= self.SOFT_DROP_SEC
                if not self.engine.soft_drop():
                    break

    def _game_loop(self) -> None:
        now = time.monotonic()
        dt = min(0.1, now - self._last_tick)
        self._last_tick = now

        self._handle_held_keys(dt)
        cleared = self.engine.step(dt)
        if cleared is not None:
            self._after_potential_lock()

        if self._banner_timer > 0:
            self._banner_timer = max(0.0, self._banner_timer - dt)

        self._save_high_score()
        self._render()
        self.root.after(self.FRAME_MS, self._game_loop)

    def _draw_block(
        self,
        canvas: tk.Canvas,
        x0: int,
        y0: int,
        size: int,
        color: str,
        ghost: bool = False,
    ) -> None:
        if ghost:
            canvas.create_rectangle(
                x0 + 2,
                y0 + 2,
                x0 + size - 2,
                y0 + size - 2,
                outline=color,
                width=2,
            )
            return

        light = _shade_hex(color, 1.28)
        dark = _shade_hex(color, 0.65)
        canvas.create_rectangle(x0 + 1, y0 + 1, x0 + size - 1, y0 + size - 1, fill=color, outline="")
        # Top/left highlight bevel
        canvas.create_line(x0 + 1, y0 + 1, x0 + size - 1, y0 + 1, fill=light, width=2)
        canvas.create_line(x0 + 1, y0 + 1, x0 + 1, y0 + size - 1, fill=light, width=2)
        # Bottom/right shadow bevel
        canvas.create_line(x0 + 1, y0 + size - 1, x0 + size - 1, y0 + size - 1, fill=dark, width=2)
        canvas.create_line(x0 + size - 1, y0 + 1, x0 + size - 1, y0 + size - 1, fill=dark, width=2)

    def _draw_preview_piece(
        self, canvas: tk.Canvas, kind: str, center_x: int, center_y: int, dimmed: bool = False
    ) -> None:
        cells = SHAPES[kind][0]
        min_r = min(r for r, _ in cells)
        max_r = max(r for r, _ in cells)
        min_c = min(c for _, c in cells)
        max_c = max(c for _, c in cells)
        width_px = (max_c - min_c + 1) * PREVIEW_CELL
        height_px = (max_r - min_r + 1) * PREVIEW_CELL
        start_x = center_x - width_px // 2
        start_y = center_y - height_px // 2

        color = PIECE_COLORS[kind]
        if dimmed:
            color = _shade_hex(color, 0.45)

        for r, c in cells:
            x0 = start_x + (c - min_c) * PREVIEW_CELL
            y0 = start_y + (r - min_r) * PREVIEW_CELL
            self._draw_block(canvas, x0, y0, PREVIEW_CELL, color)

    def _render(self) -> None:
        c = self.board_canvas
        c.delete("all")

        # Grid lines
        for col in range(1, COLS):
            x = col * CELL_SIZE
            c.create_line(x, 0, x, BOARD_HEIGHT, fill=GRID_LINE)
        for row in range(1, VISIBLE_ROWS):
            y = row * CELL_SIZE
            c.create_line(0, y, BOARD_WIDTH, y, fill=GRID_LINE)

        # Locked cells
        board = self.engine.visible_board()
        for r in range(VISIBLE_ROWS):
            for col in range(COLS):
                kind = board[r][col]
                if kind is not None:
                    self._draw_block(
                        c,
                        col * CELL_SIZE,
                        r * CELL_SIZE,
                        CELL_SIZE,
                        PIECE_COLORS[kind],
                    )

        # Ghost & active piece
        if not self.engine.game_over:
            cur = self.engine.current
            ghost_r = self.engine.ghost_row()
            for r, col in cur.cells(row=ghost_r):
                vis_r = r - HIDDEN_ROWS
                if 0 <= vis_r < VISIBLE_ROWS:
                    self._draw_block(
                        c,
                        col * CELL_SIZE,
                        vis_r * CELL_SIZE,
                        CELL_SIZE,
                        PIECE_COLORS[cur.kind],
                        ghost=True,
                    )
            for r, col in cur.cells():
                vis_r = r - HIDDEN_ROWS
                if 0 <= vis_r < VISIBLE_ROWS:
                    self._draw_block(
                        c,
                        col * CELL_SIZE,
                        vis_r * CELL_SIZE,
                        CELL_SIZE,
                        PIECE_COLORS[cur.kind],
                    )

        # Floating action banner (TETRIS!, T-SPIN!, COMBO)
        if self._banner_timer > 0 and self._banner_text and not self.engine.game_over:
            c.create_text(
                BOARD_WIDTH // 2,
                34,
                text=self._banner_text,
                fill=BANNER_GOLD,
                font=("Helvetica", 15, "bold"),
            )

        # Pause or Game Over overlay
        if self.engine.paused or self.engine.game_over:
            c.create_rectangle(
                0,
                0,
                BOARD_WIDTH,
                BOARD_HEIGHT,
                fill="#07090E",
                stipple="gray50",
                outline="",
            )
            title = "GAME OVER" if self.engine.game_over else "PAUSED"
            subtitle = "Press R to play again" if self.engine.game_over else "Press P or Esc to resume"
            c.create_text(
                BOARD_WIDTH // 2,
                BOARD_HEIGHT // 2 - 18,
                text=title,
                fill=TEXT_PRIMARY,
                font=("Helvetica", 24, "bold"),
            )
            c.create_text(
                BOARD_WIDTH // 2,
                BOARD_HEIGHT // 2 + 16,
                text=subtitle,
                fill=TEXT_MUTED,
                font=("Helvetica", 11),
            )

        # Hold preview
        self.hold_canvas.delete("all")
        if self.engine.hold_kind is not None:
            self._draw_preview_piece(
                self.hold_canvas,
                self.engine.hold_kind,
                60,
                48,
                dimmed=self.engine.hold_used,
            )

        # Next queue preview
        self.next_canvas.delete("all")
        for idx, kind in enumerate(self.engine.queue):
            self._draw_preview_piece(self.next_canvas, kind, 60, 44 + idx * 80)

        # Stats
        self._stat_vars["SCORE"].set(f"{self.engine.score:,}")
        self._stat_vars["HIGH SCORE"].set(f"{max(self.high_score, self.engine.score):,}")
        self._stat_vars["LEVEL"].set(str(self.engine.level))
        self._stat_vars["LINES"].set(str(self.engine.lines))

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()


def main() -> None:
    app = TetrisApp()
    app.run()
