"""
Resource paths:
    /r/17 = power
    /r/42 = blinds
    /r/83 = lamp
    /r/96 = fan
"""

class Room:
    def __init__(self):
        self.power = 0
        self.blinds_closed = 0
        self.lamp = 0
        self.fan = 0

    def reset(self) -> None:
        """reset all device states to the default state"""
        self.power = 0
        self.blinds_closed = 0
        self.lamp = 0
        self.fan = 0

    def snapshot(self) -> dict[str, int]:
        """return an independent dict of the current state of the room"""
        return {
            "/r/17": self.power,
            "/r/42": self.blinds_closed,
            "/r/83": self.lamp,
            "/r/96": self.fan
        }

    def apply(self, method: str, path: str) -> int:
        """does a device interaction
           returns:
            200: action accepted
            404: unknown ressource
            405: unsupported method
            409: requirements not accepted
           if requirements are not accepted, state is not changed of the room
        """
        if path not in ("/r/17", "/r/42", "/r/83", "/r/96"):
            return 404

        if method not in ("POST", "DELETE"):
            return 405

        if path == "/r/17":
            if method == "POST":
                self.power = 1
            else:
                self.power = 0
                self.lamp = 0
                self.fan = 0

        elif path == "/r/42":
            if self.power != 1:
                return 409

            if method == "POST":
                self.blinds_closed = 1
            else:
                self.blinds_closed = 0
                self.lamp = 0

        elif path == "/r/83":
            if method == "POST":
                if self.power != 1 or self.blinds_closed != 1:
                    return 409
                self.lamp = 1
            else:
                self.lamp = 0

        elif path == "/r/96":
            if method == "POST":
                if self.power != 1:
                    return 409
                self.fan = 1
            else:
                self.fan = 0

        return 200