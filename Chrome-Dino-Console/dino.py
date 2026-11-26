#!/usr/bin/env python3
"""Chrome Offline Dino game for the Linux console."""

from __future__ import annotations

import argparse
import curses
import os
import sys
import time
from typing import Optional

from engine import DinoEngine, GamePhase
from sprites import CLOUD_SPRITE, MOON_PHASES, Sprite

MIN_WIDTH = 50
MIN_HEIGHT = 15
TARGET_FPS = 60.0


class ColorPalette:
    """Manages curses color pairs for day and night modes."""

    DAY_DEFAULT = 1
    DAY_DINO = 2
    DAY_CACTUS = 3
    DAY_PTERO = 4
    DAY_CLOUD = 5
    DAY_HUD = 6

    NIGHT_DEFAULT = 7
    NIGHT_DINO = 8
    NIGHT_CACTUS = 9
    NIGHT_PTERO = 10
    NIGHT_STAR = 11
    NIGHT_HUD = 12

    def __init__(self, use_color: bool, light_day: bool) -> None:
        self.enabled = False
        self.light_day = light_day
        if not use_color or not curses.has_colors():
            return
        try:
            curses.start_color()
            curses.use_default_colors()
            day_bg = curses.COLOR_WHITE if light_day else -1
            day_fg = curses.COLOR_BLACK if light_day else -1
            night_bg = curses.COLOR_BLACK
            night_fg = curses.COLOR_WHITE

            curses.init_pair(self.DAY_DEFAULT, day_fg, day_bg)
            curses.init_pair(self.DAY_DINO, curses.COLOR_BLACK if light_day else curses.COLOR_WHITE, day_bg)
            curses.init_pair(self.DAY_CACTUS, curses.COLOR_GREEN, day_bg)
            curses.init_pair(self.DAY_PTERO, curses.COLOR_RED if light_day else curses.COLOR_CYAN, day_bg)
            curses.init_pair(self.DAY_CLOUD, curses.COLOR_BLUE if light_day else curses.COLOR_CYAN, day_bg)
            curses.init_pair(self.DAY_HUD, day_fg, day_bg)

            curses.init_pair(self.NIGHT_DEFAULT, night_fg, night_bg)
            curses.init_pair(self.NIGHT_DINO, curses.COLOR_WHITE, night_bg)
            curses.init_pair(self.NIGHT_CACTUS, curses.COLOR_GREEN, night_bg)
            curses.init_pair(self.NIGHT_PTERO, curses.COLOR_MAGENTA, night_bg)
            curses.init_pair(self.NIGHT_STAR, curses.COLOR_YELLOW, night_bg)
            curses.init_pair(self.NIGHT_HUD, curses.COLOR_YELLOW, night_bg)
            self.enabled = True
        except curses.error:
            self.enabled = False

    def attr(self, pair_id: int, extra: int = 0) -> int:
        if not self.enabled:
            return extra
        return curses.color_pair(pair_id) | extra


def draw_clipped(
    stdscr: curses.window,
    y: int,
    x: int,
    text: str,
    max_y: int,
    max_x: int,
    attr: int = 0,
) -> None:
    """Draw a string clipped safely to screen bounds without raising curses errors."""
    if y < 0 or y >= max_y or not text:
        return
    start_x = x
    if start_x < 0:
        cut = -start_x
        if cut >= len(text):
            return
        text = text[cut:]
        start_x = 0
    if start_x >= max_x:
        return
    avail = max_x - start_x
    if y == max_y - 1:
        avail -= 1  # Avoid writing bottom-right corner cell
    if avail <= 0:
        return
    clipped = text[:avail]
    try:
        stdscr.addstr(y, start_x, clipped, attr)
    except curses.error:
        pass


def draw_sprite(
    stdscr: curses.window,
    top_y: int,
    left_x: int,
    sprite: Sprite,
    max_y: int,
    max_x: int,
    attr: int = 0,
) -> None:
    for row_idx, line in enumerate(sprite.lines):
        # Draw non-space segments so background sky/stars aren't erased by padding
        col = 0
        n = len(line)
        while col < n:
            if line[col] == " ":
                col += 1
                continue
            end = col + 1
            while end < n and line[end] != " ":
                end += 1
            draw_clipped(
                stdscr,
                top_y + row_idx,
                left_x + col,
                line[col:end],
                max_y,
                max_x,
                attr,
            )
            col = end


