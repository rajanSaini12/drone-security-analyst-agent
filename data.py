from dataclasses import dataclass

@dataclass
class Frame:
    frame_id: int
    timestamp: str   # HH:MM
    location: str
    description: str

@dataclass
class Telemetry:
    timestamp: str
    location: str
    altitude_m: float
    speed_mps: float
    battery_pct: int

def simulated_frames():
    return [
        Frame(1, "00:01", "main_gate", "person loitering near the main gate"),
        Frame(2, "00:05", "main_gate", "person loitering near the main gate, looking around"),
        Frame(3, "07:30", "garage", "blue Ford F150 entering garage"),
        Frame(4, "12:00", "garage", "blue Ford F150 parked at garage"),
        Frame(5, "12:10", "perimeter_fence", "dog walking along perimeter fence"),
        Frame(6, "18:45", "main_gate", "delivery van stopped at main gate"),
        Frame(7, "22:15", "backyard", "unknown person carrying a backpack near backyard"),
        Frame(8, "23:50", "main_gate", "blue Ford F150 leaving through main gate"),
    ]

def simulated_telemetry():
    return [
        Telemetry("00:01", "main_gate", 25.0, 0.0, 98),
        Telemetry("00:05", "main_gate", 25.0, 0.0, 96),
        Telemetry("07:30", "garage", 20.0, 1.5, 90),
        Telemetry("12:00", "garage", 18.0, 0.0, 75),
        Telemetry("12:10", "perimeter_fence", 22.0, 2.0, 72),
        Telemetry("18:45", "main_gate", 25.0, 0.5, 55),
        Telemetry("22:15", "backyard", 15.0, 1.0, 40),
        Telemetry("23:50", "main_gate", 25.0, 1.2, 32),
    ]
