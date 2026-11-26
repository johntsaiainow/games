"""Curses-based Linux console UI for the Tamagotchi game."""

from __future__ import annotations

import curses
import time
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from .minigames import CatchGame, GuessGame
from .models import Pet, save_pet
from .sprites import get_sprite_frame


MIN_COLS = 54
MIN_ROWS = 22

ACTIONS: List[Tuple[str, str, str]] = [
    ("meal", "Meal", "1"),
    ("snack", "Snack", "2"),
    ("lights", "Light", "3"),
    ("play", "Play", "4"),
    ("meds", "Meds", "5"),
    ("clean", "Clean", "6"),
    ("scold", "Scold", "7"),
    ("stats", "Stats", "8"),
]


def render_bar(value: float, width: int = 8) -> str:
    """Render a compact ASCII meter bar like [#####---]."""
    ratio = max(0.0, min(1.0, value / 100.0))
    filled = int(round(ratio * width))
    return "[" + ("#" * filled) + ("-" * (width - filled)) + "]"


class TamagochiUI:
    """Interactive curses console frontend managing input, rendering, and ticks."""

    def __init__(
        self,
        stdscr: "curses._CursesWindow",
        pet: Pet,
        save_path: Path,
        speed: float = 1.0,
        use_color: bool = True,
    ) -> None:
        self.stdscr = stdscr
        self.pet = pet
        self.save_path = save_path
        self.speed = max(0.5, speed)
        self.use_color = use_color and curses.has_colors()

        self.selected_idx = 0
        self.mode = "main"  # main | stats | game_menu | guess_game | catch_game | new_pet
        self.toast = pet.status_summary()
        self.toast_until = time.monotonic() + 4.0
        self.action_anim: Optional[str] = None
        self.action_anim_until = 0.0

        self.guess_game: Optional[GuessGame] = None
        self.catch_game: Optional[CatchGame] = None
        self.name_buffer = ""

        self.frame_idx = 0
        self.last_tick = time.monotonic()
        self.last_save = time.monotonic()
        self.running = True

        self._init_curses()

    def _init_curses(self) -> None:
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.stdscr.nodelay(True)
        self.stdscr.keypad(True)
        if self.use_color:
            curses.start_color()
            try:
                curses.use_default_colors()
                bg = -1
            except curses.error:
                bg = curses.COLOR_BLACK
            curses.init_pair(1, curses.COLOR_CYAN, bg)     # Shell / frame
            curses.init_pair(2, curses.COLOR_GREEN, bg)    # Happy / good
            curses.init_pair(3, curses.COLOR_YELLOW, bg)   # Warn / highlight
            curses.init_pair(4, curses.COLOR_RED, bg)      # Alert / sick / critical
            curses.init_pair(5, curses.COLOR_MAGENTA, bg)  # Egg / special
            curses.init_pair(6, curses.COLOR_BLUE, bg)     # Sleep / night
            curses.init_pair(7, curses.COLOR_WHITE, bg)    # Normal text

    def _color(self, pair_id: int, bold: bool = False) -> int:
        attr = curses.color_pair(pair_id) if self.use_color else 0
        if bold:
            attr |= curses.A_BOLD
        return attr

    def set_toast(self, msg: str, duration: float = 3.5) -> None:
        """Display a status/feedback message for duration seconds."""
        self.toast = msg
        self.toast_until = time.monotonic() + duration

    def trigger_anim(self, kind: str, duration: float = 1.4) -> None:
        """Briefly override sprite mood (e.g. 'eating')."""
        self.action_anim = kind
        self.action_anim_until = time.monotonic() + duration

    def run(self) -> None:
        """Main 10 FPS event & simulation loop."""
        try:
            while self.running:
                now = time.monotonic()
                dt = now - self.last_tick
                self.last_tick = now

                if dt > 0:
                    events = self.pet.advance_time(dt * self.speed)
                    if events:
                        self.set_toast(events[-1], 4.5)

                if self.action_anim and now >= self.action_anim_until:
                    self.action_anim = None

                if self.mode == "catch_game" and self.catch_game is not None:
                    self.catch_game.step()
                    if self.catch_game.finished:
                        won = self.catch_game.overall_won()
                        score = self.catch_game.score
                        msg = self.pet.apply_minigame_result(won, score=score)
                        self.set_toast(f"Catch Score {score}! {msg}", 4.5)
                        self.catch_game = None
                        self.mode = "main"

                if now - self.last_save >= 10.0:
                    save_pet(self.pet, self.save_path)
                    self.last_save = now

                self.frame_idx += 1
                self._handle_input()
                self._render()
                time.sleep(0.1)
        finally:
            save_pet(self.pet, self.save_path)

    def _handle_input(self) -> None:
        while True:
            key = self.stdscr.getch()
            if key == -1:
                break
            if key == curses.KEY_RESIZE:
                continue

            if self.mode == "new_pet":
                self._handle_new_pet_key(key)
            elif self.mode == "stats":
                if key in (27, ord("i"), ord("I"), ord("\n"), ord(" "), ord("q"), ord("Q")):
                    self.mode = "main"
            elif self.mode == "game_menu":
                self._handle_game_menu_key(key)
            elif self.mode == "guess_game":
                self._handle_guess_key(key)
            elif self.mode == "catch_game":
                self._handle_catch_key(key)
            else:
                self._handle_main_key(key)

    def _handle_main_key(self, key: int) -> None:
        if key in (ord("q"), ord("Q")):
            self.running = False
            return
        if key in (ord("n"), ord("N")):
            self.name_buffer = ""
            self.mode = "new_pet"
            return

        if key in (curses.KEY_LEFT, curses.KEY_BTAB, ord("[")):
            self.selected_idx = (self.selected_idx - 1) % len(ACTIONS)
            return
        if key in (curses.KEY_RIGHT, 9, ord("]")):  # Right arrow, Tab, ]
            self.selected_idx = (self.selected_idx + 1) % len(ACTIONS)
            return
        if key in (ord("\n"), ord("\r"), ord(" "), curses.KEY_ENTER):
            self._execute_action(ACTIONS[self.selected_idx][0])
            return

        hotkeys = {
            ord("1"): "meal",
            ord("f"): "meal",
            ord("F"): "meal",
            ord("2"): "snack",
            ord("s"): "snack",
            ord("S"): "snack",
            ord("3"): "lights",
            ord("l"): "lights",
            ord("L"): "lights",
            ord("4"): "play",
            ord("p"): "play",
            ord("P"): "play",
            ord("5"): "meds",
            ord("m"): "meds",
            ord("M"): "meds",
            ord("6"): "clean",
            ord("c"): "clean",
            ord("C"): "clean",
            ord("7"): "scold",
            ord("d"): "scold",
            ord("D"): "scold",
            ord("8"): "stats",
            ord("i"): "stats",
            ord("I"): "stats",
        }
        action = hotkeys.get(key)
        if action:
            for idx, (act_id, _, _) in enumerate(ACTIONS):
                if act_id == action:
                    self.selected_idx = idx
                    break
            self._execute_action(action)

    def _execute_action(self, action: str) -> None:
        if action == "meal":
            ok, msg = self.pet.feed_meal()
            if ok:
                self.trigger_anim("eating")
            self.set_toast(msg)
        elif action == "snack":
            ok, msg = self.pet.feed_snack()
            if ok:
                self.trigger_anim("eating")
            self.set_toast(msg)
        elif action == "lights":
            _, msg = self.pet.toggle_lights()
            self.set_toast(msg)
        elif action == "play":
            if not self.pet.is_alive() or self.pet.stage == "egg" or self.pet.is_sleeping or self.pet.is_sick:
                self.set_toast(self.pet._blocked_reason())
            elif self.pet.energy <= 12.0:
                self.set_toast(f"{self.pet.name} is too tired to play! Rest first.")
            else:
                self.mode = "game_menu"
        elif action == "meds":
            _, msg = self.pet.give_medicine()
            self.set_toast(msg)
        elif action == "clean":
            _, msg = self.pet.clean()
            self.set_toast(msg)
        elif action == "scold":
            _, msg = self.pet.discipline_pet()
            self.set_toast(msg)
        elif action == "stats":
            self.mode = "stats"

    def _handle_game_menu_key(self, key: int) -> None:
        if key in (27, ord("q"), ord("Q")):
            self.mode = "main"
        elif key in (ord("1"), ord("g"), ord("G")):
            self.guess_game = GuessGame()
            self.mode = "guess_game"
            self.set_toast("Guess which way your pet will look!")
        elif key in (ord("2"), ord("c"), ord("C")):
            self.catch_game = CatchGame()
            self.mode = "catch_game"

    def _handle_guess_key(self, key: int) -> None:
        if self.guess_game is None:
            self.mode = "main"
            return
        if key in (27, ord("q"), ord("Q")):
            self.guess_game = None
            self.mode = "main"
            self.set_toast("Exited mini-game.")
            return

        choice = None
        if key in (curses.KEY_LEFT, ord("a"), ord("A"), ord("l"), ord("L"), ord("1")):
            choice = "L"
        elif key in (curses.KEY_RIGHT, ord("d"), ord("D"), ord("r"), ord("R"), ord("2")):
            choice = "R"

        if choice:
            _, msg = self.guess_game.guess(choice)
            if self.guess_game.finished:
                won = self.guess_game.overall_won()
                reward_msg = self.pet.apply_minigame_result(won, score=self.guess_game.wins)
                self.set_toast(f"{msg} | {reward_msg}", 4.5)
                self.guess_game = None
                self.mode = "main"
            else:
                self.set_toast(msg)

    def _handle_catch_key(self, key: int) -> None:
        if self.catch_game is None:
            self.mode = "main"
            return
        if key in (27, ord("q"), ord("Q")):
            self.catch_game = None
            self.mode = "main"
            self.set_toast("Exited Catch Treats.")
            return
        if key in (curses.KEY_LEFT, ord("a"), ord("A"), ord("h")):
            self.catch_game.move(-2)
        elif key in (curses.KEY_RIGHT, ord("d"), ord("D"), ord("l")):
            self.catch_game.move(2)

    def _handle_new_pet_key(self, key: int) -> None:
        if key == 27:  # Esc cancels
            self.mode = "main"
            return
        if key in (ord("\n"), ord("\r"), curses.KEY_ENTER):
            new_name = self.name_buffer.strip() or "Tama"
            self.pet = Pet(name=new_name[:12])
            save_pet(self.pet, self.save_path)
            self.mode = "main"
            self.set_toast(f"A new egg named {self.pet.name} appeared!", 4.0)
            return
        if key in (curses.KEY_BACKSPACE, 127, 8):
            self.name_buffer = self.name_buffer[:-1]
        elif 32 <= key <= 126 and len(self.name_buffer) < 12:
            self.name_buffer += chr(key)

    def _safe_add(self, y: int, x: int, text: str, attr: int = 0) -> None:
        max_y, max_x = self.stdscr.getmaxyx()
        if y < 0 or y >= max_y or x >= max_x:
            return
        if x < 0:
            text = text[-x:]
            x = 0
        avail = max_x - x
        if avail <= 0:
            return
        # Avoid writing to the absolute bottom-right cell which raises curses.error
        if y == max_y - 1 and len(text) >= avail:
            text = text[: max(0, avail - 1)]
        else:
            text = text[:avail]
        if not text:
            return
        try:
            self.stdscr.addstr(y, x, text, attr)
        except curses.error:
            pass

    def _render(self) -> None:
        self.stdscr.erase()
        max_y, max_x = self.stdscr.getmaxyx()

        if max_y < MIN_ROWS or max_x < MIN_COLS:
            msg1 = "Terminal too small for Tamagotchi!"
            msg2 = f"Need at least {MIN_COLS}x{MIN_ROWS}, got {max_x}x{max_y}."
            self._safe_add(max(0, max_y // 2 - 1), max(0, (max_x - len(msg1)) // 2), msg1, self._color(3, True))
            self._safe_add(max(0, max_y // 2), max(0, (max_x - len(msg2)) // 2), msg2, self._color(7))
            self.stdscr.refresh()
            return

        shell_w = 52
        shell_h = 21
        top = max(0, (max_y - shell_h) // 2)
        left = max(0, (max_x - shell_w) // 2)

        # Outer Tamagotchi shell
        shell_attr = self._color(1, True)
        self._safe_add(top, left, "  ." + ("-" * (shell_w - 6)) + ".  ", shell_attr)
        self._safe_add(top + 1, left, " /" + " TAMAGOCHI CONSOLE ".center(shell_w - 4, " ") + "\\ ", shell_attr)
        for row in range(2, shell_h - 2):
            self._safe_add(top + row, left, "|" + (" " * (shell_w - 2)) + "|", shell_attr)
        self._safe_add(top + shell_h - 2, left, " \\" + ("_" * (shell_w - 4)) + "/ ", shell_attr)

        # Top action icon strip inside shell (row +2)
        self._render_action_bar(top + 2, left + 2, shell_w - 4)

        # Inner LCD box (rows +3 .. +15, width 46)
        lcd_x = left + 3
        lcd_w = shell_w - 6
        lcd_top = top + 3
        lcd_h = 13
        border_attr = self._color(6 if self.pet.lights_off else 7, True)
        self._safe_add(lcd_top, lcd_x, "+" + ("-" * (lcd_w - 2)) + "+", border_attr)
        for r in range(1, lcd_h - 1):
            self._safe_add(lcd_top + r, lcd_x, "|" + (" " * (lcd_w - 2)) + "|", border_attr)
        self._safe_add(lcd_top + lcd_h - 1, lcd_x, "+" + ("-" * (lcd_w - 2)) + "+", border_attr)

        # Header line inside LCD (lcd_top + 1)
        stage_label = self.pet.stage.upper()
        if self.pet.stage == "adult":
            stage_label = f"ADULT:{self.pet.variant.upper()}"
        alert = " [!]" if self.pet.needs_attention() else ""
        speed_tag = f" {self.speed:.0f}x" if self.speed > 1.0 else ""
        header = f" {self.pet.name} | {stage_label} | {self.pet.formatted_age()}{speed_tag}{alert}"
        header_attr = self._color(4 if alert else 5, True)
        self._safe_add(lcd_top + 1, lcd_x + 1, header[: lcd_w - 2].ljust(lcd_w - 2), header_attr)

        # Divider
        self._safe_add(lcd_top + 2, lcd_x + 1, "-" * (lcd_w - 2), border_attr)

        # Render mode-specific LCD body (rows lcd_top+3 .. lcd_top+11 -> 9 rows, width 44)
        body_y = lcd_top + 3
        body_x = lcd_x + 1
        body_w = lcd_w - 2
        if self.mode == "stats":
            self._render_stats_body(body_y, body_x, body_w)
        elif self.mode == "game_menu":
            self._render_game_menu(body_y, body_x, body_w)
        elif self.mode == "guess_game":
            self._render_guess_game(body_y, body_x, body_w)
        elif self.mode == "catch_game":
            self._render_catch_game(body_y, body_x, body_w)
        elif self.mode == "new_pet":
            self._render_new_pet(body_y, body_x, body_w)
        else:
            self._render_main_body(body_y, body_x, body_w)

        # Toast / status message (top + 16)
        now = time.monotonic()
        msg = self.toast if now < self.toast_until else self.pet.status_summary()
        toast_attr = self._color(4 if self.pet.needs_attention() else 2, True)
        self._safe_add(top + 16, left + 2, msg[: shell_w - 4].center(shell_w - 4), toast_attr)

        # Quick meter summary (top + 17)
        meters = (
            f"Hng:{int(self.pet.hunger):3d}% "
            f"Hap:{int(self.pet.happiness):3d}% "
            f"Eng:{int(self.pet.energy):3d}% "
            f"Hlt:{int(self.pet.health):3d}%"
        )
        self._safe_add(top + 17, left + 2, meters.center(shell_w - 4), self._color(7))

        # Controls legend below shell
        controls = "[Arrows/Tab] Select  [Enter] Act  [N] New  [Q] Quit"
        hotkeys = "Keys: [F]eed [S]nack [L]ight [P]lay [M]ed [C]lean [D]isc [I]nfo"
        self._safe_add(top + shell_h, left, controls.center(shell_w), self._color(3))
        self._safe_add(top + shell_h + 1, left, hotkeys.center(shell_w), self._color(7))

        self.stdscr.refresh()

    def _render_action_bar(self, y: int, x: int, width: int) -> None:
        cursor_x = x
        for idx, (_, label, key_num) in enumerate(ACTIONS):
            token = f"{key_num}:{label}"
            if idx == self.selected_idx:
                attr = self._color(3, True) | curses.A_REVERSE
            else:
                attr = self._color(7)
            if cursor_x + len(token) + 1 <= x + width:
                self._safe_add(y, cursor_x, token, attr)
                cursor_x += len(token) + 1

    def _render_main_body(self, y: int, x: int, w: int) -> None:
        mood = self.pet.mood()
        # Slow animation toggle every ~4 ticks (0.4s)
        anim_step = self.frame_idx // 4
        sprite = get_sprite_frame(
            stage=self.pet.stage,
            mood=mood,
            variant=self.pet.variant,
            frame_idx=anim_step,
            action_override=self.action_anim,
        )

        # Slight horizontal wander when idle/happy
        wander = 0
        if self.pet.stage not in ("egg", "dead") and mood in ("idle", "happy") and not self.action_anim:
            cycle = (self.frame_idx // 5) % 4
            wander = (0, 2, 0, -2)[cycle]

        sprite_attr = self._color(
            6 if self.pet.lights_off else (4 if mood in ("sick", "sad", "dead") else (2 if mood == "happy" else 7)),
            bold=True,
        )

        for i, line in enumerate(sprite):
            sx = x + max(0, (w - len(line)) // 2 + wander)
            self._safe_add(y + 1 + i, sx, line, sprite_attr)

        # Render night stars if lights are off
        if self.pet.lights_off and self.pet.is_alive():
            self._safe_add(y, x + 2, "*  .   NIGHT   .  *", self._color(6, True))
        elif self.pet.misbehaving:
            self._safe_add(y, x + 2, "! NAUGHTY !", self._color(3, True))
        elif self.pet.is_sick:
            self._safe_add(y, x + w - 11, "[SICK!]", self._color(4, True))

        # Render poops on the floor (row y + 7)
        if self.pet.poops > 0:
            poop_str = ("~@~ " * self.pet.poops).strip()
            self._safe_add(y + 7, x + w - len(poop_str) - 2, poop_str, self._color(3, True))

        # Ground line
        self._safe_add(y + 8, x, "." * w, self._color(1))

    def _render_stats_body(self, y: int, x: int, w: int) -> None:
        p = self.pet
        lines = [
            f"Hunger  {render_bar(p.hunger)} {int(p.hunger):3d}%   Weight: {p.weight} lb",
            f"Happy   {render_bar(p.happiness)} {int(p.happiness):3d}%   Poops : {p.poops}",
            f"Energy  {render_bar(p.energy)} {int(p.energy):3d}%   Wins  : {p.games_won}",
            f"Health  {render_bar(p.health)} {int(p.health):3d}%   Meals : {p.meals_eaten}",
            f"Clean   {render_bar(p.cleanliness)} {int(p.cleanliness):3d}%   Snacks: {p.snacks_eaten}",
            f"Discip  {render_bar(p.discipline)} {int(p.discipline):3d}%   Mistks: {p.care_mistakes}",
            "",
            "Press [Enter], [I], or [Esc] to return",
        ]
        for idx, line in enumerate(lines):
            attr = self._color(3, True) if idx == len(lines) - 1 else self._color(7)
            self._safe_add(y + idx, x + 1, line[: w - 2], attr)

    def _render_game_menu(self, y: int, x: int, w: int) -> None:
        lines = [
            "=== MINI-GAMES ===",
            "",
            "[1] Left/Right Guess",
            "    Predict which way your pet looks!",
            "[2] Catch Falling Treats",
            "    Catch (*), dodge (X) bombs!",
            "",
            "Press [1], [2], or [Esc] to cancel",
        ]
        for idx, line in enumerate(lines):
            attr = self._color(3, True) if idx in (0, 2, 4) else self._color(7)
            self._safe_add(y + idx, x + 2, line[: w - 4], attr)

    def _render_guess_game(self, y: int, x: int, w: int) -> None:
        g = self.guess_game
        if g is None:
            return
        sprite = get_sprite_frame(self.pet.stage, "happy", self.pet.variant, self.frame_idx // 3)
        self._safe_add(y, x + 2, f"GUESS! Round {g.round_num}/{g.total_rounds}   Wins: {g.wins}", self._color(3, True))
        for i, line in enumerate(sprite):
            self._safe_add(y + 1 + i, x + (w - len(line)) // 2, line, self._color(2, True))
        hint = ""
        if g.actual_dir:
            arrow = "<<< LEFT" if g.actual_dir == "L" else "RIGHT >>>"
            hint = f"Last look: {arrow}"
        self._safe_add(y + 6, x + 2, hint.center(w - 4), self._color(5, True))
        self._safe_add(y + 8, x + 2, "[A/<-] Left   [D/->] Right   [Esc] Exit", self._color(7))

    def _render_catch_game(self, y: int, x: int, w: int) -> None:
        cg = self.catch_game
        if cg is None:
            return
        hud = f"Score:{cg.score}  Lives:{'<3 '*cg.lives:<6}  T:{cg.ticks_remaining//10:2d}s"
        self._safe_add(y, x + 1, hud[: w - 2], self._color(3, True))

        offset_x = x + (w - cg.width) // 2
        grid = [[" " for _ in range(cg.width)] for _ in range(cg.height)]
        for item in cg.items:
            if 0 <= item.y < cg.height and 0 <= item.x < cg.width:
                grid[item.y][item.x] = "*" if item.kind == "treat" else "X"

        # Draw catcher on bottom row
        py = cg.height - 1
        for dx, ch in ((-1, "\\"), (0, "o"), (1, "/")):
            px = cg.player_x + dx
            if 0 <= px < cg.width:
                grid[py][px] = ch

        for r, row_chars in enumerate(grid):
            row_str = "".join(row_chars)
            self._safe_add(y + 1 + r, offset_x, row_str, self._color(2 if r == py else 7, True))

    def _render_new_pet(self, y: int, x: int, w: int) -> None:
        lines = [
            "=== ADOPT A NEW EGG ===",
            "",
            "Enter pet name (max 12 chars):",
            f"  > {self.name_buffer}_",
            "",
            "[Enter] Confirm (default: Tama)",
            "[Esc]   Cancel",
        ]
        for idx, line in enumerate(lines):
            attr = self._color(3, True) if idx in (0, 3) else self._color(7)
            self._safe_add(y + 1 + idx, x + 2, line[: w - 4], attr)
