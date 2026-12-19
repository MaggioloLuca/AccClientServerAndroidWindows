"""ctypes mirrors of ACC shared-memory pages (only the leading fields we use).

ACC uses the Assetto Corsa layout, packed to 4 bytes. Wheel order everywhere
is FL, FR, RL, RR. Pressures are PSI, temperatures are degrees Celsius.
Only a prefix of each page is declared; the mapping is larger.
"""
import ctypes
from ctypes import c_float, c_int

PHYSICS_MAP = "Local\\acpmf_physics"
GRAPHICS_MAP = "Local\\acpmf_graphics"

# Graphics page `status`
AC_OFF, AC_REPLAY, AC_LIVE, AC_PAUSE = 0, 1, 2, 3


class SPageFilePhysics(ctypes.Structure):
    _pack_ = 4
    _fields_ = [
        ("packetId", c_int),
        ("gas", c_float),
        ("brake", c_float),
        ("fuel", c_float),
        ("gear", c_int),
        ("rpms", c_int),
        ("steerAngle", c_float),
        ("speedKmh", c_float),
        ("velocity", c_float * 3),
        ("accG", c_float * 3),
        ("wheelSlip", c_float * 4),
        ("wheelLoad", c_float * 4),
        ("wheelsPressure", c_float * 4),
        ("wheelAngularSpeed", c_float * 4),
        ("tyreWear", c_float * 4),
        ("tyreDirtyLevel", c_float * 4),
        ("tyreCoreTemperature", c_float * 4),
        ("camberRAD", c_float * 4),
        ("suspensionTravel", c_float * 4),
        ("drs", c_float),
        ("tc", c_float),
        ("heading", c_float),
        ("pitch", c_float),
        ("roll", c_float),
        ("cgHeight", c_float),
        ("carDamage", c_float * 5),
        ("numberOfTyresOut", c_int),
        ("pitLimiterOn", c_int),
        ("abs", c_float),
        ("kersCharge", c_float),
        ("kersInput", c_float),
        ("autoShifterOn", c_int),
        ("rideHeight", c_float * 2),
        ("turboBoost", c_float),
        ("ballast", c_float),
        ("airDensity", c_float),
        ("airTemp", c_float),
        ("roadTemp", c_float),
    ]


# ACC_FLAG_TYPE values of the graphics page `flag` field
FLAGS = {0: "none", 1: "blue", 2: "yellow", 3: "black", 4: "white",
         5: "checkered", 6: "penalty", 7: "green", 8: "orange"}


class SPageFileGraphicHead(ctypes.Structure):
    """Graphics page up to `flag`. Bytes between `session` and `flag` are skipped
    (lap-time strings, positions, car coordinates...); flag sits at byte 1224."""
    _pack_ = 4
    _fields_ = [
        ("packetId", c_int),
        ("status", c_int),
        ("session", c_int),
        ("_skip", ctypes.c_byte * (1224 - 12)),
        ("flag", c_int),
    ]
