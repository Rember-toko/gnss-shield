"""Bounded queues with no evaluator identity or labels available to admission."""
from dataclasses import dataclass
import numpy as np
from .security import parse


@dataclass
class Pending:
    observation: object
    token: int
    score: float


class Scheduler:
    def __init__(self, policy, capacity, budget, deadline):
        self.policy, self.capacity, self.budget, self.deadline = policy, capacity, budget, deadline
        self.pending = []
        self.history = 0.
        self.max_depth = 0
        self.work = 0
        self.offered_this_slot = 0

    def offer(self, observation, token):
        try:
            parse(observation.raw)
        except ValueError as exc:
            return [(token, str(exc))]
        self.offered_this_slot += 1
        if self.policy == 'conventional' and self.offered_this_slot > self.capacity:
            return [(token, 'INGRESS_LIMIT')]
        if self.policy != 'candidate':
            if len(self.pending) == self.capacity:
                return [(token, 'QUEUE_OVERFLOW')]
            self.pending.append(Pending(observation, token, 0.))
            self.max_depth = max(self.max_depth, len(self.pending))
            return []
        sigma = observation.carrier_sigma_hz
        measured = observation.carrier_hz
        if measured is None or sigma is None or not np.isfinite(measured) or not np.isfinite(sigma) or sigma <= 0:
            score = 2.  # Missing evidence is uncertain, not an automatic denial.
        else:
            score = abs(measured - observation.expected_carrier_hz) / np.hypot(sigma, 12.)
        # Aggregate channel-consistency history, not a trusted sender reputation.
        self.history = .95 * self.history + .05 * min(score, 20)
        priority = score + .1 * self.history
        self.work += 1
        item = Pending(observation, token, priority)
        if len(self.pending) < self.capacity:
            self.pending.append(item)
            self.max_depth = max(self.max_depth, len(self.pending))
            return []
        if self.policy == 'candidate':
            worst = max(range(len(self.pending)), key=lambda j: self.pending[j].score)
            # Keep one oldest uncertain item as a recovery lane under overload.
            oldest = min(range(len(self.pending)), key=lambda j: self.pending[j].observation.arrival_s)
            if worst != oldest and self.pending[worst].score > item.score:
                removed = self.pending[worst]
                self.pending[worst] = item
                return [(removed.token, 'ADMISSION_REPLACED')]
        return [(token, 'QUEUE_OVERFLOW')]

    def take(self, now):
        self.offered_this_slot = 0
        expired = [(x.token, 'DEADLINE_EXPIRED') for x in self.pending
                   if now - x.observation.arrival_s > self.deadline]
        self.pending = [x for x in self.pending if now - x.observation.arrival_s <= self.deadline]
        selected = []
        for step in range(min(self.budget, len(self.pending))):
            if self.policy != 'candidate' or step == 0:
                index = min(range(len(self.pending)), key=lambda j: self.pending[j].observation.arrival_s)
            else:
                # Aging avoids permanent exclusion for noisy but decodable frames.
                index = min(range(len(self.pending)), key=lambda j:
                            self.pending[j].score - (now - self.pending[j].observation.arrival_s) * 1.5)
            selected.append(self.pending.pop(index))
        return selected, expired
