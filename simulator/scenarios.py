"""Ready-made scenarios: operator actions and faults on a timeline.

Each event is (time_s, description, function(inputs, plant)).
"""


def _press(name):
    def f(i, p):
        setattr(i, name, True)
    return f


def _release(name):
    def f(i, p):
        setattr(i, name, False)
    return f


def _set(target, name, value):
    def f(i, p):
        setattr(i if target == "i" else p, name, value)
    return f


SCENARIOS = {
    "normal": {
        "description": "START, 6 bottles fill the case, operator acknowledges, 2 more bottles, then STOP.",
        "duration": 120.0,
        "events": [
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
            (75.0, "Operator took the case", _press("BTN_CASE_ACK")), (75.2, "", _release("BTN_CASE_ACK")),
            (100.0, "STOP (stops at the end of the cycle)", _set("i", "BTN_STOP", False)),
            (100.3, "", _set("i", "BTN_STOP", True)),
        ],
    },
    "estop": {
        "description": "E-stop pressed while filling, released, then RESET and START resume the cycle.",
        "duration": 40.0,
        "events": [
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
            (6.0, "E-STOP pressed", _set("i", "ESTOP_OK", False)),
            (10.0, "E-stop released", _set("i", "ESTOP_OK", True)),
            (11.0, "RESET", _press("BTN_RESET")), (11.2, "", _release("BTN_RESET")),
            (12.0, "START", _press("BTN_START")), (12.2, "", _release("BTN_START")),
        ],
    },
    "capper_jam": {
        "description": "The capping cylinder loses air and doesn't move: cylinder alarm after 2 s.",
        "duration": 30.0,
        "events": [
            (0.5, "Cylinder jammed", _set("p", "cylinder_jammed", True)),
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
            (20.0, "Maintenance: cylinder fixed", _set("p", "cylinder_jammed", False)),
            (22.0, "RESET", _press("BTN_RESET")), (22.2, "", _release("BTN_RESET")),
        ],
    },
    "level_sensor": {
        "description": "Broken level sensor: the bottle never reads full, fill timeout alarm after 8 s.",
        "duration": 25.0,
        "events": [
            (0.5, "Level sensor broke", _set("p", "level_sensor_broken", True)),
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
        ],
    },
    "belt_jam": {
        "description": "The belt jams mechanically after filling: the bottle never reaches the outfeed.",
        "duration": 25.0,
        "events": [
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
            (7.5, "Belt jammed", _set("p", "belt_jammed", True)),
        ],
    },
    "tank_empty": {
        "description": "Only 1.5 bottles of liquid in the tank: it runs dry on the second bottle.",
        "duration": 30.0,
        "events": [
            (0.0, "Tank nearly empty", _set("p", "tank_litres", 1.5)),
            (1.0, "START", _press("BTN_START")), (1.2, "", _release("BTN_START")),
        ],
    },
    "manual": {
        "description": "Maintenance: conveyor, valve and capper driven by hand; interlocks are tested.",
        "duration": 12.0,
        "events": [
            (0.0, "Switched to MANUAL", _set("i", "SEL_AUTO", False)),
            (0.5, "Conveyor button held", _set("i", "MAN_CONVEYOR", True)),
            (3.1, "Conveyor released", _set("i", "MAN_CONVEYOR", False)),
            (3.5, "Valve button held", _set("i", "MAN_VALVE", True)),
            (5.0, "Valve released", _set("i", "MAN_VALVE", False)),
            (5.5, "Capper button held", _set("i", "MAN_CAPPER", True)),
            (6.0, "Try the conveyor with the capper down (must not run)", _set("i", "MAN_CONVEYOR", True)),
            (8.0, "Buttons released", _set("i", "MAN_CAPPER", False)),
            (8.1, "", _set("i", "MAN_CONVEYOR", False)),
        ],
    },
}
