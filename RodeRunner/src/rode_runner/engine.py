"""Pure, deterministic game simulation engine for Rode Runner."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math
import random
from typing import Iterable

from rode_runner.constants import (
    AXIS_SNAP_SPEED,
    AXIS_SNAP_TOLERANCE,
    DIG_BEAM_TIME,
    FALL_SPEED,
    GRID_COLS,
    GRID_ROWS,
    GUARD_BAR_SPEED,
    GUARD_CLIMB_OUT_TIME,
    GUARD_CLIMB_SPEED,
    GUARD_RESPAWN_DELAY,
    GUARD_SPEED,
    GUARD_TRAP_TIME,
    HOLE_OPEN_TIME,
    PLAYER_BAR_SPEED,
    PLAYER_CLIMB_SPEED,
    PLAYER_SPEED,
    SCORE_CRUSH_GUARD,
    SCORE_GOLD,
    SCORE_LEVEL_CLEAR,
    SCORE_TRAP_GUARD,
    Tile,
)
from rode_runner.levels import LevelDef, ParsedLevel, parse_level


@dataclass
class InputState:
    """Frame input flags for controlling the runner."""

    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    dig_left: bool = False
    dig_right: bool = False


@dataclass
class DugHole:
    """Temporarily excavated brick cell."""

    col: int
    row: int
    timer: float = HOLE_OPEN_TIME


@dataclass
class DigBeam:
    """Visual laser beam during digging."""

    start_x: float
    start_y: float
    target_col: int
    target_row: int
    timer: float = DIG_BEAM_TIME


@dataclass
class Particle:
    """Short-lived visual particle in tile coordinates."""

    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    life: float
    max_life: float
    size: int = 4


@dataclass
class FloatingText:
    """Floating score popup in tile coordinates."""

    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    life: float = 0.9


@dataclass
class Player:
    """Runner entity state."""

    x: float
    y: float
    facing: int = 1  # -1 left, +1 right
    anim_time: float = 0.0
    is_falling: bool = False
    is_climbing: bool = False
    is_hanging: bool = False
    dig_cooldown: float = 0.0
    dropping_bar_row: int | None = None


@dataclass
class Guard:
    """Sentry guard entity state."""

    x: float
    y: float
    spawn_col: int
    spawn_row: int
    facing: int = -1
    state: str = "PATROL"  # PATROL | TRAPPED | CLIMBING_OUT | RESPAWNING
    trap_timer: float = 0.0
    climb_timer: float = 0.0
    climb_target_y: float = 0.0
    climb_exit_dir: int = 1
    respawn_timer: float = 0.0
    carrying_gold: bool = False
    gold_drop_timer: float = 0.0
    anim_time: float = 0.0
    is_falling: bool = False
    is_climbing: bool = False
    is_hanging: bool = False
    dropping_bar_row: int | None = None
    trapped_hole: tuple[int, int] | None = None
    hole_immune: tuple[int, int] | None = None


class GameState:
    """Encapsulates all mutable state and rules for a single level."""

    def __init__(self, level_def: LevelDef, score: int = 0, lives: int = 5, rng_seed: int = 42) -> None:
        self.parsed: ParsedLevel = parse_level(level_def)
        self.level_def: LevelDef = level_def
        self.grid: list[list[Tile]] = [row[:] for row in self.parsed.grid]

        px, py = self.parsed.player_spawn
        self.player = Player(x=float(px), y=float(py))

        self.guards: list[Guard] = [
            Guard(x=float(gx), y=float(gy), spawn_col=gx, spawn_row=gy)
            for gx, gy in self.parsed.guard_spawns
        ]
        self.gold_items: set[tuple[int, int]] = set(self.parsed.gold_spawns)
        self.total_gold: int = len(self.gold_items)

        self.dug_holes: dict[tuple[int, int], DugHole] = {}
        self.dig_beams: list[DigBeam] = []
        self.triggered_trapdoors: dict[tuple[int, int], float] = {}
        self.particles: list[Particle] = []
        self.floating_texts: list[FloatingText] = []

        self.score: int = score
        self.lives: int = lives
        self.exit_revealed: bool = False
        self.level_cleared: bool = False
        self.player_dead: bool = False
        self.elapsed_time: float = 0.0
        self.banner_message: str = ""
        self.banner_timer: float = 0.0

        self.sound_events: list[str] = []
        self._rng = random.Random(rng_seed)
        self._bfs_cache_key: tuple[int, int, bool, tuple[tuple[int, int], ...]] | None = None
        self._bfs_dist: dict[tuple[int, int], int] = {}

    # ------------------------------------------------------------------
    # Grid & support queries
    # ------------------------------------------------------------------
    def raw_tile(self, col: int, row: int) -> Tile:
        """Return underlying static tile without hole/exit overlays."""
        if col < 0 or col >= GRID_COLS or row >= GRID_ROWS:
            return Tile.SOLID
        if row < 0:
            return Tile.EMPTY
        return self.grid[row][col]

    def effective_tile(self, col: int, row: int) -> Tile:
        """Return effective tile accounting for dug holes and hidden exit."""
        if col < 0 or col >= GRID_COLS or row >= GRID_ROWS:
            return Tile.SOLID
        if row < 0:
            return Tile.EMPTY
        if (col, row) in self.dug_holes:
            return Tile.EMPTY
        tile = self.grid[row][col]
        if tile == Tile.EXIT:
            return Tile.LADDER if self.exit_revealed else Tile.EMPTY
        return tile

    def is_blocking(self, col: int, row: int) -> bool:
        """True if an entity cannot enter (col, row) horizontally or stand inside it."""
        t = self.effective_tile(col, row)
        return t in (Tile.BRICK, Tile.SOLID, Tile.TRAPDOOR)

    def is_ladder(self, col: int, row: int) -> bool:
        """True if (col, row) is currently a climbable ladder."""
        return self.effective_tile(col, row) == Tile.LADDER

    def is_bar(self, col: int, row: int) -> bool:
        """True if (col, row) has a hangable monkey bar."""
        return self.effective_tile(col, row) == Tile.BAR

    def has_trapped_guard_at(self, col: int, row: int, ignore_guard: Guard | None = None) -> bool:
        """True if a trapped guard sits in a hole at (col, row), acting as a bridge."""
        for g in self.guards:
            if g is ignore_guard:
                continue
            if g.state == "TRAPPED" and g.trapped_hole == (col, row):
                return True
        return False

    def has_floor_below(self, col: int, row: int, ignore_guard: Guard | None = None) -> bool:
        """True if an entity at (col, row) is supported from underneath."""
        if row + 1 >= GRID_ROWS:
            return True
        below = self.effective_tile(col, row + 1)
        if below in (Tile.BRICK, Tile.SOLID, Tile.LADDER):
            return True
        if self.has_trapped_guard_at(col, row + 1, ignore_guard=ignore_guard):
            return True
        return False

    def is_supported_at(
        self,
        col: int,
        row: int,
        dropping_bar_row: int | None = None,
        ignore_guard: Guard | None = None,
    ) -> bool:
        """True if an entity centered at (col, row) does not fall."""
        if self.is_ladder(col, row):
            return True
        if self.is_bar(col, row) and dropping_bar_row != row:
            return True
        return self.has_floor_below(col, row, ignore_guard=ignore_guard)

    # ------------------------------------------------------------------
    # Simulation step
    # ------------------------------------------------------------------
    def step(self, dt: float, inp: InputState) -> None:
        """Advance simulation by dt seconds."""
        if self.level_cleared or self.player_dead:
            self._update_effects(dt)
            return

        self.elapsed_time += dt
        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)

        self._update_holes(dt)
        self._update_player(dt, inp)
        self._update_guards(dt)
        self._check_pickups_and_collisions()
        self._update_effects(dt)

    def pop_sound_events(self) -> list[str]:
        """Consume queued sound event names."""
        events = self.sound_events[:]
        self.sound_events.clear()
        return events

    def _emit_sound(self, name: str) -> None:
        self.sound_events.append(name)

    def _spawn_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 10,
        speed: float = 4.0,
        life: float = 0.45,
    ) -> None:
        for _ in range(count):
            ang = self._rng.uniform(0.0, math.tau)
            mag = self._rng.uniform(0.4 * speed, speed)
            self.particles.append(
                Particle(
                    x=x + 0.5,
                    y=y + 0.5,
                    vx=math.cos(ang) * mag,
                    vy=math.sin(ang) * mag - 1.2,
                    color=color,
                    life=life,
                    max_life=life,
                    size=self._rng.choice((3, 4, 5)),
                )
            )

    def _add_floating_text(self, x: float, y: float, text: str, color: tuple[int, int, int]) -> None:
        self.floating_texts.append(FloatingText(x=x + 0.5, y=y, text=text, color=color))

    def _update_effects(self, dt: float) -> None:
        for b in self.dig_beams:
            b.timer -= dt
        self.dig_beams = [b for b in self.dig_beams if b.timer > 0.0]

        expired_traps = [k for k, t in self.triggered_trapdoors.items() if t - dt <= 0.0]
        for k in list(self.triggered_trapdoors):
            self.triggered_trapdoors[k] -= dt
        for k in expired_traps:
            del self.triggered_trapdoors[k]

        alive_particles: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0.0:
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.vy += 8.0 * dt
                alive_particles.append(p)
        self.particles = alive_particles

        alive_texts: list[FloatingText] = []
        for ft in self.floating_texts:
            ft.life -= dt
            if ft.life > 0.0:
                ft.y -= 1.2 * dt
                alive_texts.append(ft)
        self.floating_texts = alive_texts

    def _update_holes(self, dt: float) -> None:
        refilled: list[tuple[int, int]] = []
        for pos, hole in self.dug_holes.items():
            hole.timer -= dt
            if hole.timer <= 0.0:
                refilled.append(pos)

        for pos in refilled:
            del self.dug_holes[pos]
            hc, hr = pos
            self._spawn_burst(hc, hr, (182, 74, 46), count=6, speed=2.5, life=0.35)

            # Check player crushed inside refilled brick
            if round(self.player.x) == hc and round(self.player.y) == hr:
                self._kill_player()

            # Check guards crushed inside refilled brick
            for g in self.guards:
                if g.state == "RESPAWNING":
                    continue
                if (g.state == "TRAPPED" and g.trapped_hole == pos) or (
                    round(g.x) == hc and round(g.y) == hr
                ):
                    self._crush_guard(g)

    def _crush_guard(self, g: Guard) -> None:
        self._spawn_burst(g.x, g.y, (239, 68, 68), count=14, speed=4.8, life=0.55)
        self._add_floating_text(g.x, g.y, f"+{SCORE_CRUSH_GUARD}", (253, 224, 71))
        self.score += SCORE_CRUSH_GUARD
        self._emit_sound("crush")

        if g.carrying_gold:
            self._drop_guard_gold(g, round(g.x), round(g.y) - 1)
            g.carrying_gold = False

        g.state = "RESPAWNING"
        g.respawn_timer = GUARD_RESPAWN_DELAY
        g.trapped_hole = None
        g.hole_immune = None

    def _find_guard_respawn(self, preferred_col: int) -> tuple[int, int]:
        """Find a valid top-row respawn tile like classic Lode Runner."""
        for r in range(0, GRID_ROWS - 1):
            candidates = [
                c
                for c in range(GRID_COLS)
                if not self.is_blocking(c, r) and (c, r) not in self.dug_holes
            ]
            if candidates:
                candidates.sort(key=lambda c: abs(c - preferred_col))
                return (candidates[0], r)
        return (self.parsed.guard_spawns[0][0], 0)

    def _drop_guard_gold(self, g: Guard, col: int, row: int) -> None:
        """Drop carried gold at (col, row) or nearest free non-blocking tile."""
        search_order = [
            (col, row),
            (col, row + 1),
            (col - 1, row),
            (col + 1, row),
            (g.spawn_col, g.spawn_row),
        ]
        for c, r in search_order:
            if (
                0 <= c < GRID_COLS
                and 0 <= r < GRID_ROWS
                and not self.is_blocking(c, r)
                and (c, r) not in self.gold_items
            ):
                self.gold_items.add((c, r))
                return
        # Fallback: place anywhere non-blocking
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if not self.is_blocking(c, r) and (c, r) not in self.gold_items:
                    self.gold_items.add((c, r))
                    return

    # ------------------------------------------------------------------
    # Player movement & digging
    # ------------------------------------------------------------------
    def _snap_toward(self, val: float, target: float, dt: float) -> float:
        diff = target - val
        max_step = AXIS_SNAP_SPEED * dt
        if abs(diff) <= max_step:
            return target
        return val + math.copysign(max_step, diff)

    def _update_player(self, dt: float, inp: InputState) -> None:
        p = self.player
        if p.dig_cooldown > 0.0:
            p.dig_cooldown = max(0.0, p.dig_cooldown - dt)

        # Handle digging first (cannot dig while falling)
        col = round(p.x)
        row = round(p.y)
        supported = self._is_player_supported(col, row)

        if supported and p.dig_cooldown <= 0.0 and abs(p.y - row) <= 0.25:
            if inp.dig_left:
                p.facing = -1
                if self._try_dig(col, row, -1):
                    p.x = float(col)
                    p.y = float(row)
                    return
            elif inp.dig_right:
                p.facing = 1
                if self._try_dig(col, row, 1):
                    p.x = float(col)
                    p.y = float(row)
                    return

        self._move_entity(p, dt, inp.left, inp.right, inp.up, inp.down, is_player=True)

        # Trapdoor visual reveal when passing through one
        c_now = round(p.x)
        r_now = round(p.y)
        if self.raw_tile(c_now, r_now) == Tile.TRAPDOOR:
            self.triggered_trapdoors[(c_now, r_now)] = 8.0

    def _is_player_supported(self, col: int, row: int) -> bool:
        p = self.player
        if self.is_ladder(col, row) and abs(p.x - col) <= AXIS_SNAP_TOLERANCE:
            return True
        if self.is_bar(col, row) and abs(p.y - row) <= AXIS_SNAP_TOLERANCE and p.dropping_bar_row != row:
            return True
        if self.has_floor_below(col, row) and abs(p.y - row) <= 0.16:
            return True
        return False

    def _try_dig(self, col: int, row: int, dx: int) -> bool:
        target_col = col + dx
        target_row = row + 1
        if not (0 <= target_col < GRID_COLS and 0 <= target_row < GRID_ROWS):
            return False
        if self.effective_tile(target_col, target_row) != Tile.BRICK:
            return False
        # Cannot dig if tile directly above target brick is solid, ladder, trapdoor, or has gold
        above_tile = self.effective_tile(target_col, row)
        if above_tile in (Tile.BRICK, Tile.SOLID, Tile.LADDER, Tile.TRAPDOOR):
            return False
        if (target_col, row) in self.gold_items:
            return False

        self.dug_holes[(target_col, target_row)] = DugHole(col=target_col, row=target_row)
        self.dig_beams.append(
            DigBeam(
                start_x=float(col),
                start_y=float(row),
                target_col=target_col,
                target_row=target_row,
            )
        )
        self.player.dig_cooldown = 0.18
        self._spawn_burst(target_col, target_row, (218, 108, 72), count=10, speed=3.5, life=0.4)
        self._emit_sound("dig")
        return True

    def _move_entity(
        self,
        ent: Player | Guard,
        dt: float,
        move_left: bool,
        move_right: bool,
        move_up: bool,
        move_down: bool,
        is_player: bool,
    ) -> None:
        speed_walk = PLAYER_SPEED if is_player else GUARD_SPEED
        speed_climb = PLAYER_CLIMB_SPEED if is_player else GUARD_CLIMB_SPEED
        speed_bar = PLAYER_BAR_SPEED if is_player else GUARD_BAR_SPEED
        ignore_guard = None if is_player else ent

        col = round(ent.x)
        row = round(ent.y)

        # Clear bar-drop immunity once entity leaves that row
        if ent.dropping_bar_row is not None and abs(ent.y - ent.dropping_bar_row) > 0.35:
            ent.dropping_bar_row = None

        on_ladder_cell = (
            self.is_ladder(col, row)
            or (ent.y < row and self.is_ladder(col, math.floor(ent.y)))
        ) and abs(ent.x - col) <= AXIS_SNAP_TOLERANCE
        ladder_above = self.is_ladder(col, row - 1) and abs(ent.x - col) <= AXIS_SNAP_TOLERANCE
        ladder_below = self.is_ladder(col, row + 1) and abs(ent.x - col) <= AXIS_SNAP_TOLERANCE
        on_bar_cell = (
            self.is_bar(col, row)
            and abs(ent.y - row) <= AXIS_SNAP_TOLERANCE
            and ent.dropping_bar_row != row
        )
        floor_below = self.has_floor_below(col, row, ignore_guard=ignore_guard)

        # Check if entity is currently falling
        supported_now = (
            on_ladder_cell
            or on_bar_cell
            or (floor_below and abs(ent.y - row) <= 0.14)
        )

        # Allow grabbing a bar while falling if passing cleanly through its row
        if not supported_now:
            ent.is_falling = True
            ent.is_climbing = False
            ent.is_hanging = False
            ent.x = self._snap_toward(ent.x, float(col), dt)

            prev_y = ent.y
            new_y = prev_y + FALL_SPEED * dt

            # Check if passing a monkey bar row
            check_row = math.floor(prev_y) + 1
            if (
                0 <= check_row < GRID_ROWS
                and self.is_bar(col, check_row)
                and ent.dropping_bar_row != check_row
                and prev_y <= check_row <= new_y
            ):
                ent.y = float(check_row)
                ent.is_falling = False
                ent.is_hanging = True
                return

            # Check if landing on floor/ladder/trapped-guard
            land_row = math.floor(new_y + 1e-6)
            if self.has_floor_below(col, land_row, ignore_guard=ignore_guard) and new_y >= land_row:
                ent.y = float(land_row)
                ent.is_falling = False
                return

            ent.y = min(float(GRID_ROWS - 1), new_y)
            ent.anim_time += dt
            return

        # Entity is supported
        ent.is_falling = False

        # Vertical input (climbing ladders or dropping from bar)
        want_v = (-1 if move_up else 0) + (1 if move_down else 0)
        want_h = (-1 if move_left else 0) + (1 if move_right else 0)

        if want_v < 0 and (on_ladder_cell or ladder_above):
            # Climb up if not blocked at row - 1
            can_climb_above = (not self.is_blocking(col, row - 1)) and (
                ent.y > row or self.is_ladder(col, row) or ladder_above
            )
            if can_climb_above:
                ent.x = self._snap_toward(ent.x, float(col), dt)
                next_y = ent.y - speed_climb * dt
                # Stop at top of ladder (standing at row - 1 if row - 1 is open and has no ladder)
                if ladder_above and not on_ladder_cell:
                    ent.y = max(float(row - 1), next_y)
                elif not self.is_ladder(col, row - 1):
                    min_y = float(row - 1) if not self.is_blocking(col, row - 1) else float(row)
                    # Special case: EXIT ladder at row 0 lets player climb off top to win!
                    if is_player and self.exit_revealed and row == 0 and self.raw_tile(col, 0) == Tile.EXIT:
                        min_y = 0.0
                    ent.y = max(min_y, next_y)
                else:
                    ent.y = max(0.0, next_y)
                ent.is_climbing = True
                ent.is_hanging = False
                ent.anim_time += dt
                return

        elif want_v > 0:
            if on_bar_cell:
                # Drop off bar
                ent.dropping_bar_row = row
                ent.is_hanging = False
                ent.is_falling = True
                ent.y += FALL_SPEED * dt * 0.5
                return
            if on_ladder_cell or ladder_below:
                # Climb down if row + 1 is not blocked
                can_descend = (
                    (ent.y < row)
                    or (not self.is_blocking(col, row + 1))
                )
                if can_descend:
                    ent.x = self._snap_toward(ent.x, float(col), dt)
                    next_y = ent.y + speed_climb * dt
                    if self.is_blocking(col, row + 1):
                        ent.y = min(float(row), next_y)
                    elif not self.is_ladder(col, row + 1) and not on_ladder_cell:
                        ent.y = min(float(row), next_y)
                    else:
                        # Stop cleanly on floor if bottom of ladder sits on solid/brick
                        if self.has_floor_below(col, row + 1, ignore_guard=ignore_guard) and not self.is_ladder(col, row + 2):
                            ent.y = min(float(row + 1), next_y)
                        else:
                            ent.y = min(float(GRID_ROWS - 1), next_y)
                    ent.is_climbing = True
                    ent.is_hanging = False
                    ent.anim_time += dt
                    return

        # Horizontal movement
        if want_h != 0:
            ent.facing = want_h
            # Snap vertically onto row center when moving sideways
            if abs(ent.y - row) <= AXIS_SNAP_TOLERANCE:
                ent.y = self._snap_toward(ent.y, float(row), dt)
                move_spd = speed_bar if on_bar_cell else speed_walk
                next_x = ent.x + want_h * move_spd * dt

                if want_h < 0:
                    target_col = math.floor(next_x)
                    if target_col < col and self.is_blocking(col - 1, row):
                        next_x = float(col)
                else:
                    target_col = math.ceil(next_x)
                    if target_col > col and self.is_blocking(col + 1, row):
                        next_x = float(col)

                ent.x = max(0.0, min(float(GRID_COLS - 1), next_x))
                ent.is_hanging = on_bar_cell
                ent.is_climbing = on_ladder_cell and not floor_below
                ent.anim_time += dt
                return

        ent.is_hanging = on_bar_cell
        ent.is_climbing = on_ladder_cell and want_v != 0

    # ------------------------------------------------------------------
    # Guard AI & state machine
    # ------------------------------------------------------------------
    def _update_guards(self, dt: float) -> None:
        for g in self.guards:
            if g.state == "RESPAWNING":
                g.respawn_timer -= dt
                if g.respawn_timer <= 0.0:
                    rc, rr = self._find_guard_respawn(g.spawn_col)
                    g.x = float(rc)
                    g.y = float(rr)
                    g.state = "PATROL"
                    g.trapped_hole = None
                    g.hole_immune = None
                    self._spawn_burst(g.x, g.y, (239, 68, 68), count=8, speed=3.0, life=0.4)
                continue

            if g.state == "TRAPPED":
                g.trap_timer -= dt
                g.anim_time += dt
                if g.trap_timer <= 0.0:
                    hc, hr = g.trapped_hole or (round(g.x), round(g.y))
                    if not self.is_blocking(hc, hr - 1):
                        g.state = "CLIMBING_OUT"
                        g.climb_timer = GUARD_CLIMB_OUT_TIME
                        g.climb_target_y = float(hr - 1)
                        # Choose exit direction toward player if open
                        prefer = 1 if self.player.x >= g.x else -1
                        if not self.is_blocking(hc + prefer, hr - 1):
                            g.climb_exit_dir = prefer
                        elif not self.is_blocking(hc - prefer, hr - 1):
                            g.climb_exit_dir = -prefer
                        else:
                            g.climb_exit_dir = 0
                    else:
                        g.trap_timer = 0.4
                continue

            if g.state == "CLIMBING_OUT":
                g.climb_timer -= dt
                g.anim_time += dt
                g.y = self._snap_toward(g.y, g.climb_target_y, dt * 0.65)
                if g.climb_timer <= 0.0 or abs(g.y - g.climb_target_y) <= 0.05:
                    g.y = g.climb_target_y
                    if g.climb_exit_dir != 0:
                        next_c = round(g.x) + g.climb_exit_dir
                        if 0 <= next_c < GRID_COLS and not self.is_blocking(next_c, round(g.y)):
                            g.x += g.climb_exit_dir * 0.45
                    g.hole_immune = g.trapped_hole
                    g.trapped_hole = None
                    g.state = "PATROL"
                continue

            # PATROL state
            gc = round(g.x)
            gr = round(g.y)
            if g.hole_immune is not None and (gc, gr) != g.hole_immune:
                if abs(g.x - g.hole_immune[0]) > 0.6 or abs(g.y - g.hole_immune[1]) > 0.6:
                    g.hole_immune = None

            # Check if guard fell into a dug hole
            if (gc, gr) in self.dug_holes and (gc, gr) != g.hole_immune and abs(g.y - gr) <= 0.28:
                g.x = float(gc)
                g.y = float(gr)
                g.state = "TRAPPED"
                g.trap_timer = GUARD_TRAP_TIME
                g.trapped_hole = (gc, gr)
                g.is_falling = False
                self.score += SCORE_TRAP_GUARD
                self._add_floating_text(gc, gr, f"+{SCORE_TRAP_GUARD}", (253, 224, 71))
                self._emit_sound("trap")
                if g.carrying_gold:
                    self._drop_guard_gold(g, gc, gr - 1)
                    g.carrying_gold = False
                continue

            # Guard gold pickup / drop
            if not g.carrying_gold and (gc, gr) in self.gold_items and abs(g.x - gc) < 0.3 and abs(g.y - gr) < 0.3:
                if g.hole_immune is None:
                    self.gold_items.remove((gc, gr))
                    g.carrying_gold = True
                    g.gold_drop_timer = self._rng.uniform(4.5, 9.0)
            elif g.carrying_gold:
                g.gold_drop_timer -= dt
                if (
                    g.gold_drop_timer <= 0.0
                    and abs(g.x - gc) < 0.25
                    and abs(g.y - gr) < 0.2
                    and self.has_floor_below(gc, gr)
                    and (gc, gr) not in self.gold_items
                    and not self.is_ladder(gc, gr)
                ):
                    self.gold_items.add((gc, gr))
                    g.carrying_gold = False

            # Decide movement direction using BFS toward player
            ml, mr, mu, md = self._choose_guard_move(g)
            self._move_entity(g, dt, ml, mr, mu, md, is_player=False)

            gc2 = round(g.x)
            gr2 = round(g.y)
            if self.raw_tile(gc2, gr2) == Tile.TRAPDOOR:
                self.triggered_trapdoors[(gc2, gr2)] = 8.0

    def _compute_player_bfs(self) -> dict[tuple[int, int], int]:
        """Compute shortest step distance to player across walkable/climbable/fallable transitions."""
        pc = round(self.player.x)
        pr = round(self.player.y)
        holes_key = tuple(sorted(self.dug_holes.keys()))
        key = (pc, pr, self.exit_revealed, holes_key)
        if self._bfs_cache_key == key:
            return self._bfs_dist

        # Build reverse graph: for each cell (c, r), what cells can transition into it?
        # Simpler & super fast on 28x16 (448 cells): build forward adjacency once, then reverse!
        rev: dict[tuple[int, int], list[tuple[int, int]]] = {}

        def add_edge(u: tuple[int, int], v: tuple[int, int]) -> None:
            rev.setdefault(v, []).append(u)

        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if self.is_blocking(c, r):
                    continue
                u = (c, r)
                # Note: guards treat dug holes as open floor steps so they walk into traps!
                in_hole = (c, r) in self.dug_holes
                supported = (
                    self.is_ladder(c, r)
                    or self.is_bar(c, r)
                    or self.has_floor_below(c, r)
                    or in_hole
                )

                if not supported:
                    if r + 1 < GRID_ROWS and not self.is_blocking(c, r + 1):
                        add_edge(u, (c, r + 1))
                    continue

                # Horizontal moves
                for dc in (-1, 1):
                    nc = c + dc
                    if 0 <= nc < GRID_COLS and not self.is_blocking(nc, r):
                        add_edge(u, (nc, r))

                # Climb up
                if self.is_ladder(c, r) and r - 1 >= 0 and not self.is_blocking(c, r - 1):
                    add_edge(u, (c, r - 1))

                # Climb down / drop from bar
                if r + 1 < GRID_ROWS and not self.is_blocking(c, r + 1):
                    if self.is_ladder(c, r) or self.is_ladder(c, r + 1) or self.is_bar(c, r):
                        add_edge(u, (c, r + 1))

        dist: dict[tuple[int, int], int] = {(pc, pr): 0}
        q: deque[tuple[int, int]] = deque([(pc, pr)])
        while q:
            cur = q.popleft()
            d = dist[cur]
            for prev_cell in rev.get(cur, ()):
                if prev_cell not in dist:
                    dist[prev_cell] = d + 1
                    q.append(prev_cell)

        self._bfs_cache_key = key
        self._bfs_dist = dist
        return dist

    def _choose_guard_move(self, g: Guard) -> tuple[bool, bool, bool, bool]:
        """Return (left, right, up, down) for guard g."""
        gc = round(g.x)
        gr = round(g.y)
        dist = self._compute_player_bfs()

        best_dir: tuple[int, int] | None = None
        best_score = 10**9

        # Evaluate cardinal options
        options: list[tuple[int, int]] = []
        if gc - 1 >= 0 and not self.is_blocking(gc - 1, gr):
            options.append((-1, 0))
        if gc + 1 < GRID_COLS and not self.is_blocking(gc + 1, gr):
            options.append((1, 0))
        if self.is_ladder(gc, gr) and gr - 1 >= 0 and not self.is_blocking(gc, gr - 1):
            options.append((0, -1))
        if gr + 1 < GRID_ROWS and not self.is_blocking(gc, gr + 1):
            if self.is_ladder(gc, gr) or self.is_ladder(gc, gr + 1) or self.is_bar(gc, gr):
                options.append((0, 1))

        for dc, dr in options:
            nc, nr = gc + dc, gr + dr
            if (nc, nr) in dist:
                score = dist[(nc, nr)] * 10
                # Slight preference to keep current facing to prevent oscillation
                if dc != 0 and dc == g.facing:
                    score -= 1
                if score < best_score:
                    best_score = score
                    best_dir = (dc, dr)

        if best_dir is None:
            # Fallback heuristic if player is currently unreachable
            if abs(self.player.x - g.x) > 0.2:
                dc = 1 if self.player.x > g.x else -1
                if not self.is_blocking(gc + dc, gr):
                    best_dir = (dc, 0)
            if best_dir is None and abs(self.player.y - g.y) > 0.2:
                dr = 1 if self.player.y > g.y else -1
                if dr < 0 and self.is_ladder(gc, gr) and not self.is_blocking(gc, gr - 1):
                    best_dir = (0, -1)
                elif dr > 0 and (self.is_ladder(gc, gr) or self.is_ladder(gc, gr + 1) or self.is_bar(gc, gr)):
                    best_dir = (0, 1)

        if best_dir is None:
            return (False, False, False, False)

        dc, dr = best_dir
        return (dc < 0, dc > 0, dr < 0, dr > 0)

    # ------------------------------------------------------------------
    # Pickups, exit, and deaths
    # ------------------------------------------------------------------
    def _check_pickups_and_collisions(self) -> None:
        p = self.player
        pc = round(p.x)
        pr = round(p.y)

        # Collect gold chest
        if (pc, pr) in self.gold_items and abs(p.x - pc) < 0.45 and abs(p.y - pr) < 0.45:
            self.gold_items.remove((pc, pr))
            self.score += SCORE_GOLD
            self._spawn_burst(pc, pr, (255, 212, 59), count=14, speed=4.2, life=0.5)
            self._add_floating_text(pc, pr, f"+{SCORE_GOLD}", (255, 212, 59))
            self._emit_sound("gold")

            # Reveal exit only when ALL gold (including guard-carried gold) is collected!
            guards_holding = any(g.carrying_gold for g in self.guards)
            if not self.gold_items and not guards_holding and not self.exit_revealed:
                self._reveal_exit()

        # Guard might have dropped last gold earlier, or player collected last loose gold while no guard holds any
        if not self.exit_revealed and not self.gold_items and not any(g.carrying_gold for g in self.guards):
            self._reveal_exit()

        # Check exit reached
        if self.exit_revealed and self.raw_tile(pc, pr) == Tile.EXIT and p.y <= 0.2:
            self.level_cleared = True
            self.score += SCORE_LEVEL_CLEAR
            self._emit_sound("level_clear")
            return

        # Check guard catch
        for g in self.guards:
            if g.state not in ("PATROL", "CLIMBING_OUT"):
                continue
            if abs(g.x - p.x) < 0.44 and abs(g.y - p.y) < 0.44:
                self._kill_player()
                return

    def _reveal_exit(self) -> None:
        self.exit_revealed = True
        self.banner_message = "ALL GOLD COLLECTED! CLIMB THE EXIT LADDER!"
        self.banner_timer = 3.2
        for ec, er in self.parsed.exit_tiles:
            self._spawn_burst(ec, er, (94, 242, 162), count=8, speed=3.2, life=0.6)
        self._emit_sound("exit_reveal")

    def _kill_player(self) -> None:
        if self.player_dead:
            return
        self.player_dead = True
        self.lives -= 1
        self._spawn_burst(self.player.x, self.player.y, (56, 189, 248), count=18, speed=5.0, life=0.65)
        self._emit_sound("death")


def verify_level_reachability(level_def: LevelDef) -> list[str]:
    """Verify via graph search that all gold and at least one top exit are reachable from P.

    Returns a list of error strings (empty means valid and reachable).
    """
    parsed = parse_level(level_def)
    grid = parsed.grid
    errors: list[str] = []

    def tile(c: int, r: int) -> Tile:
        if c < 0 or c >= GRID_COLS or r >= GRID_ROWS:
            return Tile.SOLID
        if r < 0:
            return Tile.EMPTY
        return grid[r][c]

    def blocking(c: int, r: int, exit_open: bool) -> bool:
        t = tile(c, r)
        if t == Tile.EXIT:
            return False
        return t in (Tile.BRICK, Tile.SOLID, Tile.TRAPDOOR)

    def ladder(c: int, r: int, exit_open: bool) -> bool:
        t = tile(c, r)
        return t == Tile.LADDER or (exit_open and t == Tile.EXIT)

    def floor(c: int, r: int, exit_open: bool) -> bool:
        if r + 1 >= GRID_ROWS:
            return True
        b = tile(c, r + 1)
        if b in (Tile.BRICK, Tile.SOLID, Tile.LADDER):
            return True
        if exit_open and b == Tile.EXIT:
            return True
        return False

    def reachable_set(exit_open: bool) -> set[tuple[int, int]]:
        visited: set[tuple[int, int]] = {parsed.player_spawn}
        q: deque[tuple[int, int]] = deque([parsed.player_spawn])
        while q:
            c, r = q.popleft()
            sup = (
                ladder(c, r, exit_open)
                or tile(c, r) == Tile.BAR
                or floor(c, r, exit_open)
            )
            neighbors: list[tuple[int, int]] = []
            if not sup:
                if r + 1 < GRID_ROWS and not blocking(c, r + 1, exit_open):
                    neighbors.append((c, r + 1))
            else:
                for dc in (-1, 1):
                    nc = c + dc
                    if 0 <= nc < GRID_COLS and not blocking(nc, r, exit_open):
                        neighbors.append((nc, r))
                    # Also allow digging brick at (nc, r + 1) if (nc, r) is open or already excavated
                    if (
                        0 <= nc < GRID_COLS
                        and r + 1 < GRID_ROWS
                        and tile(nc, r + 1) == Tile.BRICK
                        and (not blocking(nc, r, exit_open) or (nc, r) in visited)
                        and not ladder(nc, r, exit_open)
                        and (nc, r) not in parsed.gold_spawns
                    ):
                        neighbors.append((nc, r + 1))
                if ladder(c, r, exit_open) and r - 1 >= 0 and not blocking(c, r - 1, exit_open):
                    neighbors.append((c, r - 1))
                if r + 1 < GRID_ROWS and not blocking(c, r + 1, exit_open):
                    if ladder(c, r, exit_open) or ladder(c, r + 1, exit_open) or tile(c, r) == Tile.BAR:
                        neighbors.append((c, r + 1))
            for nxt in neighbors:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        return visited

    reach_no_exit = reachable_set(exit_open=False)
    for gc, gr in parsed.gold_spawns:
        if (gc, gr) not in reach_no_exit:
            errors.append(f"Level {level_def.number} ({level_def.name}): gold at ({gc}, {gr}) is unreachable")

    reach_with_exit = reachable_set(exit_open=True)
    top_exits = [pos for pos in parsed.exit_tiles if pos[1] == 0 and pos in reach_with_exit]
    if not top_exits:
        errors.append(f"Level {level_def.number} ({level_def.name}): no row-0 exit tile is reachable")

    return errors
