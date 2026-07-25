# Pre-Hardware Prep

## 1. Software environment setup

**Install Arduino IDE**
- Download from arduino.cc

**Add the Adafruit nRF52 board package**
- Go to settings and paste Adafruit's board manager URL into "Additional Boards Manager URLs": https://adafruit.github.io/arduino-board-index/package_adafruit_index.json
- Then go to Tools > Board > Boards Manager, search "Adafruit nRF52", install it
- Once installed, Tools > Board should show "Adafruit Feather nRF52840 Sense" as a selectable option

**Install the two libraries needed**
- Sketch > Include Library > Manage Libraries
- Search "Adafruit LSM6DS" and install it (this is the IMU driver)
- Check that there exists at "Bluefruit52Lib" section in File > Examples after installing the board package

**Install nRF Connect on your phone**
- nRF Connect for Mobile on the App Store / Google Play