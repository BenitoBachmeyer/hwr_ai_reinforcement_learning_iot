"""Replay recorded room transitions without a server or learning agent.

Run: python demo.py
Optional trace: python demo.py path/to/trace.json

JSON format:
{
  "name": "Example run",
  "steps": [
    {"action": null, "state": {"/r/17": 0, "/r/42": 0,
      "/r/83": 0, "/r/96": 0}, "reward": null, "goal_reached": false},
    {"action": {"method": "POST", "path": "/r/17"},
     "state": {"/r/17": 1, "/r/42": 0, "/r/83": 0, "/r/96": 0},
     "reward": -1, "goal_reached": false}
  ]
}

The first entry represents the initial state. Each following entry contains
an action and its resulting state, reward, and recorded goal status.
The viewer displays these values; it does not execute actions or calculate rewards.
"""

import json
import math
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


DEVICES = {
    "/r/17": ("Power", "OFF", "ON"),
    "/r/42": ("Blinds", "OPEN", "CLOSED"),
    "/r/83": ("Lamp", "OFF", "ON"),
    "/r/96": ("Fan", "OFF", "ON"),
}

DEMO_TRACE = {
    "name": "Synthetic example: prepare the room for reading",
    "steps": [
        {"action": None, "state": {"/r/17": 0, "/r/42": 0, "/r/83": 0, "/r/96": 0},
         "reward": None, "goal_reached": False},
        {"action": {"method": "POST", "path": "/r/17"},
         "state": {"/r/17": 1, "/r/42": 0, "/r/83": 0, "/r/96": 0},
         "reward": -1, "goal_reached": False},
        {"action": {"method": "POST", "path": "/r/42"},
         "state": {"/r/17": 1, "/r/42": 1, "/r/83": 0, "/r/96": 0},
         "reward": -1, "goal_reached": False},
        {"action": {"method": "POST", "path": "/r/83"},
         "state": {"/r/17": 1, "/r/42": 1, "/r/83": 1, "/r/96": 0},
         "reward": 10, "goal_reached": True},
    ],
}


def validate_trace(trace):
    """Validate the replay format without imposing simulator transition rules."""
    if not isinstance(trace, dict):
        raise ValueError("The trace must be a JSON object.")
    if not isinstance(trace.get("name"), str) or not trace["name"].strip():
        raise ValueError("The trace needs a non-empty name.")
    steps = trace.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("The trace needs at least one step.")

    for index, step in enumerate(steps):
        prefix = f"Step {index}: "
        if not isinstance(step, dict):
            raise ValueError(prefix + "expected an object.")
        if not {"action", "state", "reward", "goal_reached"} <= step.keys():
            raise ValueError(prefix + "missing required fields.")
        state = step["state"]
        if not isinstance(state, dict):
            raise ValueError(prefix + "state must be an object.")
        for path in DEVICES:
            if type(state.get(path)) is not int or state[path] not in (0, 1):
                raise ValueError(prefix + f"{path} must have integer value 0 or 1.")
        if type(step["goal_reached"]) is not bool:
            raise ValueError(prefix + "goal_reached must be true or false.")

        if index == 0:
            if step["action"] is not None or step["reward"] is not None:
                raise ValueError(prefix + "initial action and reward must be null.")
        else:
            action = step["action"]
            if not isinstance(action, dict):
                raise ValueError(prefix + "action must be an object.")
            if action.get("method") not in ("POST", "DELETE"):
                raise ValueError(prefix + "action method must be POST or DELETE.")
            if not isinstance(action.get("path"), str) or not action["path"].startswith("/"):
                raise ValueError(prefix + "action needs a resource path starting with '/'.")
            reward = step["reward"]
            if type(reward) not in (int, float):
                raise ValueError(prefix + "reward must be a finite number.")
            try:
                finite = math.isfinite(reward)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError(prefix + "reward must be a finite number.")
    return trace


def load_trace(path):
    """Read and validate a UTF-8 JSON trace."""
    with Path(path).open(encoding="utf-8") as stream:
        return validate_trace(json.load(stream))


