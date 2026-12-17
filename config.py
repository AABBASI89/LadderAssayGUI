# config.py

import json
import re
from pathlib import Path

# ==========================================================
# Camera Settings
# ==========================================================

CAMERA_FPS = 150

# acA1920-155um full sensor size (used for metadata / empty-buffer
# fallback; recordings use the real frame size)
CAMERA_WIDTH = 1936
CAMERA_HEIGHT = 1216

NUM_CAMERAS = 2

# Default frame rate / exposure for a first run; both can be changed in
# the GUI and are then saved. Exposure must be shorter than one frame
# period, so it is clamped to 90% of it (6000 us at 150 fps).
# These defaults are rewritten with the values in use whenever they are
# changed in the GUI.
DEFAULT_CAMERA1_EXPOSURE_US = 7500
DEFAULT_CAMERA2_EXPOSURE_US = 7500

# Per-camera exposure limits shown in the GUI (microseconds)
EXPOSURE_MIN_US = 50
EXPOSURE_MAX_US = 7500

# Frame-rate limits shown in the GUI (sensor maximum is 155 fps)
FPS_MIN = 10
FPS_MAX = 150

# Exposure is also limited to 90% of the frame period, so 7500 us needs
# a frame rate of 120 fps or less.
def max_exposure_us(fps):

    return max(
        EXPOSURE_MIN_US,
        min(EXPOSURE_MAX_US, int(0.9 * 1e6 / fps))
    )

# Driver-side buffers per camera (OneByOne grabbing)
CAMERA_MAX_BUFFERS = 300

# ==========================================================
# Buffer Settings
# ==========================================================

PRETRIGGER_SECONDS = 1

PRETRIGGER_FRAMES = int(
    CAMERA_FPS * PRETRIGGER_SECONDS
)

# Cameras keep recording this long after the stop signal (beam broken)
POSTTRIGGER_SECONDS = 1

# If the mouse breaks the first beam and the other beam is not broken
# within this many seconds, the trial is abandoned and recording stops
CROSSING_TIMEOUT_SECONDS = 20

# ==========================================================
# Recording Settings
# ==========================================================

# "RAW" = uncompressed, lossless AVI (about 2.3 MB per mono frame, i.e.
# ~350 MB/s per camera at 150 fps). Any 4-character OpenCV fourcc such
# as "MJPG" also works and gives much smaller (lossy) files.
VIDEO_CODEC = "RAW"

VIDEO_EXTENSION = ".avi"

# ==========================================================
# Arduino Settings
# ==========================================================

ARDUINO_PORT = "COM4"

# Beam emitters
EMITTER_START_PIN = 4   # D4
EMITTER_STOP_PIN  = 3   # D3

# Beam sensors
SENSOR_START_PIN = 0    # A0
SENSOR_STOP_PIN  = 1    # A1

# Beam detection thresholds
#
# The receivers read ~5 V with the emitters on and the beam clear, and
# drop (to ~1 V with the emitters off / beam fully blocked) when the
# beam is broken. A beam counts as broken when its voltage falls BELOW
# the threshold. These are the startup values: both can be changed
# while the program runs from the main window.
BEAM_BROKEN_WHEN_HIGH = False

# Measured with the 1 MOhm load resistors on the breadboard
# (beam clear / blocked): A0 2.50 V / 0.38 V, A1 1.66 V / 0.61 V.
# Each threshold is halfway between its clear and blocked levels.
START_THRESHOLD = 1.4   # beam 1 (A0)
STOP_THRESHOLD  = 1.1   # beam 2 (A1)

# Limits of the threshold boxes in the main window
THRESHOLD_MIN = 0.5
THRESHOLD_MAX = 4.5
THRESHOLD_STEP = 0.1

# Once broken, the voltage must move this far back past the threshold
# before the beam can count as clear (prevents noise chatter).
# Clear level = threshold + hysteresis, so it must stay below the
# lowest clear voltage (A1 reads ~1.5 V when the other beam is blocked).
BEAM_HYSTERESIS = 0.2

# ...and it must stay clear this long. The flicker while the beam is
# blocked would otherwise look like repeated clear/broken edges.
BEAM_CLEAR_HOLD_SECONDS = 0.05


def is_broken(voltage, threshold):
    """Plain threshold test used for display (no hysteresis)."""

    if BEAM_BROKEN_WHEN_HIGH:
        return voltage > threshold

    return voltage < threshold

# Minimum time between two triggers from the same beam
DEBOUNCE_SECONDS = 0.1

# Polling interval
SENSOR_POLL_SECONDS = 0.005

# ==========================================================
# Crossing Settings
# ==========================================================

# Full crossings (start beam != stop beam) needed in each direction.
# The session ends when both directions have reached this number.
# Half crossings (same beam starts and stops a trial) are logged but
# never counted.
FULL_CROSSINGS_PER_DIRECTION = 20

# ==========================================================
# Plot Settings
# ==========================================================

