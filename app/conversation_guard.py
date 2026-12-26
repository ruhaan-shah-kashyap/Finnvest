"""Prevent in-flight local Finny responses from recreating a cleared conversation.

Serializes short persistence operations within one server process. The local
launcher runs one worker. A multi-worker deployment needs a durable DB epoch.
No conversation text or account credentials are stored in this registry.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from threading import RLock

@dataclass(eq=False)
class Ticket:
    key: tuple
    cancelled: bool = False

class ConversationGuard:
    def __init__(self):
        self._lock = RLock()
        self._active = {}

    @contextmanager
    def turn(self, key):
        ticket = Ticket(key)
        with self._lock:
            self._active.setdefault(key, set()).add(ticket)
        try:
            yield ticket
        finally:
            with self._lock:
                active = self._active.get(key)
                if active is not None:
                    active.discard(ticket)
                    if not active:
                        self._active.pop(key, None)

    def persist(self, ticket, operation):
        with self._lock:
            if ticket.cancelled:
                return False
            operation()
            return True

    def clear(self, key, operation):
        with self._lock:
            # Cancel only if the deletion really succeeds.
            operation()
            for ticket in self._active.get(key, ()):
                ticket.cancelled = True

    def active_count(self):
        with self._lock:
            return sum(len(v) for v in self._active.values())

guard = ConversationGuard()
