from collections import defaultdict
from random import random
import numpy as np
from contracts import Action, StateKey

class Policy:
    def select_action(self, state: StateKey, available_actions: list[Action]) -> Action:
        raise NotImplementedError

    def update(
        self,
        state: StateKey,
        action: Action,
        reward: float,
        next_state: StateKey,
        next_available_actions: list[Action],
        terminated: bool
    ) -> None:
        pass


class RandomPolicy(Policy):
    def __init__(self, seed: int = 42):
        self.rng = np.random.RandomState(seed)

    def select_action(self, state: StateKey, available_actions: list[Action]) -> Action:
        if not available_actions:
            raise ValueError("No available actions")
        return self.rng.choice(available_actions)

class QLearningPolicy(Policy):
    def __init__(self, alpha: float = 0.1, gamma: float = 0.9, epsilon: float = 0.1, seed: int = 42):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.rng = np.random.RandomState(seed)
        self.q: defaultdict[tuple[StateKey, Action], float] = defaultdict(float)
    
    def select_action(self, state: StateKey, available_actions: list[Action]) -> Action:
        if not available_actions:
            raise ValueError("No available actions")
        
        if self.rng.random() < self.epsilon:
            return self.rng.choice(available_actions)
        else:
            q_values = [self.q[state, action] for action in available_actions]
            max_q_value = np.max(q_values)
            max_actions = [action for action, q in zip(available_actions, q_values) if q == max_q_value]
            return self.rng.choice(max_actions)
    
    def update(self, state: StateKey, action: Action, reward: float, next_state: StateKey, next_available_actions: list[Action], terminated: bool) -> None:
        best_next = (
            0.0
            if not next_available_actions
            else max(self.q[(next_state, a)] for a in next_available_actions)
        )
        old_q = self.q[(state, action)]
        target = reward + self.gamma * best_next
        self.q[(state, action)] = old_q + self.alpha * (target - old_q)