# Public Transport Information and Interaction on ESP32

## Introduction

This project is a public transport information system developed for the ESP32 T4-S3 LilyGO.
The system is designed to provide public transport information for the Karlskrona region.

The application uses a touchscreen interface where the user can navigate between different screens.
It displays live departure information such as departure time, line, destination and current departure status.
The user can search for stops, select a transport type, change between light and dark theme, save settings and manually refresh departure information.
The system also contains a journey search where the user can select a starting stop and a final destination.
The application then displays the journey that arrives earliest at the final destination.

The project is developed using MicroPython, LVGL and PlatformIO on an ESP32 T4-S3.
Public transport data is retrieved using Trafiklab APIs, including the Trafiklab Realtime API and ResRobot.

The supplied firmware already contains MicroPython and LVGL. You write Python;
you do not compile MicroPython, LVGL, or a GUI library.

---

## Getting started

The student workflow works on Windows, Linux, and macOS. The first PlatformIO
setup can take several minutes while tools are installed.

### PlatformIO

1. Install Visual Studio Code
   * Visit [Visual Studio Code's website](https://code.visualstudio.com/download) and download the latest version or use the package manager of your system.
   * Run `Visual Studio Code` and follow the steps.
2. Install the correct extension.
   * Head over to the extensions tab on your left.
   * Search for ["PlatformIO IDE"](https://marketplace.visualstudio.com/items?itemName=platformio.platformio-ide) and install it.


### Linux: serial port access

Windows and macOS need no extra setup. On Linux the board's serial port is
owned by a system group, so PlatformIO cannot open it until you grant access.
Install the PlatformIO udev rules once:

```bash
curl -fsSL https://raw.githubusercontent.com/platformio/platformio-core/develop/platformio/assets/system/99-platformio-udev.rules \
  | sudo tee /etc/udev/rules.d/99-platformio-udev.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Then unplug and reconnect the board. If the port is still unreadable, add
yourself to the group that owns it (`ls -l /dev/ttyACM0` shows which):
`dialout` on Debian/Ubuntu, `uucp` on Arch.

```bash
sudo usermod -aG dialout $USER   # or uucp
```

Log out and back in for the group change to take effect.

## Building and running

1. Open the locally cloned repository with Visual Studio Code
    * If the "Do you trust the authors of the files in this folder?" dialog appears, click on "Yes, I trust the authors"
2. Open up the file `project/main.py`
3. Connect your ESP32 to your computer via a USB cable.
4. Open the PlatformIO tab in the left sidebar, expand
   **Project Tasks > t4s3-micropython > Custom**, and run **Deploy complete
   project**. This flashes the MicroPython firmware and your Python files in
   one step, and is what the Upload button runs too.

Once the board has firmware on it, **Flash Python application** is faster for
everyday work: it writes only your `project/` files and leaves the firmware
alone.

![PlatformIO tasks for this project](./assets/screenshot.png)

After the application starts, the user can swipe left and right on the touchscreen to move between the different screens.
The application contains five main screens:
- Start screen
- Departure information
- Settings
- Journey selection
- Journey results
---

## Project files

The main application code is located in the project/ folder. The supplied BTH/LILYGO skeleton source files should remain unchanged.
Important application files include:
- project/main.py – main application code
- project/karlskrona_stops.txt – local list of Karlskrona stops
- project/secrets.py – Wi-Fi information and API keys

### How to connect to Wi-Fi

The T4-S3 has built-in Wi-Fi, but it cannot connect to eduroam. Use another
network or a phone hotspot.

Add or modify the project/secrets.py file and enter the Wi-Fi information and API keys required by the application.

```python
WIFI_SSID      = "SSID"
WIFI_PASSWORD  = "PWD"
TRAFIKLAB_API_KEY = "TRAFIKLAB_API_KEY"
RESROBOT_API_KEY = "RESROBOT_API_KEY"
```

Never commit real credentials to GitHub. `project/secrets.py` is excluded by
the supplied `.gitignore`.

## Data sources and attribution

Public transport data used by the application is retrieved from Trafiklab.
The departure screen uses live data from the Trafiklab Realtime API. Journey searches use the ResRobot API.
Attribution is also displayed inside the application on the Settings screen as: Data from Trafiklab.se

## Features

The following user stories from the project specification have been implemented:

- [x] US1.1: As a user, I want to see a starting screen displaying the project name, current program version, group number, and members' names.
- [x] US1.2B: As a user, I want to see the departure screen showing departure time, line, destination
and departure status for destinations in Karlskrona using live data from Trafiklab.
- [x] US2.1: As a user, I want to navigate between different screens by sliding a finger over the touchscreen.
- [x] US3.1: As a user, I want to access a settings screen.
- [x] US3.2C: As a user, I want to search and select different stops for US1.2B.
- [x] US3.3: As a user, I want to select a transport type (bus, train, ferry and all) using a dropdown.
- [x] US3.4: As a user, I want to save my current settings as the default and have them restored when the device restarts.
- [x] US3.5: As a user, I want to reset my current settings to the stored default settings.
- [x] US4.1: As a user, I want the live departure data to update automatically in 60 seconds.
- [x] US4.2B: As a user, I want to manually refresh the departure data with a button in the settings screen.
- [x] US4.3: As a user, I want to see the current Wi-Fi connection and live data status on the settings screen.
- [x] US5.1: As a user, I want to access a journey selection screen.
- [x] US5.2B: As a user, I want to search for and select a starting stop and a final destination stop for US5.3.
- [x] US5.3B: As a user, I want to see the top matching journey based on arrival time to the final destination,
including departure times for the intermediate stops where transportation must be changed.

## Quality assurance

The project has mainly been tested manually on the physical ESP32 T4-S3 device during development.
Features were tested after implementation to make sure that the touchscreen interface and public transport functions behaved as expected.

The manual testing included:
- Starting the application and checking the start screen.
- Swiping between all screens.
- Searching and selecting different stops.
- Testing bus, train, ferry and all transport filters.
- Testing automatic and manual departure refresh.
- Testing Wi-Fi and live data status.
- Saving settings and checking that they are restored.
- Resetting settings to the stored default.
- Searching for journeys using different starting and destination stops.
- Checking that the journey with the earliest arrival time is selected.
- Testing invalid selections such as using the same stop as both start and destination.

---

# Troubleshooting

## The screen still shows the old interface, and touch does nothing

The board is probably still in upload mode. Tap **RESET/RST once**. 
A retained image on the AMOLED does not mean the application is running.

## Upload cannot connect

1. Stop PlatformIO Monitor with `Ctrl+C`.
2. Disconnect and reconnect the USB cable if the port is locked.
3. Repeat the BOOT/RESET upload-mode sequence.
4. Start Upload again.

On Linux, `Permission denied` on `/dev/ttyACM0` means the udev rules above are
not installed.

## Upload stops at "Stub running... No serial data received"

The board flashes over the ESP32-S3's built-in USB port, where the baud rate is
virtual and cannot be renegotiated. Check that `upload_speed` in
`platformio.ini` is still `115200`; raising it produces exactly this error.

After a failed upload the board may not restart on its own. Press **RESET**
by hand before retrying.

## Upload fails with "Invalid head of packet"

This appears once a Python application is already running on the board: it
prints to the same USB port the uploader needs, and the automatic reset into
upload mode cannot interrupt it. Enter upload mode by hand instead.

1. Hold **BOOT**.
2. Tap **RESET**.
3. Release **BOOT**.
4. Start the upload task immediately.

The board stays in upload mode afterwards, so press **RESET** once when the
upload finishes to start your application.

Close PlatformIO Monitor first if it is running; anything else holding the
serial port causes the same error.

## The screen is black

Open PlatformIO Monitor after resetting. Startup errors are printed at 115200
baud and also stored as `/debug.log` on the device.


## LilyGo tutorial

Visit LilyGO [link](https://github.com/Xinyuan-LilyGO/LilyGo-AMOLED-Series)
