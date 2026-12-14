from collections import defaultdict
from datetime import datetime


class InProcessEventBus:
    def __init__(self):
        self._handlers = defaultdict(list)
        self._recent_events = []
        self._total_published = 0

    def subscribe(self, event_name: str, handler):
        self._handlers[event_name].append(handler)

    def publish(self, event_name: str, payload: dict):
        self._total_published += 1
        self._recent_events.insert(
            0,
            {
                "evento": event_name,
                "hora": datetime.now().strftime("%H:%M:%S"),
                "resumen": payload.get("resumen", ""),
            },
        )
        self._recent_events = self._recent_events[:15]

        for handler in self._handlers.get(event_name, []):
            try:
                handler(payload)
            except Exception:
                pass

    def recent(self):
        return list(self._recent_events)

    def total(self) -> int:
        return self._total_published


event_bus = InProcessEventBus()