class TraceViewer:
    """Display a trace one transition at a time using Tkinter."""

    def __init__(self, root, trace):
        self.root = root
        self.trace = validate_trace(trace)
        self.index = 0
        root.title("IoT Room - Trace Replay")
        root.geometry("880x650")
        root.minsize(720, 560)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        frame = ttk.Frame(root, padding=20)
        frame.grid(sticky="nsew")
        for column in range(4):
            frame.columnconfigure(column, weight=1)
        frame.rowconfigure(7, weight=1)

        ttk.Label(frame, text="IoT Room Replay", font=("Arial", 22, "bold")).grid(
            row=0, column=0, columnspan=4, sticky="w")
        self.name_label = ttk.Label(frame, wraplength=660)
        self.name_label.grid(row=1, column=0, columnspan=4, sticky="w", pady=(5, 16))

        self.device_labels = {}
        for column, (path, (name, _, _)) in enumerate(DEVICES.items()):
            card = ttk.LabelFrame(frame, text=name, padding=12)
            card.grid(row=2, column=column, sticky="nsew", padx=4)
            label = ttk.Label(card, font=("Arial", 17, "bold"))
            label.pack(pady=8)
            ttk.Label(card, text=path).pack()
            self.device_labels[path] = label

        self.progress_label = ttk.Label(frame, font=("Arial", 12, "bold"))
        self.progress_label.grid(row=3, column=0, columnspan=4, sticky="w", pady=(18, 6))
        self.action_label = ttk.Label(frame)
        self.action_label.grid(row=4, column=0, columnspan=4, sticky="w")
        self.reward_label = ttk.Label(frame)
        self.reward_label.grid(row=5, column=0, columnspan=2, sticky="w", pady=8)
        self.goal_label = ttk.Label(frame, font=("Arial", 11, "bold"))
        self.goal_label.grid(row=5, column=2, columnspan=2, sticky="w")

        controls = ttk.Frame(frame)
        controls.grid(row=6, column=0, columnspan=4, sticky="w", pady=8)
        ttk.Button(controls, text="Restart", command=self.restart).pack(side="left", padx=3)
        self.previous_button = ttk.Button(controls, text="Previous", command=lambda: self.move(-1))
        self.previous_button.pack(side="left", padx=3)
        self.next_button = ttk.Button(controls, text="Next step", command=lambda: self.move(1))
        self.next_button.pack(side="left", padx=3)
        ttk.Button(controls, text="Load JSON", command=self.open_trace).pack(side="left", padx=3)
        ttk.Button(controls, text="Export example", command=self.export_example).pack(side="left", padx=3)

        self.details = tk.Text(frame, height=10, wrap="word", font=("Courier", 10))
        self.details.grid(row=7, column=0, columnspan=4, sticky="nsew", pady=8)
        ttk.Label(frame, text="Recorded data only - no server or agent connection.").grid(
            row=8, column=0, columnspan=4, sticky="w")
        self.render()

    def render(self):
        """Update all widgets from the currently selected recorded step."""
        step = self.trace["steps"][self.index]
        last = len(self.trace["steps"]) - 1
        self.name_label.config(text=self.trace["name"])
        for path, (_, off_text, on_text) in DEVICES.items():
            value = step["state"][path]
            self.device_labels[path].config(
                text=on_text if value else off_text,
                foreground="#167044" if value else "#555555")
        suffix = " - End of trace" if self.index == last else ""
        self.progress_label.config(text=f"Step {self.index} of {last}{suffix}")
        action = step["action"]
        action_text = f"{action['method']} {action['path']}" if action else "None (initial state)"
        self.action_label.config(text=f"Latest request: {action_text}")
        reward = "N/A" if step["reward"] is None else f"{step['reward']:+g}"
        self.reward_label.config(text=f"Reward: {reward}")
        self.goal_label.config(
            text="Goal: REACHED" if step["goal_reached"] else "Goal: NOT REACHED",
            foreground="#167044" if step["goal_reached"] else "#8a4b08")
        self.previous_button.config(state="normal" if self.index > 0 else "disabled")
        self.next_button.config(state="normal" if self.index < last else "disabled")
        self.details.config(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", json.dumps(step, indent=2))
        self.details.config(state="disabled")

    def move(self, offset):
        """Move within the trace without passing either boundary."""
        self.index = max(0, min(self.index + offset, len(self.trace["steps"]) - 1))
        self.render()

    def restart(self):
        """Restart playback without changing the recorded data."""
        self.index = 0
        self.render()

    def open_trace(self):
        path = filedialog.askopenfilename(filetypes=[("JSON traces", "*.json")])
        if not path:
            return
        try:
            trace = load_trace(path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Cannot load trace", str(error))
            return
        self.trace = trace
        self.restart()

    def export_example(self):
        """Export the built-in fixture as a template for recorded traces."""
        path = filedialog.asksaveasfilename(
            defaultextension=".json", initialfile="demo_trace.json",
            filetypes=[("JSON traces", "*.json")])
        if not path:
            return
        try:
            Path(path).write_text(json.dumps(DEMO_TRACE, indent=2) + "\n", encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Cannot export example", str(error))
            return
        messagebox.showinfo("Example exported", f"Saved example to:\n{path}")


def main():
    if len(sys.argv) > 2:
        print("Usage: python demo.py [trace.json]", file=sys.stderr)
        return 1
    try:
        trace = load_trace(sys.argv[1]) if len(sys.argv) == 2 else DEMO_TRACE
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"ERROR: Cannot open the desktop window: {error}", file=sys.stderr)
        return 1
    TraceViewer(root, trace)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
