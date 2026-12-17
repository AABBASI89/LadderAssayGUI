# Ladder Assay Recorder

A PyQt5 application for recording mice crossing a ladder. Two infrared beams
mark the start and end of the ladder. When the mouse breaks a beam, two
Basler USB cameras save video of the crossing, including a short period
*before* the trigger.

## Hardware

| Part | Notes |
|------|-------|
| 2 x Basler **acA1920-155um** (Ace, USB 3) | Up to 150 fps, full sensor 1936 x 1216 mono |
| Arduino **UNO** | Running StandardFirmata; default port `COM4` |
| 2 x IR emitter / receiver pairs | Emitters on D4 (start) and D3 (stop); receivers on A0 (start) and A1 (stop) |

The `PCB/` folder holds the Gerber files and a preview for a board that
interfaces the IR LEDs with the Arduino.

Pin numbers, the COM port and the number of cameras are set in `config.py`.

## Installation (Windows)

1. Install **Python 3.11** and tick "Add python.exe to PATH".
2. Install the **Basler pylon Camera Software Suite**, including the USB
   drivers. `pypylon` needs it to talk to the cameras.
3. Install the **Arduino IDE**, open *File > Examples > Firmata >
   StandardFirmata*, and upload it to the UNO.
4. Run `install_env.bat`. It creates a virtual environment named
   `ladderassay` and installs PyQt5, pyqtgraph, numpy, opencv-python, pypylon
   and pyfirmata.

Close the Arduino IDE Serial Monitor before starting the app, because it
holds the COM port.

## Running

```
ladderassay\Scripts\python.exe main.py
```

## Using the app

1. **Mouse ID and save location.** Type the mouse ID, then press **Browse...**
   and pick a folder. A folder named after the mouse ID is created inside it,
   and each run goes into its own `Session_<date>_<time>` folder there.
   Changing the mouse ID later starts a new session in that mouse's folder.
2. **Preview** shows both cameras live. Exposure (per camera) and frame rate
   can be changed here and are saved for the next launch.
3. **Turn emitters on**, then adjust the **beam break thresholds** so each
   beam reads *CLEAR* when open and *BROKEN* when blocked. **Test Sensors**
   opens a live voltage plot.
4. **Start Armed** waits for a beam break. The mouse ID must be set first.

### How a trial works

- The first beam broken while armed starts a trial. The cameras save the
  pre-trigger buffer (`PRETRIGGER_SECONDS`) and then live frames.
- Breaking either beam ends the trial, and recording continues for
  `POSTTRIGGER_SECONDS` afterwards.
- A trial that starts at one beam and ends at the other is a **full
  crossing** (1->2 or 2->1). A trial that starts and ends at the same beam is
  a **half crossing**, which is logged but not counted.
- The beam that ended a trial is the only beam that can start the next one.
- The session finishes when `FULL_CROSSINGS_PER_DIRECTION` full crossings
  (default 20) have been recorded in each direction.
- **Timeout:** if the second beam is not broken within
  `CROSSING_TIMEOUT_SECONDS` (default 20 s) of the first, for example because
  the mouse stalled, recording stops. The video is kept and the trial is
  logged as `RecordingTimeout`. It is not counted as a crossing.

## Output

```
<chosen folder>/<mouse ID>/Session_YYYYMMDD_HHMMSS/
    events.csv          timestamped event log
    sensor_trace.csv    beam voltages over time
    crossings.csv       one row per finished trial (type, direction, counts)
    session.json        settings used for the session
    Trial_001/
        cam1_<mouse ID>_<YYYYMMDD_HHMMSS>.avi
        cam2_<mouse ID>_<YYYYMMDD_HHMMSS>.avi
        trial_info.csv  start/stop times, frame counts, trigger voltages
    Trial_002/
        ...
```

The mouse ID and the trial start date and time are in each video file name,
so files from several sessions of the same mouse stay distinct.

## Configuration

Most options are in `config.py`:

| Setting | Meaning |
|---------|---------|
| `CROSSING_TIMEOUT_SECONDS` | Stop recording if the second beam is not broken in this time |
| `PRETRIGGER_SECONDS` / `POSTTRIGGER_SECONDS` | Video kept before / after the trigger |
| `FULL_CROSSINGS_PER_DIRECTION` | Crossings needed in each direction to end a session |
| `VIDEO_CODEC` | `"RAW"` (lossless, about 350 MB/s per camera at 150 fps) or a fourcc such as `"MJPG"` for smaller lossy files |
| `START_THRESHOLD` / `STOP_THRESHOLD` | Startup beam-break voltages (editable in the GUI) |
| `ARDUINO_PORT`, `*_PIN` | Serial port and pin assignments |

Values changed in the GUI (frame rate, exposures, beam thresholds, mouse ID
and save folder) are saved to `settings.json` and reloaded at the next
launch. The same values are also written to the session's `session.json`,
and `config.py` is rewritten so its defaults (`CAMERA_FPS`,
`START_THRESHOLD`, `STOP_THRESHOLD`, `DEFAULT_CAMERA1_EXPOSURE_US`,
`DEFAULT_CAMERA2_EXPOSURE_US`) match the values last used.

## Source files

| File | Role |
|------|------|
| `main.py` | Entry point |
| `gui.py` | Main window and trial logic |
| `camera_manager.py` | Basler camera grabbing, preview and pre-trigger buffer |
| `arduino_monitor.py` | Beam sensing over Firmata |
| `recorder.py` | Per-trial video writing |
| `crossing_tracker.py` | Full/half crossing bookkeeping |
| `session_logger.py` | Session folders and CSV/JSON logs |
| `sensor_plot.py` | Live sensor voltage plot |
| `config.py` | Settings |