def render_frame(
    stdscr: curses.window,
    engine: DinoEngine,
    palette: ColorPalette,
) -> None:
    max_y, max_x = stdscr.getmaxyx()
    night = engine.is_night

    if palette.enabled:
        bg_pair = ColorPalette.NIGHT_DEFAULT if night else ColorPalette.DAY_DEFAULT
        stdscr.bkgd(" ", curses.color_pair(bg_pair))
    elif night:
        stdscr.bkgd(" ", curses.A_NORMAL)
    else:
        stdscr.bkgd(" ", curses.A_NORMAL)

    stdscr.erase()

    if max_y < MIN_HEIGHT or max_x < MIN_WIDTH:
        msg1 = "Terminal too small for Dino!"
        msg2 = f"Need {MIN_WIDTH}x{MIN_HEIGHT}, got {max_x}x{max_y}"
        draw_clipped(stdscr, max_y // 2 - 1, max(0, (max_x - len(msg1)) // 2), msg1, max_y, max_x, curses.A_BOLD)
        draw_clipped(stdscr, max_y // 2, max(0, (max_x - len(msg2)) // 2), msg2, max_y, max_x)
        stdscr.refresh()
        return

    ground_y = engine.ground_y
    default_attr = palette.attr(
        ColorPalette.NIGHT_DEFAULT if night else ColorPalette.DAY_DEFAULT
    )

    # Sky: Stars & Moon in night mode
    if night:
        star_attr = palette.attr(ColorPalette.NIGHT_STAR, curses.A_DIM)
        for star in engine.stars:
            draw_clipped(stdscr, star.y, int(round(star.x)), star.glyph, max_y, max_x, star_attr)
        moon_idx = (engine.score // engine.NIGHT_INTERVAL) % len(MOON_PHASES)
        moon = MOON_PHASES[moon_idx]
        moon_x = max(2, max_x - 24)
        moon_attr = palette.attr(ColorPalette.NIGHT_STAR, curses.A_BOLD)
        for idx, line in enumerate(moon):
            draw_clipped(stdscr, 2 + idx, moon_x, line, max_y, max_x, moon_attr)

    # Clouds
    cloud_attr = palette.attr(
        ColorPalette.NIGHT_DEFAULT if night else ColorPalette.DAY_CLOUD,
        curses.A_DIM,
    )
    for cloud in engine.clouds:
        cx = int(round(cloud.x))
        for idx, line in enumerate(CLOUD_SPRITE):
            draw_clipped(stdscr, cloud.y + idx, cx, line, max_y, max_x, cloud_attr)

    # Ground line + scrolling pebbles
    pattern = engine.GROUND_PATTERN
    plen = len(pattern)
    offset = int(engine.ground_scroll) % plen
    repeated = (pattern[offset:] + pattern * ((max_x // plen) + 2))[: max_x - 1]
    draw_clipped(stdscr, ground_y, 0, repeated, max_y, max_x, default_attr)

    # Subtle sub-ground pebbles
    pebble_line = "".join(
        "." if (i + offset) % 13 == 0 else ("," if (i + offset) % 23 == 0 else " ")
        for i in range(max_x - 1)
    )
    draw_clipped(stdscr, ground_y + 1, 0, pebble_line, max_y, max_x, default_attr | curses.A_DIM)

    # Obstacles
    for obs in engine.obstacles:
        spr = obs.sprite
        top_y = int(round(ground_y - obs.y_offset - spr.height))
        left_x = int(round(obs.x))
        if obs.kind == "ptero":
            obs_attr = palette.attr(
                ColorPalette.NIGHT_PTERO if night else ColorPalette.DAY_PTERO,
                curses.A_BOLD,
            )
        else:
            obs_attr = palette.attr(
                ColorPalette.NIGHT_CACTUS if night else ColorPalette.DAY_CACTUS,
                curses.A_BOLD,
            )
        draw_sprite(stdscr, top_y, left_x, spr, max_y, max_x, obs_attr)

    # Dino
    dino_sprite = engine.dino.current_sprite(engine.phase)
    dino_top = int(round(ground_y - engine.dino.y_offset - dino_sprite.height))
    dino_left = int(round(engine.dino.x))
    dino_attr = palette.attr(
        ColorPalette.NIGHT_DINO if night else ColorPalette.DAY_DINO,
        curses.A_BOLD,
    )
    draw_sprite(stdscr, dino_top, dino_left, dino_sprite, max_y, max_x, dino_attr)

    # HUD (Top bar: title/controls left, HI + score right)
    hud_attr = palette.attr(
        ColorPalette.NIGHT_HUD if night else ColorPalette.DAY_HUD,
        curses.A_BOLD,
    )
    mode_tag = "NIGHT" if night else "DAY"
    sound_tag = "BELL:ON" if engine.sound_enabled else "BELL:OFF"
    left_hud = f" CHROME DINO  [{mode_tag}]  ({sound_tag})"
    draw_clipped(stdscr, 0, 0, left_hud, max_y, max_x, default_attr | curses.A_DIM)

    # Milestone blink effect (blinks 3 times over 1.2s)
    show_score = True
    display_score = engine.score
    if engine.milestone_flash_timer > 0.0:
        display_score = engine.milestone_display_score
        # Blink every 0.2s
        if int(engine.milestone_flash_timer / 0.2) % 2 == 0:
            show_score = False

    score_str = f"{display_score:05d}" if show_score else "     "
    hi_str = f"HI {engine.high_score:05d}  {score_str} "
    draw_clipped(stdscr, 0, max_x - len(hi_str) - 1, hi_str, max_y, max_x, hud_attr)

    # Center overlays for WAITING / PAUSED / GAME_OVER
    if engine.phase == GamePhase.WAITING:
        banner = "PRESS SPACE OR UP TO JUMP"
        controls = "SPACE/UP/W: Jump   DOWN/S: Duck/Fast-Fall   P: Pause   Q: Quit"
        draw_clipped(stdscr, max(2, ground_y // 2 - 1), max(0, (max_x - len(banner)) // 2), banner, max_y, max_x, hud_attr)
        draw_clipped(stdscr, max(3, ground_y // 2 + 1), max(0, (max_x - len(controls)) // 2), controls, max_y, max_x, default_attr | curses.A_DIM)
    elif engine.phase == GamePhase.PAUSED:
        banner = "G A M E   P A U S E D"
        sub = "Press P or SPACE to resume"
        draw_clipped(stdscr, max(2, ground_y // 2 - 1), max(0, (max_x - len(banner)) // 2), banner, max_y, max_x, hud_attr)
        draw_clipped(stdscr, max(3, ground_y // 2 + 1), max(0, (max_x - len(sub)) // 2), sub, max_y, max_x, default_attr)
    elif engine.phase == GamePhase.GAME_OVER:
        banner = "G A M E   O V E R"
        sub = "Press SPACE / ENTER / R to restart  |  Q to quit"
        draw_clipped(stdscr, max(2, ground_y // 2 - 1), max(0, (max_x - len(banner)) // 2), banner, max_y, max_x, hud_attr)
        draw_clipped(stdscr, max(3, ground_y // 2 + 1), max(0, (max_x - len(sub)) // 2), sub, max_y, max_x, default_attr)

    # Bottom status bar
    footer = " [Space/↑/W] Jump   [↓/S] Duck / Fast-Fall   [P] Pause   [M] Bell   [Q] Quit"
    draw_clipped(stdscr, max_y - 1, 0, footer, max_y, max_x, default_attr | curses.A_DIM)

    stdscr.refresh()


def run_game(stdscr: curses.window, args: argparse.Namespace) -> None:
    try:
        curses.curs_set(0)
    except curses.error:
        pass

    if hasattr(curses, "set_escdelay"):
        curses.set_escdelay(25)

    stdscr.nodelay(True)
    stdscr.keypad(True)

    max_y, max_x = stdscr.getmaxyx()
    engine = DinoEngine(width=max_x, height=max_y, speed_multiplier=args.speed)
    engine.sound_enabled = args.sound

    palette = ColorPalette(use_color=not args.no_color, light_day=args.light)

    frame_duration = 1.0 / TARGET_FPS
    last_time = time.monotonic()

    while True:
        now = time.monotonic()
        dt = now - last_time
        last_time = now

        # Drain all queued input events
        while True:
            ch = stdscr.getch()
            if ch == -1:
                break
            if ch in (ord("q"), ord("Q"), 27):
                return
            if ch == curses.KEY_RESIZE:
                ny, nx = stdscr.getmaxyx()
                engine.resize(nx, ny)
            elif ch in (ord(" "), curses.KEY_UP, ord("w"), ord("W"), ord("k"), ord("K")):
                if engine.phase == GamePhase.PAUSED:
                    engine.toggle_pause()
                else:
                    engine.press_jump()
            elif ch in (curses.KEY_DOWN, ord("s"), ord("S"), ord("j"), ord("J")):
                engine.press_duck()
            elif ch in (ord("p"), ord("P")):
                engine.toggle_pause()
            elif ch in (ord("r"), ord("R"), 10, 13):
                if engine.phase == GamePhase.GAME_OVER:
                    engine.start_or_restart()
                elif ch in (ord("r"), ord("R")) and engine.phase == GamePhase.RUNNING:
                    engine.reset_run()
            elif ch in (ord("m"), ord("M")):
                engine.sound_enabled = not engine.sound_enabled

        cur_y, cur_x = stdscr.getmaxyx()
        if cur_x != engine.width or cur_y != engine.height:
            engine.resize(cur_x, cur_y)

        if cur_x >= MIN_WIDTH and cur_y >= MIN_HEIGHT:
            engine.update(dt)

        if engine.milestone_bell_pending:
            engine.milestone_bell_pending = False
            try:
                curses.beep()
            except curses.error:
                pass

        render_frame(stdscr, engine, palette)

        elapsed = time.monotonic() - now
        sleep_time = frame_duration - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Chrome Offline Dino (T-Rex Runner) for the Linux console."
    )
    parser.add_argument(
        "--light",
        action="store_true",
        help="Use classic light background for day mode (switches to dark at night).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable terminal colors.",
    )
    parser.add_argument(
        "--sound",
        action="store_true",
        help="Enable terminal bell on 100-point milestones.",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Initial speed multiplier (0.5 to 2.5, default 1.0).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    os.environ.setdefault("ESCDELAY", "25")
    args = parse_args(argv)
    try:
        curses.wrapper(run_game, args)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
