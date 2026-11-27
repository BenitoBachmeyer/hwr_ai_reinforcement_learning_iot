from collections import deque
from contracts import Action, ActionResult, StateKey
import requests


class RestClient:
    def __init__(self, base_url: str = "http://127.0.0.1:5000", timeout: float = 2.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.counters = {
            "discovery": 0,
            "observation": 0,
            "control": 0,
            "reset": 0,
        }
        self._resource_paths: list[str] = []

    def discover(self) -> list[str]:
        visited: set[str] = set()
        queue: deque[str] = deque(["/"])
        resources: list[str] = []

        while queue:
            path = queue.popleft()
            if path in visited:
                continue
            visited.add(path)

            resp = self.session.get(f"{self.base_url}{path}", timeout=self.timeout)
            self.counters["discovery"] += 1
            resp.raise_for_status()
            data = resp.json()

            if "value" in data:
                resources.append(path)

            for link in data.get("links", []):
                href = link.get("href")
                if href and href not in visited:
                    queue.append(href)

        self._resource_paths = sorted(resources)
        return list(self._resource_paths)

    def discover_actions(self) -> list[Action]:
        if not self._resource_paths:
            self.discover()

        actions: list[Action] = []
        for path in self._resource_paths:
            resp = self.session.options(f"{self.base_url}{path}", timeout=self.timeout)
            self.counters["discovery"] += 1
            resp.raise_for_status()

            allow_header = resp.headers.get("Allow", "")
            allowed_methods = {m.strip().upper() for m in allow_header.split(",") if m.strip()}

            for method in ("POST", "DELETE"):
                if method in allowed_methods:
                    actions.append(Action(method=method, path=path))

        return sorted(actions)

    def observe(self) -> StateKey:
        if not self._resource_paths:
            self.discover()

        items: list[tuple[str, int]] = []
        for path in self._resource_paths:
            resp = self.session.get(f"{self.base_url}{path}", timeout=self.timeout)
            self.counters["observation"] += 1
            resp.raise_for_status()
            data = resp.json()
            items.append((path, int(data["value"])))

        return tuple(sorted(items))

    def execute(self, action: Action) -> ActionResult:
        resp = self.session.request(
            method=action.method,
            url=f"{self.base_url}{action.path}",
            timeout=self.timeout,
        )
        self.counters["control"] += 1
        if resp.status_code >= 500:
            resp.raise_for_status()
        return ActionResult(status_code=resp.status_code)

    def reset(self) -> None:
        resp = self.session.post(f"{self.base_url}/admin/reset", timeout=self.timeout)
        self.counters["reset"] += 1
        resp.raise_for_status()