# Samples kept per trace, and the width of the scrolling window.
# At the ~200 Hz poll rate, 2000 samples is about 10 s.
PLOT_HISTORY = 2000

PLOT_SECONDS = 10

# Top of the voltage axis (the beam signals currently span ~0-3 V)
PLOT_Y_MAX = 3.5

PLOT_REFRESH_MS = 50

# ==========================================================
# Session Settings
# ==========================================================

ROOT_FOLDER = Path.cwd()

# Settings edited in the GUI are stored here and reloaded at launch
SETTINGS_FILE = ROOT_FOLDER / "settings.json"


def load_settings():
    """Returns the saved GUI settings (empty if none / unreadable)."""

    try:

        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)

        return data if isinstance(data, dict) else {}

    except (OSError, ValueError):

        return {}


def save_settings(**changes):
    """Merges the given values into the settings file."""

    data = load_settings()

    data.update(changes)

    try:

        with open(SETTINGS_FILE, "w") as f:
            json.dump(data, f, indent=4)

    except OSError as e:

        print(f"Could not save settings: {e}")


def safe_mouse_id(mouse_id):
    """Mouse ID made safe for folder and file names."""

    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(mouse_id).strip())


# Constants that are rewritten in this file when changed in the GUI
_PERSISTED_CONSTANTS = (
    "CAMERA_FPS",
    "START_THRESHOLD",
    "STOP_THRESHOLD",
    "DEFAULT_CAMERA1_EXPOSURE_US",
    "DEFAULT_CAMERA2_EXPOSURE_US"
)


def update_config_values(**values):
    """Rewrites the given constants (see _PERSISTED_CONSTANTS) in this
    file so the values in use become the defaults. Trailing comments and
    line endings are kept."""

    path = Path(__file__)

    try:

        with open(path, "r", newline="") as f:
            text = f.read()

        for name, value in values.items():

            if name not in _PERSISTED_CONSTANTS:
                continue

            text = re.sub(
                rf"^({name}\s*=\s*)[^#\r\n]*?([ \t]*(?:#[^\r\n]*)?)(?=\r?$)",
                lambda m: f"{m.group(1)}{value!r}{m.group(2)}",
                text,
                count=1,
                flags=re.MULTILINE
            )

        with open(path, "w", newline="") as f:
            f.write(text)

    except OSError as e:

        print(f"Could not update config.py: {e}")


def sessions_root(base_folder, mouse_id=""):
    """The mouse's folder inside the chosen folder (created if
    missing). Without a mouse ID it is a 'sessions' folder."""

    root = Path(base_folder) / (safe_mouse_id(mouse_id) or "sessions")

    root.mkdir(parents=True, exist_ok=True)

    return root


_settings = load_settings()

# Frame rate last set in the GUI overrides the default above
try:

    CAMERA_FPS = max(
        FPS_MIN,
        min(FPS_MAX, int(_settings.get("camera_fps", CAMERA_FPS)))
    )

except (TypeError, ValueError):

    pass

PRETRIGGER_FRAMES = int(
    CAMERA_FPS * PRETRIGGER_SECONDS
)


def _saved_threshold(key, default):

    try:
        value = float(_settings.get(key, default))
    except (TypeError, ValueError):
        value = default

    return max(THRESHOLD_MIN, min(THRESHOLD_MAX, value))


# Beam thresholds last set in the GUI override the defaults above
START_THRESHOLD = _saved_threshold("start_threshold", START_THRESHOLD)
STOP_THRESHOLD = _saved_threshold("stop_threshold", STOP_THRESHOLD)


def _saved_exposure(key, default):

    try:
        value = int(_settings.get(key, default))
    except (TypeError, ValueError):
        value = default

    return max(EXPOSURE_MIN_US, min(EXPOSURE_MAX_US, value))


# Startup exposures (us), last values set in the GUI
CAMERA1_EXPOSURE_US = _saved_exposure("cam1_exposure_us", DEFAULT_CAMERA1_EXPOSURE_US)
CAMERA2_EXPOSURE_US = _saved_exposure("cam2_exposure_us", DEFAULT_CAMERA2_EXPOSURE_US)

# Folder chosen with the Browse button; the sessions folder lives in it
SESSION_BASE_FOLDER = Path(
    _settings.get("session_base_folder", ROOT_FOLDER)
)

# Mouse ID last entered in the GUI
MOUSE_ID = safe_mouse_id(_settings.get("mouse_id", ""))

try:

    SESSION_ROOT = sessions_root(SESSION_BASE_FOLDER, MOUSE_ID)

except OSError:

    # Saved folder no longer available (e.g. unplugged drive)
    SESSION_BASE_FOLDER = ROOT_FOLDER

    SESSION_ROOT = sessions_root(ROOT_FOLDER, MOUSE_ID)

# ==========================================================
# GUI
# ==========================================================

PREVIEW_FPS = 15

STATUS_IDLE = "IDLE"

STATUS_PREVIEW = "PREVIEW"

STATUS_ARMED = "ARMED"

STATUS_RECORDING = "RECORDING"