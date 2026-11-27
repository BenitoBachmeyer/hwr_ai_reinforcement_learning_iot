import json
from contracts import Action, ActionResult, StateKey
from client import RestClient
from observer import Observer
from policies import Policy, RandomPolicy, QLearningPolicy


class Runner:
    def __init__(
        self,
        client: RestClient,
        observer: Observer,
        policy: Policy,
        max_steps: int = 30,
    ):
        self.client = client
        self.observer = observer
        self.policy = policy
        self.max_steps = max_steps

    def run_action(self, action: Action) -> ActionResult:
        result = self.client.execute(action)
        if isinstance(result, int):
            return ActionResult(status_code=result)
        return result
    
    def get_available_actions(self) -> list[Action]:
        return self.client.discover_actions()

    def get_state(self) -> StateKey:
        return self.client.observe()

    def run_episode(
        self,
        episode: int = 0,
        seed: int = 0,
        training: bool = True,
    ) -> tuple[StateKey, float, bool, list[dict]]:
        self.client.reset()
        state = self.get_state()
        actions = self.get_available_actions()

        total_reward = 0.0
        terminated = False
        transitions: list[dict] = []

        for step in range(1, self.max_steps + 1):
            action = self.policy.select_action(state, actions)
            result = self.run_action(action)

            if result.status_code >= 500:
                raise RuntimeError(f"server error: {result.status_code}")

            next_state = self.get_state()
            reward, terminated = self.observer.assess(next_state)
            truncated = (not terminated) and (step >= self.max_steps)
            total_reward += reward

            if training:
                self.policy.update(
                    state=state,
                    action=action,
                    reward=reward,
                    next_state=next_state,
                    next_available_actions=actions,
                    terminated=terminated,
                )

            transitions.append({
                "seed": seed,
                "episode": episode,
                "step": step,
                "state": json.dumps(state),
                "action_method": action.method,
                "action_path": action.path,
                "status_code": result.status_code,
                "reward": reward,
                "next_state": json.dumps(next_state),
                "terminated": terminated,
                "truncated": truncated,
            })

            state = next_state
            if terminated or truncated:
                break

        return state, total_reward, terminated, transitions