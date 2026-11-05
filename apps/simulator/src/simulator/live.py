import threading
from dataclasses import dataclass
from datetime import timedelta
from typing import Final, Literal, get_args

from simulator.client import ApiUnavailable
from simulator.demo_week import LIVE_END
from simulator.player import InvalidMove, Player

Speed = Literal[1, 5, 15, 60]
LiveMode = Literal["paused", "playing"]
SPEEDS: Final[tuple[Speed, ...]] = get_args(Speed)
TICK_SECONDS: Final = 1.0
DEFAULT_SPEED: Final[Speed] = 5


@dataclass(frozen=True)
class LiveState:
    mode: LiveMode
    speed: Speed
    last_error: str | None


class Live:
    def __init__(self, player: Player, tick_seconds: float = TICK_SECONDS) -> None:
        self.player = player
        self.tick_seconds = tick_seconds
        self.mode: LiveMode = "paused"
        self.speed: Speed = DEFAULT_SPEED
        self.last_error: str | None = None
        self.state = threading.Lock()
        self.wakeup = threading.Event()

    def play(self, speed: Speed) -> None:
        if self.player.position() >= LIVE_END:
            raise InvalidMove("the live end has been reached; run make reset to start over")
        with self.state:
            self.speed = speed
            self.last_error = None
            if self.mode == "playing":
                return
            self.mode = "playing"
            self.wakeup = threading.Event()
            threading.Thread(target=self.run, args=(self.wakeup,), daemon=True).start()

    def snapshot(self) -> LiveState:
        with self.state:
            return LiveState(self.mode, self.speed, self.last_error)

    def pause(self) -> None:
        with self.state:
            self.mode = "paused"
            self.wakeup.set()

    def run(self, wakeup: threading.Event) -> None:
        while not wakeup.wait(self.tick_seconds) and self.tick():
            continue

    def tick(self) -> bool:
        position = self.player.position()
        target = min(position + timedelta(minutes=self.speed), LIVE_END)
        if target <= position:
            self.pause()
            return False
        try:
            self.player.advance_to(target)
        except (ApiUnavailable, InvalidMove) as error:
            self.last_error = str(error)
            self.pause()
            return False
        if target >= LIVE_END:
            self.pause()
            return False
        return self.mode == "playing"
