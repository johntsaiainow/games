"""Core Tamagotchi pet state, lifecycle simulation, and persistence."""

from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


STAGES = ("egg", "baby", "child", "teen", "adult", "senior", "dead")

# Age thresholds in simulated pet-seconds
STAGE_AGE_THRESHOLDS: Dict[str, float] = {
    "egg": 0.0,
    "baby": 12.0,       # Hatches after ~12s
    "child": 120.0,     # ~2 minutes
    "teen": 360.0,      # ~6 minutes
    "adult": 840.0,     # ~14 minutes
    "senior": 2400.0,   # ~40 minutes
}

ADULT_VARIANTS = ("lumina", "mochi", "spark", "grump")

DEFAULT_SAVE_PATH = Path.home() / ".local" / "share" / "tamagochi" / "save.json"


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a numeric value between low and high inclusive."""
    return max(low, min(high, value))


@dataclass
class Pet:
    """Represents a virtual Tamagotchi creature and its lifecycle state."""

    name: str = "Tama"
    stage: str = "egg"
    variant: str = "classic"
    age_seconds: float = 0.0

    # Core meters (0..100)
    hunger: float = 80.0
    happiness: float = 80.0
    energy: float = 90.0
    cleanliness: float = 100.0
    health: float = 100.0
    discipline: float = 50.0

    weight: int = 5
    poops: int = 0
    is_sleeping: bool = False
    lights_off: bool = False
    is_sick: bool = False
    wants_attention: bool = False
    misbehaving: bool = False

    care_mistakes: int = 0
    games_won: int = 0
    snacks_eaten: int = 0
    meals_eaten: int = 0

    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)

    # Internal timers (seconds)
    _poop_timer: float = 0.0
    _attention_timer: float = 0.0
    _care_penalty_timer: float = 0.0
    _sleep_cycle_timer: float = 0.0

    def is_alive(self) -> bool:
        """Return True if the pet has not died."""
        return self.stage != "dead"

    def needs_attention(self) -> bool:
        """Return True if any urgent condition calls for user attention."""
        if not self.is_alive() or self.stage == "egg":
            return False
        return (
            self.hunger <= 25.0
            or self.happiness <= 25.0
            or self.energy <= 20.0
            or self.poops >= 2
            or self.is_sick
            or self.misbehaving
            or self.wants_attention
            or (self.is_sleeping and not self.lights_off)
        )

    def mood(self) -> str:
        """Return the current high-level mood key for sprite rendering."""
        if not self.is_alive():
            return "dead"
        if self.stage == "egg":
            return "egg"
        if self.is_sleeping:
            return "sleeping"
        if self.is_sick:
            return "sick"
        if self.hunger <= 25.0 or self.happiness <= 25.0 or self.poops >= 2:
            return "sad"
        if self.happiness >= 75.0 and self.hunger >= 60.0 and self.health >= 75.0:
            return "happy"
        return "idle"

    def status_summary(self) -> str:
        """Return a short human-readable status message."""
        if not self.is_alive():
            return f"{self.name} became an angel. Press [N] for a new egg."
        if self.stage == "egg":
            rem = max(0, int(STAGE_AGE_THRESHOLDS["baby"] - self.age_seconds))
            return f"Egg is warming up... hatching in ~{rem}s!"
        if self.is_sick:
            return f"{self.name} feels sick! Give medicine [M]."
        if self.is_sleeping and not self.lights_off:
            return f"{self.name} is trying to sleep! Turn lights off [L]."
        if self.is_sleeping:
            return f"{self.name} is sleeping peacefully..."
        if self.misbehaving:
            return f"{self.name} is being naughty! Discipline [D]."
        if self.poops > 0:
            return f"There is mess to clean ({self.poops})! Clean [C]."
        if self.hunger <= 25.0:
            return f"{self.name} is starving! Feed a meal [F]."
        if self.happiness <= 25.0:
            return f"{self.name} is bored! Play a game [P]."
        if self.energy <= 20.0:
            return f"{self.name} is exhausted! Turn lights off [L] to rest."
        if self.happiness >= 80.0 and self.health >= 80.0:
            return f"{self.name} is thriving and cheerful!"
        return f"{self.name} is wandering around."

    def feed_meal(self) -> Tuple[bool, str]:
        """Feed a healthy meal that restores hunger and adds 1 weight."""
        if not self._can_interact():
            return False, self._blocked_reason()
        if self.hunger >= 95.0:
            return False, f"{self.name} is already full!"
        self.hunger = clamp(self.hunger + 30.0)
        self.happiness = clamp(self.happiness + 4.0)
        self.health = clamp(self.health + 2.0)
        self.weight = min(99, self.weight + 1)
        self.meals_eaten += 1
        self._poop_timer += 25.0
        return True, f"Yum! {self.name} ate a healthy meal."

    def feed_snack(self) -> Tuple[bool, str]:
        """Feed a sweet snack that boosts happiness but adds weight and risk."""
        if not self._can_interact():
            return False, self._blocked_reason()
        if self.snacks_eaten > 0 and self.weight >= 85:
            return False, f"{self.name} shouldn't have more sweets right now."
        self.happiness = clamp(self.happiness + 22.0)
        self.hunger = clamp(self.hunger + 10.0)
        self.energy = clamp(self.energy + 5.0)
        self.weight = min(99, self.weight + 2)
        self.snacks_eaten += 1
        # Too many snacks without exercise can upset tummy
        if self.snacks_eaten % 5 == 0 and random.random() < 0.45:
            self.is_sick = True
            self.health = clamp(self.health - 15.0)
            return True, f"Too many snacks! {self.name} got a tummy ache."
        return True, f"Sweet! {self.name} loved the snack!"

    def toggle_lights(self) -> Tuple[bool, str]:
        """Toggle the room lights; turning lights off lets tired pets sleep."""
        if not self.is_alive():
            return False, self._blocked_reason()
        if self.stage == "egg":
            return False, "Keep the egg warm—no need to toggle lights yet."
        self.lights_off = not self.lights_off
        if self.lights_off:
            if self.energy < 85.0 or self.is_sleeping:
                self.is_sleeping = True
                return True, f"Lights off. {self.name} curled up to sleep."
            return True, f"Lights dimmed. {self.name} is resting quietly."
        else:
            if self.is_sleeping and self.energy >= 50.0:
                self.is_sleeping = False
                return True, f"Lights on! {self.name} woke up refreshed."
            if self.is_sleeping:
                return True, f"Lights on, though {self.name} is still sleepy!"
            return True, "Lights turned on."

    def give_medicine(self) -> Tuple[bool, str]:
        """Treat sickness and restore a bit of health."""
        if not self._can_interact(allow_sleeping=False, allow_sick=True):
            return False, self._blocked_reason()
        if not self.is_sick and self.health >= 90.0:
            self.happiness = clamp(self.happiness - 5.0)
            return False, f"{self.name} isn't sick and dislikes bitter medicine!"
        was_sick = self.is_sick
        self.is_sick = False
        self.health = clamp(self.health + 35.0)
        self.happiness = clamp(self.happiness - 3.0)
        if was_sick:
            return True, f"Medicine worked! {self.name} feels much better."
        return True, f"Vitamins given. Health restored!"

    def clean(self) -> Tuple[bool, str]:
        """Clean up poops and refresh cleanliness."""
        if not self.is_alive() or self.stage == "egg":
            return False, self._blocked_reason()
        if self.poops == 0 and self.cleanliness >= 95.0:
            return False, "The room is already sparkling clean!"
        cleared = self.poops
        self.poops = 0
        self.cleanliness = 100.0
        self.happiness = clamp(self.happiness + 8.0)
        if cleared > 0:
            return True, f"Flushed away {cleared} mess{'es' if cleared > 1 else ''}!"
        return True, "Tidied up the habitat!"

    def discipline_pet(self) -> Tuple[bool, str]:
        """Scold the pet when misbehaving or falsely calling for attention."""
        if not self._can_interact(allow_sick=False):
            return False, self._blocked_reason()
        if self.misbehaving or self.wants_attention:
            self.misbehaving = False
            self.wants_attention = False
            self.discipline = clamp(self.discipline + 20.0)
            self.happiness = clamp(self.happiness - 4.0)
            return True, f"{self.name} learned good manners! (+Discipline)"
        # Scolding unnecessarily hurts happiness and lowers trust
        self.happiness = clamp(self.happiness - 15.0)
        return False, f"{self.name} wasn't misbehaving and looks hurt."

    def apply_minigame_result(self, won: bool, score: int = 0) -> str:
        """Apply stat changes after completing a mini-game."""
        if not self.is_alive() or self.stage == "egg":
            return "Cannot play right now."
        self.energy = clamp(self.energy - 10.0)
        self.hunger = clamp(self.hunger - 6.0)
        self.weight = max(1, self.weight - (2 if won else 1))
        if won:
            self.games_won += 1
            boost = clamp(18.0 + score * 2.0, 15.0, 35.0)
            self.happiness = clamp(self.happiness + boost)
            return f"Victory! {self.name} gained +{int(boost)} happiness!"
        self.happiness = clamp(self.happiness + 6.0)
        return f"Good effort! {self.name} still had fun (+6 happiness)."

    def advance_time(self, elapsed_seconds: float, rng: Optional[random.Random] = None) -> List[str]:
        """Advance simulation state by elapsed_seconds; returns event messages."""
        if elapsed_seconds <= 0 or not self.is_alive():
            self.last_updated = time.time()
            return []

        rand = rng or random.Random()
        events: List[str] = []

        # Step in chunks so long offline intervals behave smoothly and fairly
        remaining = min(elapsed_seconds, 7 * 24 * 3600.0)
        step = 5.0
        while remaining > 0 and self.is_alive():
            dt = min(step, remaining)
            remaining -= dt
            events.extend(self._step(dt, rand))

        self.last_updated = time.time()
        return events

    def _step(self, dt: float, rand: random.Random) -> List[str]:
        events: List[str] = []
        self.age_seconds += dt

        # Egg stage only counts down until hatching
        if self.stage == "egg":
            if self.age_seconds >= STAGE_AGE_THRESHOLDS["baby"]:
                self.stage = "baby"
                self.hunger = 75.0
                self.happiness = 80.0
                self.energy = 90.0
                self.health = 100.0
                events.append(f"Crack! {self.name} hatched into a baby!")
            return events

        # Sleep vs awake metabolism
        if self.is_sleeping:
            recovery = 2.6 if self.lights_off else 1.2
            self.energy = clamp(self.energy + recovery * dt)
            self.hunger = clamp(self.hunger - 0.14 * dt)
            self.happiness = clamp(self.happiness - 0.05 * dt)
            if not self.lights_off:
                self._care_penalty_timer += dt * 0.5
            # Wake up when well rested and lights are on, or completely full
            if self.energy >= 98.0 and not self.lights_off:
                self.is_sleeping = False
                events.append(f"{self.name} woke up!")
            elif self.energy >= 100.0 and self._sleep_cycle_timer >= 40.0:
                self.is_sleeping = False
                self.lights_off = False
                self._sleep_cycle_timer = 0.0
                events.append(f"Morning! {self.name} woke up rested.")
            else:
                self._sleep_cycle_timer += dt
        else:
            # Awake decay rates (tuned for engaging real-time play, yet survivable offline)
            stage_factor = {
                "baby": 1.35,
                "child": 1.1,
                "teen": 1.0,
                "adult": 0.9,
                "senior": 1.05,
            }.get(self.stage, 1.0)

            self.hunger = clamp(self.hunger - 0.36 * stage_factor * dt)
            self.happiness = clamp(self.happiness - 0.28 * stage_factor * dt)
            self.energy = clamp(self.energy - 0.22 * stage_factor * dt)

            # Auto-sleep when exhausted
            if self.energy <= 8.0:
                self.is_sleeping = True
                self._sleep_cycle_timer = 0.0
                events.append(f"{self.name} fell asleep from exhaustion!")

            # Poop accumulation
            self._poop_timer += dt
            poop_interval = 75.0 if self.stage == "baby" else 115.0
            if self._poop_timer >= poop_interval:
                self._poop_timer -= poop_interval
                if self.poops < 4:
                    self.poops += 1
                    self.cleanliness = clamp(self.cleanliness - 22.0)
                    events.append(f"Uh oh! {self.name} made a mess.")

            # Occasional misbehavior / fake attention call for discipline gameplay
            self._attention_timer += dt
            if self._attention_timer >= 95.0:
                self._attention_timer = 0.0
                if not self.misbehaving and self.discipline < 90.0 and rand.random() < 0.35:
                    self.misbehaving = True
                    self.wants_attention = True
                    events.append(f"{self.name} is acting cheeky!")

        # Cleanliness & sickness interactions
        if self.poops > 0:
            self.cleanliness = clamp(self.cleanliness - (0.35 * self.poops) * dt)
            self.happiness = clamp(self.happiness - (0.12 * self.poops) * dt)

        if (self.poops >= 3 or self.cleanliness <= 25.0) and not self.is_sick:
            if rand.random() < 0.02 * dt:
                self.is_sick = True
                events.append(f"{self.name} caught a bug from the mess!")

        # Health impacts
        health_delta = 0.0
        if self.hunger <= 5.0:
            health_delta -= 0.75 * dt
        if self.happiness <= 5.0:
            health_delta -= 0.35 * dt
        if self.is_sick:
            health_delta -= 0.55 * dt
        if self.poops >= 3:
            health_delta -= 0.25 * dt

        if health_delta < 0:
            self.health = clamp(self.health + health_delta)
        elif self.hunger >= 50.0 and self.cleanliness >= 60.0 and not self.is_sick:
            self.health = clamp(self.health + 0.15 * dt)

        # Track care mistakes when urgent issues stay unresolved
        if self.hunger <= 15.0 or self.happiness <= 15.0 or self.is_sick or self.poops >= 3:
            self._care_penalty_timer += dt
            if self._care_penalty_timer >= 60.0:
                self._care_penalty_timer = 0.0
                self.care_mistakes += 1
        else:
            self._care_penalty_timer = max(0.0, self._care_penalty_timer - dt * 0.5)

        # Death check
        if self.health <= 0.0:
            self.stage = "dead"
            self.is_sleeping = False
            events.append(f"Oh no! {self.name} has passed away...")
            return events

        # Evolution checks
        events.extend(self._check_evolution())
        return events

    def _check_evolution(self) -> List[str]:
        events: List[str] = []
        if self.stage == "baby" and self.age_seconds >= STAGE_AGE_THRESHOLDS["child"]:
            self.stage = "child"
            events.append(f"{self.name} evolved into a Child!")
        elif self.stage == "child" and self.age_seconds >= STAGE_AGE_THRESHOLDS["teen"]:
            self.stage = "teen"
            events.append(f"{self.name} evolved into a Teen!")
        elif self.stage == "teen" and self.age_seconds >= STAGE_AGE_THRESHOLDS["adult"]:
            self.stage = "adult"
            self.variant = self._choose_adult_variant()
            events.append(f"{self.name} grew into Adult ({self.variant.title()})!")
        elif self.stage == "adult" and self.age_seconds >= STAGE_AGE_THRESHOLDS["senior"]:
            self.stage = "senior"
            events.append(f"{self.name} reached the wise Senior stage!")
        return events

    def _choose_adult_variant(self) -> str:
        """Select adult form based on care mistakes, discipline, and play."""
        if self.care_mistakes <= 1 and self.discipline >= 65.0:
            return "lumina"
        if self.games_won >= 3 and self.weight <= 35:
            return "spark"
        if self.care_mistakes >= 5:
            return "grump"
        return "mochi"

    def _can_interact(self, allow_sleeping: bool = False, allow_sick: bool = False) -> bool:
        if not self.is_alive() or self.stage == "egg":
            return False
        if self.is_sleeping and not allow_sleeping:
            return False
        if self.is_sick and not allow_sick:
            return False
        return True

    def _blocked_reason(self) -> str:
        if not self.is_alive():
            return f"{self.name} is an angel now. Press [N] for a new egg."
        if self.stage == "egg":
            return "Wait for the egg to hatch first!"
        if self.is_sleeping:
            return f"{self.name} is fast asleep! Turn lights on [L] first."
        if self.is_sick:
            return f"{self.name} is sick and refuses! Give medicine [M] first."
        return "Cannot do that right now."

    def formatted_age(self) -> str:
        """Return compact human-readable pet age."""
        total = int(self.age_seconds)
        days, rem = divmod(total, 86400)
        hours, rem = divmod(rem, 3600)
        mins, secs = divmod(rem, 60)
        if days > 0:
            return f"{days}d {hours}h"
        if hours > 0:
            return f"{hours}h {mins}m"
        if mins > 0:
            return f"{mins}m {secs:02d}s"
        return f"{secs}s"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize pet state to a JSON-safe dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Pet":
        """Reconstruct a Pet from a saved dictionary, ignoring unknown fields."""
        valid_fields = cls.__dataclass_fields__.keys()
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


def save_pet(pet: Pet, path: Path = DEFAULT_SAVE_PATH) -> None:
    """Persist pet state atomically to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    payload = json.dumps(pet.to_dict(), indent=2)
    tmp_path.write_text(payload, encoding="utf-8")
    tmp_path.replace(path)


def load_pet(path: Path = DEFAULT_SAVE_PATH) -> Optional[Pet]:
    """Load saved pet from disk, or return None if missing or corrupt."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        return Pet.from_dict(data)
    except (OSError, ValueError, TypeError):
        return None
