from contracts import StateKey


class Observer:
    def __init__(self, target: StateKey):
        self.target = target
        self._target_map = dict(target)
        
    def check_for_done(self, state: StateKey) -> bool:
        state_map = dict(state)
        for path, expected_value in self._target_map.items():
            if state_map.get(path) != expected_value:
                return False
        return True

    def assess(self, state: StateKey) -> tuple[float, bool]:
        done = self.check_for_done(state)
        reward = 10.0 if done else -1.0
        return reward, done