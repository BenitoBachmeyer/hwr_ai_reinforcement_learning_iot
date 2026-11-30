# Reinforcement Learning for IoT Interoperability

A university project inspired by *Reinforcement Learning for IoT Interoperability* by Kotstein and Decker (2019).

The project demonstrates how a Q-learning agent can learn to control a simulated room through a REST API. The agent discovers resources and supported actions, observes their states, and learns an action sequence that reaches a predefined goal.

## The Simulated Room

The room contains four devices:

| Resource | Device | Behavior |
|---|---|---|
| `/r/17` | Power | Turning power off also disables the lamp and fan. |
| `/r/42` | Blinds | Require power to move. Opening them also turns off the lamp. |
| `/r/83` | Lamp | Requires power and closed blinds to turn on. |
| `/r/96` | Fan | Requires power to turn on. |

All devices start at `0`. The target state is:

- Power on
- Blinds closed
- Lamp on
- Fan off

The shortest solution consists of three actions: **turn on power → close blinds → turn on the lamp**.

## How It Works

1. The Flask server exposes the room through a REST API.
2. The client discovers resources through links and supported actions through `OPTIONS`.
3. The agent selects actions using an epsilon-greedy Q-learning policy.
4. The observer checks the goal and assigns rewards: **+10 for reaching the goal**, otherwise **−1 per action**.
5. Training saves the Q-table and episode results for later replay.

A breadth-first search implementation provides an independent reference for the shortest solution. It does not share its solution with the learning agent.

This is a simplified demonstration of the paper’s approach. The room rules, resource paths, reward function, and goal are project-specific choices.

## Installation

Use Python 3.10 or newer.

```bash
git clone https://github.com/BenitoBachmeyer/hwr_ai_reinforcement_learning_iot.git
cd hwr_ai_reinforcement_learning_iot

python -m venv .venv
source .venv/bin/activate
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install numpy matplotlib
```

The additional command installs libraries used by the project that are not both explicitly listed in the current requirements file. The graphical demo also requires Tkinter.

## Running the Project

Start the server in one terminal:

```bash
python server.py
```

The API runs at `http://127.0.0.1:5000`.

In another terminal, activate the environment and run:

```bash
# Verify the complete HTTP interaction
python smoke_test.py

# Train the agent and save its policy
python train.py

# Replay the saved policy without exploration
python replay.py
```

Training defaults to 20 episodes with a maximum of 30 actions per episode and seed 42. It overwrites `saved_policy.json`.

The following tools work without a running server:

```bash
# Find the shortest solution directly in the simulator
python bfs_reference.py

# Open the step-by-step visualization
python demo.py

# Generate charts from the bundled synthetic CSV
python plot_results.py
```

The demo uses a built-in example by default. A compatible trace can be loaded with:

```bash
python demo.py path/to/trace.json
```

## REST API

| Endpoint | Methods | Purpose |
|---|---|---|
| `/` | GET | Discover resource links |
| `/r/<resource_id>` | GET | Read a device state |
| `/r/<resource_id>` | POST, DELETE | Activate or deactivate a device |
| `/r/<resource_id>` | OPTIONS | Discover supported methods |
| `/extra/<resource_id>` | GET, OPTIONS | Access optional constant resources |
| `/admin/reset` | POST | Reset the room |

Successful actions return `200`. Unmet prerequisites return `409`, unknown resources return `404`, and unsupported methods return `405`.

Set `EXTRA_RESOURCES_COUNT` in `server.py` to **0, 10, or 50** before starting the server. These additional resources are discoverable and read-only. They increase discovery and observation work without changing the room’s control actions.

## Results and Visualization

The committed `saved_policy.json` contains one training run:

| Metric | Result |
|---|---:|
| Training episodes | 20 |
| Successful episodes | 16 / 20 |
| Average length of the first five episodes | 26.2 actions |
| Average length of the last five episodes | 4.0 actions |
| Shortest successful episode | 3 actions |

These results illustrate learning in this room; they are not a multi-seed benchmark or a separate evaluation.

`plot_results.py` supports CSV files with these columns:

```text
agent,phase,seed,episode,success,steps
```

It generates training-success, episode-length, and baseline-comparison charts in `results/plots/`. Its default input is **synthetic example data**, not the saved training run. Training results are not automatically exported to this CSV format.

`demo.py` displays device states, actions, rewards, and goal status from a trace. It is an offline viewer and does not control the agent.

## Tests

Run the simulator and API tests:

```bash
python -m pytest
```

Run with coverage:

```bash
python -m pytest --cov=room --cov=server --cov-report=term-missing --cov-report=html
```

The API tests use Flask’s test client. The separate smoke test requires a running server.

## Main Files

| File | Responsibility |
|---|---|
| `room.py` | Device states and transition rules |
| `server.py` | REST API |
| `client.py` | Discovery, HTTP requests, and observations |
| `observer.py` | Goal checking and rewards |
| `policies.py` | Q-learning and random policies |
| `runner.py` | Episode execution |
| `train.py` / `replay.py` | Training and policy replay |
| `bfs_reference.py` | Shortest-path reference |
| `plot_results.py` / `demo.py` | Charts and trace visualization |
| `tests/` | Simulator and API tests |

## Limitations

- The simulator is deterministic and uses a fixed goal.
- The saved results cover one training seed; a separate evaluation against the random policy remains to be completed.
- Trace and plotting exports are not yet integrated into training.
- The Q-learning update currently does not explicitly suppress bootstrapping for terminal transitions.

## Contributors

- Benito Bachmeyer
- Samuel Naumann
- Samuel Szopa
- Damian Kern

## Reference

Kotstein & Decker (2019). *Reinforcement Learning for IoT Interoperability.*  
https://doi.org/10.1109/ICSA-C.2019.00010

## License

MIT — see [LICENSE](LICENSE).