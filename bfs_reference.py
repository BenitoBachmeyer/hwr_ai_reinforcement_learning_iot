from room import Room
from collections import deque
from copy import deepcopy

possible_actions = [
    ("POST", "/r/17"),
    ("DELETE", "/r/17"),
    ("POST", "/r/42"),
    ("DELETE", "/r/42"),
    ("POST", "/r/83"),
    ("DELETE", "/r/83"),
    ("POST", "/r/96"),
    ("DELETE", "/r/96"),
]

goal = {
    "/r/17": 1,
    "/r/42": 1,
    "/r/83": 1,
    "/r/96": 0,
}

def state_key(room):
    return tuple(sorted(room.snapshot().items()))

room_instance = Room()

queue = deque([
    (room_instance, [], [room_instance.snapshot()]),
])

visited = {state_key(room_instance)}

while queue:
    current_room, current_actions, current_states = queue.popleft()

    if current_room.snapshot() == goal:
        print("Goal reached")
        print("actions:", current_actions)
        print("count: ", len(current_actions))
        break

    for method, path in possible_actions:
        next_room = deepcopy(current_room)
        status = next_room.apply(method, path)

        if status != 200:
            continue

        key = state_key(next_room)

        if key in visited:
            continue

        visited.add(key)

        next_actions = current_actions + [(method, path)]
        next_states = current_states + [next_room.snapshot()]

        queue.append((next_room, next_actions, next_states))