"""Keyed slot schedule and bounded reacquisition, not an identity proof."""
import hmac
from .security import demo_key

SLOT_S = .5
CHANNEL_SPACING_HZ = 4000.


def channel(context, slot, count=8, enabled=True):
    if not enabled:
        return 0
    digest = hmac.digest(demo_key(context, 0, purpose='hop'), str(max(0, slot)).encode(), 'sha256')
    return int.from_bytes(digest[:4], 'big') % count


def frequency(index, count):
    return (index - (count - 1) / 2) * CHANNEL_SPACING_HZ


class HopClock:
    """Search at most three neighboring slot hypotheses after link loss.

    A clock correction is committed only on an authenticated fresh frame, never
    on preamble correlation alone. Provisioned bootstrap uncertainty is ±8 slots.
    """
    def __init__(self, offset=0):
        self.offset = offset
        self.misses = 0
        self.scan = 0

    def hypotheses(self, slot):
        if self.misses < 2:
            return [slot + self.offset]
        offsets = list(range(-8, 9))
        selected = [slot + offsets[(self.scan + j) % len(offsets)] for j in range(3)]
        self.scan = (self.scan + 3) % len(offsets)
        return selected

    def finish(self, slot, authenticated_hypothesis=None):
        if authenticated_hypothesis is not None:
            self.offset = authenticated_hypothesis - slot
            self.misses = 0
        else:
            self.misses += 1
        return 'LOCKED' if self.misses == 0 else 'ACQUIRING' if self.misses <= 4 else 'LINK_UNAVAILABLE'
