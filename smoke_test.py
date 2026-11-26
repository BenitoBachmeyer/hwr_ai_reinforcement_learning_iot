import sys

import requests

serverAddress = "127.0.0.1:5000"

def smoke_test() -> None:
    """
    1: reset room (POST /admin/reset)
    2: turn on power (POST /r/17)
    3: close blinds (POST /r/42)
    4: turn on lights (POST /r/83)
    5: validate all resource states with (GET resource)
    6: verify if end state is reached (Power: on, blinds: closed, light on, fan: off)
    """
    response = requests.post(
        f"http://{serverAddress}/admin/reset",
    timeout=5,
    )
    if response.status_code != 200:
        print("ERROR: reset failed")
        sys.exit(1)

    print("OK: reset succeeded")

    response = requests.post("http://" + serverAddress + "/r/17", timeout=5)
    if response.status_code != 200:
        print("ERROR: turning on power failed")
        sys.exit(1)

    response = requests.get("http://" + serverAddress + "/r/17", timeout=5)
    if response.status_code != 200:
        print("ERROR: turning on power failed")
        sys.exit(1)
    elif response.json()["value"] != 1:
        print("ERROR: turning on power failed")
        sys.exit(1)
    else:
        print("OK: power turned on")

    response = requests.post("http://" + serverAddress + "/r/42", timeout=5)
    if response.status_code != 200:
        print("ERROR: closing blinds failed")
        sys.exit(1)

    response = requests.get("http://" + serverAddress + "/r/42", timeout=5)
    if response.status_code != 200:
        print("ERROR: closing blinds failed")
        sys.exit(1)
    elif response.json()["value"] != 1:
        print("ERROR: closing blinds failed")
        sys.exit(1)
    else:
        print("OK: closed blinds")

    response = requests.post("http://" + serverAddress + "/r/83", timeout=5)
    if response.status_code != 200:
        print("ERROR: turning on lights failed")
        sys.exit(1)

    response = requests.get("http://" + serverAddress + "/r/83", timeout=5)
    if response.status_code != 200:
        print("ERROR: turning on lights failed")
        sys.exit(1)
    elif response.json()["value"] != 1:
        print("ERROR: turning on lights failed")
        sys.exit(1)
    else:
        print("OK: lights turned on")

    expected_state = {
        "/r/17": 1,
        "/r/42": 1,
        "/r/83": 1,
        "/r/96": 0,
    }

    for path, expected_value in expected_state.items():
        response = requests.get(
            f"http://{serverAddress}{path}",
        timeout=5,
        )

        if response.status_code != 200:
            print(
                f"ERROR: reading {path}: "
                f"expected HTTP 200, got {response.status_code}"
            )
            sys.exit(1)

        actual_value = response.json().get("value")

        if actual_value != expected_value:
            print(
                f"ERROR: reading {path}: "
                f"expected {expected_value}, got {actual_value}"
            )
            sys.exit(1)

    print("OK: target state reached")
    print("Smoke test successful")


if __name__ == "__main__":
    try:
        smoke_test()
    except requests.exceptions.Timeout:
        print("ERROR: request timed out")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print(
            f"ERROR: cannot connect to {serverAddress}."
            "Check whether the server is running."
        )
        sys.exit(1)