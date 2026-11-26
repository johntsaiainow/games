"""Pure game state and physics engine for the Console Chrome Dino game."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
import os
from pathlib import Path
import random
from typing import List, Optional, Tuple

from sprites import (
    CACTUS_VARIANTS,
    CLOUD_SPRITE,
    DINO_CRASH,
    DINO_DUCK_FRAMES,
    DINO_IDLE,
    DINO_JUMP,
    DINO_RUN_FRAMES,
    PTERO_FRAMES,
    Sprite,
)


class GamePhase(Enum):
    WAITING = auto()
    RUNNING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


@dataclass
class Obstacle:
    kind: str  # "cactus" or "ptero"
    x: float
    y_offset: float  # Height above ground (0.0 = resting on ground)
    variant: Sprite
    anim_timer: float = 0.0
    anim_frame: int = 0
    speed_delta: float = 0.0  # Pterodactyls can fly slightly faster/slower

    @property
    def sprite(self) -> Sprite:
        if self.kind == "ptero":
            return PTERO_FRAMES[self.anim_frame % len(PTERO_FRAMES)]
        return self.variant

    @property
    def width(self) -> int:
        return self.sprite.width


@dataclass
class Cloud:
    x: float
    y: int  # Row from top
    speed_factor: float = 0.25


@dataclass
class Star:
    x: float
    y: int
    glyph: str


@dataclass
class DinoState:
    x: float = 6.0
    y_offset: float = 0.0
    vy: float = 0.0
    is_ducking: bool = False
    duck_timer: float = 0.0
    fast_falling: bool = False
    anim_timer: float = 0.0
    anim_frame: int = 0

    @property
    def is_airborne(self) -> bool:
        return self.y_offset > 0.0 or self.vy > 0.0

    def current_sprite(self, phase: GamePhase) -> Sprite:
        if phase == GamePhase.GAME_OVER:
            return DINO_CRASH
        if phase == GamePhase.WAITING:
            return DINO_IDLE
        if self.y_offset > 0.0:
            return DINO_JUMP
        if self.is_ducking:
            return DINO_DUCK_FRAMES[self.anim_frame % len(DINO_DUCK_FRAMES)]
        return DINO_RUN_FRAMES[self.anim_frame % len(DINO_RUN_FRAMES)]


def default_highscore_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home) if state_home else Path.home() / ".local" / "state"
    return base / "chrome-dino-console" / "highscore"


def load_highscore(path: Path) -> int:
    try:
        raw = path.read_text(encoding="utf-8").strip()
        val = int(raw)
        return max(0, val)
    except (OSError, ValueError):
        return 0


def save_highscore(path: Path, score: int) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{int(score)}\n", encoding="utf-8")
    except OSError:
        pass


class DinoEngine:
    """Headless simulation engine for Chrome Dino in the terminal."""

    # Physics constants (units: terminal cells and seconds)
    JUMP_VELOCITY = 40.0
    GRAVITY = 100.0
    FAST_FALL_GRAVITY = 340.0
    BASE_SPEED = 36.0
    MAX_SPEED = 82.0
    SPEED_ACCEL = 0.55  # cols/sec gained per second
    SCORE_RATE = 10.0  # points per second at base speed
    DUCK_HOLD_DURATION = 0.42  # seconds refreshed by key-repeat
    RESTART_COOLDOWN = 0.25

    PTERO_UNLOCK_SCORE = 250
    PTERO_ALTITUDES = (0.0, 4.0, 5.0)  # low (jump), mid (duck/jump), high (duck)

    NIGHT_INTERVAL = 700
    NIGHT_DURATION = 250

    GROUND_PATTERN = "____.___,___-___.____,____-____.___.__,-____."

    def __init__(
        self,
        width: int = 80,
        height: int = 24,
        highscore_path: Optional[Path] = None,
        rng: Optional[random.Random] = None,
        speed_multiplier: float = 1.0,
    ) -> None:
        self.width = width
        self.height = height
        self.rng = rng or random.Random()
        self.highscore_path = highscore_path if highscore_path is not None else default_highscore_path()
        self.high_score = load_highscore(self.highscore_path)
        self.base_speed = self.BASE_SPEED * max(0.5, min(speed_multiplier, 2.5))

        self.phase = GamePhase.WAITING
        self.dino = DinoState()
        self.obstacles: List[Obstacle] = []
        self.clouds: List[Cloud] = []
        self.stars: List[Star] = []

        self.speed = self.base_speed
        self.distance = 0.0
        self.score = 0
        self._score_accum = 0.0
        self.ground_scroll = 0.0
        self.next_gap = 35.0
        self.game_over_timer = 0.0

        self.last_milestone = 0
        self.milestone_flash_timer = 0.0
        self.milestone_display_score = 0
        self.milestone_bell_pending = False

        self.sound_enabled = False
        self._init_scenery()

    @property
    def ground_y(self) -> int:
        return max(10, self.height - 3)

    @property
    def is_night(self) -> bool:
        return self.score >= self.NIGHT_INTERVAL and (
            (self.score % self.NIGHT_INTERVAL) < self.NIGHT_DURATION
        )

    def resize(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        for star in self.stars:
            if star.y >= max(3, self.ground_y - 7):
                star.y = self.rng.randint(2, max(2, self.ground_y - 8))
        for cloud in self.clouds:
            if cloud.y >= max(3, self.ground_y - 7):
                cloud.y = self.rng.randint(2, max(2, self.ground_y - 8))

    def _init_scenery(self) -> None:
        self.clouds.clear()
        self.stars.clear()
        sky_bottom = max(4, self.ground_y - 8)
        for i in range(3):
            cx = (self.width / 3.0) * i + self.rng.uniform(4.0, 18.0)
            cy = self.rng.randint(2, sky_bottom)
            self.clouds.append(Cloud(x=cx, y=cy, speed_factor=self.rng.uniform(0.18, 0.30)))
        for _ in range(12):
            sx = self.rng.uniform(2.0, max(10.0, float(self.width - 2)))
            sy = self.rng.randint(1, sky_bottom)
            glyph = self.rng.choice((".", "*", "+"))
            self.stars.append(Star(x=sx, y=sy, glyph=glyph))

    def start_or_restart(self) -> None:
        if self.phase == GamePhase.WAITING:
            self.phase = GamePhase.RUNNING
            return
        if self.phase == GamePhase.GAME_OVER and self.game_over_timer >= self.RESTART_COOLDOWN:
            self.reset_run()

    def reset_run(self) -> None:
        self.phase = GamePhase.RUNNING
        self.dino = DinoState()
        self.obstacles.clear()
        self.speed = self.base_speed
        self.distance = 0.0
        self.score = 0
        self._score_accum = 0.0
        self.ground_scroll = 0.0
        self.next_gap = self.rng.uniform(28.0, 42.0)
        self.game_over_timer = 0.0
        self.last_milestone = 0
        self.milestone_flash_timer = 0.0
        self.milestone_display_score = 0
        self.milestone_bell_pending = False

    def toggle_pause(self) -> None:
        if self.phase == GamePhase.RUNNING:
            self.phase = GamePhase.PAUSED
        elif self.phase == GamePhase.PAUSED:
            self.phase = GamePhase.RUNNING

    def press_jump(self) -> None:
        if self.phase == GamePhase.WAITING:
            self.phase = GamePhase.RUNNING
            self._trigger_jump()
            return
        if self.phase == GamePhase.GAME_OVER:
            if self.game_over_timer >= self.RESTART_COOLDOWN:
                self.reset_run()
            return
        if self.phase == GamePhase.RUNNING:
            self._trigger_jump()

    def _trigger_jump(self) -> None:
        if self.dino.y_offset <= 0.05 and self.dino.vy <= 0.0:
            self.dino.y_offset = 0.0
            self.dino.vy = self.JUMP_VELOCITY
            self.dino.is_ducking = False
            self.dino.duck_timer = 0.0
            self.dino.fast_falling = False

    def press_duck(self) -> None:
        if self.phase != GamePhase.RUNNING:
            return
        if self.dino.y_offset > 0.0:
            self.dino.fast_falling = True
            self.dino.is_ducking = False
            self.dino.duck_timer = 0.0
        else:
            self.dino.is_ducking = True
            self.dino.duck_timer = self.DUCK_HOLD_DURATION

    def release_duck(self) -> None:
        self.dino.is_ducking = False
        self.dino.duck_timer = 0.0

    def update(self, dt: float) -> None:
        dt = max(0.0, min(dt, 0.05))

        if self.phase == GamePhase.GAME_OVER:
            self.game_over_timer += dt
            return

        if self.phase != GamePhase.RUNNING:
            return

        # Speed and score progression
        self.speed = min(self.MAX_SPEED, self.speed + self.SPEED_ACCEL * dt)
        speed_mult = self.speed / self.BASE_SPEED
        self._score_accum += self.SCORE_RATE * speed_mult * dt
        new_score = int(self._score_accum)
        if new_score != self.score:
            self.score = new_score
            if self.score > self.high_score:
                self.high_score = self.score
            milestone = (self.score // 100) * 100
            if milestone > 0 and milestone > self.last_milestone:
                self.last_milestone = milestone
                self.milestone_display_score = milestone
                self.milestone_flash_timer = 1.2
                if self.sound_enabled:
                    self.milestone_bell_pending = True

        if self.milestone_flash_timer > 0.0:
            self.milestone_flash_timer = max(0.0, self.milestone_flash_timer - dt)

        # Ground & scenery scrolling
        self.distance += self.speed * dt
        self.ground_scroll = (self.ground_scroll + self.speed * dt) % len(self.GROUND_PATTERN)
        self._update_scenery(dt)

        # Dino physics
        self._update_dino(dt)

        # Obstacles
        self._update_obstacles(dt)
        self._maybe_spawn_obstacle()

        # Collision check
        if self._check_collision():
            self._handle_crash()

    def _update_scenery(self, dt: float) -> None:
        sky_bottom = max(4, self.ground_y - 8)
        for cloud in self.clouds:
            cloud.x -= self.speed * cloud.speed_factor * dt
            if cloud.x + len(CLOUD_SPRITE[1]) < 0:
                cloud.x = float(self.width) + self.rng.uniform(2.0, 16.0)
                cloud.y = self.rng.randint(2, sky_bottom)

        if self.is_night:
            for star in self.stars:
                star.x -= self.speed * 0.08 * dt
                if star.x < 0:
                    star.x = float(self.width - 1)
                    star.y = self.rng.randint(1, sky_bottom)

    def _update_dino(self, dt: float) -> None:
        if self.dino.y_offset > 0.0 or self.dino.vy > 0.0:
            gravity = self.FAST_FALL_GRAVITY if self.dino.fast_falling else self.GRAVITY
            self.dino.y_offset += self.dino.vy * dt
            self.dino.vy -= gravity * dt
            if self.dino.y_offset <= 0.0:
                self.dino.y_offset = 0.0
                self.dino.vy = 0.0
                self.dino.fast_falling = False
        else:
            if self.dino.duck_timer > 0.0:
                self.dino.duck_timer = max(0.0, self.dino.duck_timer - dt)
                if self.dino.duck_timer <= 0.0:
                    self.dino.is_ducking = False

        self.dino.anim_timer += dt
        step_period = max(0.06, 0.12 * (self.BASE_SPEED / self.speed))
        if self.dino.anim_timer >= step_period:
            self.dino.anim_timer -= step_period
            self.dino.anim_frame = (self.dino.anim_frame + 1) % 2

    def _update_obstacles(self, dt: float) -> None:
        for obs in self.obstacles:
            obs.x -= (self.speed + obs.speed_delta) * dt
            if obs.kind == "ptero":
                obs.anim_timer += dt
                if obs.anim_timer >= 0.18:
                    obs.anim_timer -= 0.18
                    obs.anim_frame = (obs.anim_frame + 1) % len(PTERO_FRAMES)

        self.obstacles = [obs for obs in self.obstacles if obs.x + obs.width > -2]

    def _maybe_spawn_obstacle(self) -> None:
        if self.obstacles:
            rightmost = max(obs.x + obs.width for obs in self.obstacles)
            if self.width - rightmost < self.next_gap:
                return
        elif self.distance < 18.0:
            return

        spawn_ptero = (
            self.score >= self.PTERO_UNLOCK_SCORE and self.rng.random() < 0.24
        )
        if spawn_ptero:
            y_off = self.rng.choice(self.PTERO_ALTITUDES)
            speed_delta = self.rng.uniform(-4.0, 5.0)
            self.obstacles.append(
                Obstacle(
                    kind="ptero",
                    x=float(self.width),
                    y_offset=y_off,
                    variant=PTERO_FRAMES[0],
                    speed_delta=speed_delta,
                )
            )
        else:
            variant = self.rng.choice(CACTUS_VARIANTS)
            self.obstacles.append(
                Obstacle(
                    kind="cactus",
                    x=float(self.width),
                    y_offset=0.0,
                    variant=variant,
                )
            )

        min_gap = max(24.0, self.speed * 0.65)
        max_gap = min_gap + max(20.0, self.speed * 0.55)
        self.next_gap = self.rng.uniform(min_gap, max_gap)

    def get_hitbox(
        self, x: float, y_offset: float, sprite: Sprite
    ) -> Tuple[float, float, float, float]:
        """Return half-open AABB (x1, y1, x2, y2) in world coordinates."""
        hb = sprite.hitbox
        x1 = x + hb.left
        x2 = x + sprite.width - hb.right
        y1 = self.ground_y - y_offset - sprite.height + hb.top
        y2 = self.ground_y - y_offset - hb.bottom
        return (x1, y1, x2, y2)

    def _check_collision(self) -> bool:
        dino_sprite = self.dino.current_sprite(self.phase)
        dx1, dy1, dx2, dy2 = self.get_hitbox(
            self.dino.x, self.dino.y_offset, dino_sprite
        )
        for obs in self.obstacles:
            ox1, oy1, ox2, oy2 = self.get_hitbox(obs.x, obs.y_offset, obs.sprite)
            if dx1 < ox2 and dx2 > ox1 and dy1 < oy2 and dy2 > oy1:
                return True
        return False

    def _handle_crash(self) -> None:
        self.phase = GamePhase.GAME_OVER
        self.game_over_timer = 0.0
        if self.score >= self.high_score:
            self.high_score = self.score
            save_highscore(self.highscore_path, self.high_score)
