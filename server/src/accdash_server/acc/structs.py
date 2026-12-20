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

# ACC_TRACK_GRIP_STATUS values of the graphics page `trackGripStatus` field
GRIP_STATUS = {0: "green", 1: "fast", 2: "optimum", 3: "greasy",
               4: "damp", 5: "wet", 6: "flooded"}

c_wchar15 = ctypes.c_wchar * 15


class SPageFileGraphicHead(ctypes.Structure):
    """Graphics page up to `trackGripStatus`, in ACC's field order (cross-checked against
    the community pyaccsharedmemory reader). `pack=4` reproduces ACC's padding."""
    _pack_ = 4
    _fields_ = [
        ("packetId", c_int),
        ("status", c_int),
        ("session", c_int),
        ("currentTime", c_wchar15),
        ("lastTime", c_wchar15),
        ("bestTime", c_wchar15),
        ("split", c_wchar15),
        ("completedLaps", c_int),
        ("position", c_int),
        ("iCurrentTime", c_int),
        ("iLastTime", c_int),
        ("iBestTime", c_int),
        ("sessionTimeLeft", c_float),
        ("distanceTraveled", c_float),
        ("isInPit", c_int),
        ("currentSectorIndex", c_int),
        ("lastSectorTime", c_int),
        ("numberOfLaps", c_int),
        ("tyreCompound", ctypes.c_wchar * 33),
        ("replayTimeMultiplier", c_float),
        ("normalizedCarPosition", c_float),
        ("activeCars", c_int),
        ("carCoordinates", c_float * 180),  # 60 cars x (x, y, z)
        ("carID", c_int * 60),
        ("playerCarID", c_int),
        ("penaltyTime", c_float),
        ("flag", c_int),
        ("penalty", c_int),
        ("idealLineOn", c_int),
        ("isInPitLane", c_int),
        ("surfaceGrip", c_float),  # always 0 in ACC; not used
        ("mandatoryPitDone", c_int),
        ("windSpeed", c_float),
        ("windDirection", c_float),
        ("isSetupMenuVisible", c_int),
        ("mainDisplayIndex", c_int),
        ("secondaryDisplayIndex", c_int),
        ("TC", c_int),
        ("TCCut", c_int),
        ("EngineMap", c_int),
        ("ABS", c_int),
        ("fuelXLap", c_float),
        ("rainLights", c_int),
        ("flashingLights", c_int),
        ("lightsStage", c_int),
        ("exhaustTemperature", c_float),
        ("wiperLV", c_int),
        ("driverStintTotalTimeLeft", c_int),
        ("driverStintTimeLeft", c_int),
        ("rainTyres", c_int),
        ("sessionIndex", c_int),
        ("usedFuel", c_float),
        ("deltaLapTime", c_wchar15),
        ("iDeltaLapTime", c_int),
        ("estimatedLapTime", c_wchar15),
        ("iEstimatedLapTime", c_int),
        ("isDeltaPositive", c_int),
        ("iSplit", c_int),
        ("isValidLap", c_int),
        ("fuelEstimatedLaps", c_float),
        ("trackStatus", ctypes.c_wchar * 33),
        ("missingMandatoryPits", c_int),
        ("clock", c_float),
        ("directionLightsLeft", c_int),
        ("directionLightsRight", c_int),
        ("globalYellow", c_int),
        ("globalYellow1", c_int),
        ("globalYellow2", c_int),
        ("globalYellow3", c_int),
        ("globalWhite", c_int),
        ("globalGreen", c_int),
        ("globalChequered", c_int),
        ("globalRed", c_int),
        ("mfdTyreSet", c_int),
        ("mfdFuelToAdd", c_float),
        ("mfdTyrePressureLF", c_float),
        ("mfdTyrePressureRF", c_float),
        ("mfdTyrePressureLR", c_float),
        ("mfdTyrePressureRR", c_float),
        ("trackGripStatus", c_int),
    ]
