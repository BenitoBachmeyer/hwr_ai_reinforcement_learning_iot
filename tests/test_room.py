from room import Room

def test_initial_state():
    room = Room()

    assert room.snapshot() == {
        "/r/17": 0,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
    }

def test_correct_sequence_reaches_goal():
    room = Room()

    assert room.apply("POST", "/r/17") == 200
    assert room.apply("POST", "/r/42") == 200
    assert room.apply("POST", "/r/83") == 200

    assert room.snapshot() == {
        "/r/17": 1,
        "/r/42": 1,
        "/r/83": 1,
        "/r/96": 0,
    }

def test_lamp_requires_closed_blinds():
    room = Room()
    room.apply("POST", "/r/17")
    before = room.snapshot()

    assert room.apply("POST", "/r/83") == 409
    assert room.snapshot() == before

def test_power_off_disables_lamp_and_fan():
    room = Room()
    room.apply("POST", "/r/17")
    room.apply("POST", "/r/42")
    room.apply("POST", "/r/83")
    room.apply("POST", "/r/96")

    assert room.apply("DELETE", "/r/17") == 200
    assert room.snapshot() == {
        "/r/17": 0,
        "/r/42": 1,
        "/r/83": 0,
        "/r/96": 0
    }

def test_wrong_path_doesnt_change_state():
    room = Room()
    assert room.apply("POST", "/r/18") == 404
    assert room.snapshot() == {
        "/r/17": 0,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
    }

def test_wrong_method_doesnt_change_state():
    room = Room()
    assert room.apply("PUT", "/r/17") == 405
    assert room.snapshot() == {
        "/r/17": 0,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
    }

def test_changing_blinds_with_power_off_fails():
    room = Room()
    assert room.power == 0
    assert room.apply("POST", "/r/42") == 409

def test_opening_blinds_turns_out_lights():
    room = Room()
    assert room.apply("POST", "/r/17") == 200
    assert room.apply("POST", "/r/42") == 200
    assert room.apply("POST", "/r/83") == 200

    assert room.apply("DELETE", "/r/42") == 200
    assert room.snapshot() == {
        "/r/17": 1,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
    }

def test_turning_off_lamp_works():
    room = Room()
    assert room.apply("POST", "/r/17") == 200
    assert room.apply("POST", "/r/42") == 200
    assert room.apply("POST", "/r/83") == 200

    assert room.apply("DELETE", "/r/83") == 200

    assert room.snapshot() == {
        "/r/17": 1,
        "/r/42": 1,
        "/r/83": 0,
        "/r/96": 0
    }

def test_changing_fan_state_with_power_off_fails():
    room = Room()
    assert room.apply("POST", "/r/96") == 409

def test_turning_off_fan_works():
    room = Room()

    assert room.apply("POST", "/r/17") == 200
    assert room.apply("POST", "/r/42") == 200
    assert room.apply("POST", "/r/83") == 200
    assert room.apply("POST", "/r/96") == 200

    assert room.apply("DELETE", "/r/96") == 200

def test_reset():
    room = Room()

    room.apply("POST", "/r/17")
    room.apply("POST", "/r/42")
    room.apply("POST", "/r/83")
    room.apply("POST", "/r/96")

    room.reset()
    assert room.snapshot() == {
        "/r/17": 0,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
    }

def test_snapshot_cannot_modify_room():
    room = Room()
    snapshot = room.snapshot()

    snapshot["/r/17"] = 1

    assert room.snapshot()["/r/17"] == 0

def test_old_snapshot_stays_unchanged():
    room = Room()
    snapshot = room.snapshot()

    room.apply("POST", "/r/17")

    assert snapshot["/r/17"] == 0
    assert room.snapshot()["/r/17"] == 1

def test_turning_on_lamp_without_power_fails():
    room = Room()
    before = room.snapshot()

    assert room.apply("POST", "/r/83") == 409
    assert room.snapshot() == before

def test_repeated_power_on_preserves_other_devices():
    room = Room()
    room.apply("POST", "/r/17")
    room.apply("POST", "/r/42")
    room.apply("POST", "/r/83")
    room.apply("POST", "/r/96")
    before = room.snapshot()

    assert room.apply("POST", "/r/17") == 200
    assert room.snapshot() == before

def test_rooms_are_independent():
    room_a = Room()
    room_b = Room()
    before_b = room_b.snapshot()

    room_a.apply("POST", "/r/17")

    assert room_a.snapshot()["/r/17"] == 1
    assert room_b.snapshot() == before_b