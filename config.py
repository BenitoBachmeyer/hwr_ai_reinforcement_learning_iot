from zipfile import Path


base_url: str = "http://127.0.0.1:5000"
num_episodes: int = 20
max_steps: int = 30
num_eval_episodes: int = 20
alpha: float = 0.2
gamma: float = 0.95
epsilon_start: float = 1.0
epsilon_end: float = 0.05
seed: int = 42
output_path: str | Path = "saved_policy.json"

GOAL_STATE = (
    ("/r/17", 1),
    ("/r/42", 1),
    ("/r/83", 1),
    ("/r/96", 0),
)