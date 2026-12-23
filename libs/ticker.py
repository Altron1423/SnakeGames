class Tick:
    """A simple monotonically increasing tick counter."""

    _tick_: int

    def __init__(self):
        self._tick_ = 0

    def tick(self):
        self._tick_ += 1

    def __int__(self):
        return self._tick_

    def __str__(self):
        return f"<Tick:{self._tick_}>"

    def __mod__(self, other: int) -> bool:
        return self._tick_ % other == 0


class Ticker:
    """Maintains a main tick and named independent tick counters."""

    _tick_: Tick
    custom_ticks: dict[str, Tick]

    def __init__(self):
        self._tick_ = Tick()
        self.custom_ticks = {}

    def tick(self):
        self._tick_.tick()
        for tick in self.custom_ticks.values():
            tick.tick()

    def add_tick(self, tick_name: str) -> Tick:
        self.custom_ticks[tick_name] = Tick()
        return self.custom_ticks[tick_name]

    def get(self, tick_name: str | None = None) -> Tick | None:
        if tick_name is None:
            return self._tick_
        return self.custom_ticks.get(tick_name)

    def __int__(self):
        return int(self._tick_)

    def __str__(self):
        return str(self._tick_)

    def __mod__(self, other: int) -> bool:
        return self._tick_ % other


MainTicker = Ticker()
