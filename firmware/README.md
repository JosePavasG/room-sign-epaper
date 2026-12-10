# Firmware

MicroPython binaries are not versioned here. Download the **SPIRAM_OCT** build for
`ESP32_GENERIC_S3` from https://micropython.org/download/ESP32_GENERIC_S3/ (the XIAO
ESP32-S3 Plus has 8 MB of octal PSRAM) and place it in this folder.

```sh
python -m esptool --chip esp32s3 --port PORT erase_flash
python -m esptool --chip esp32s3 --port PORT --baud 460800 write_flash -z 0x0 firmware/ESP32_GENERIC_S3-SPIRAM_OCT-<version>.bin
```

To enter boot mode hold **BOOT**, press **RESET**, release **BOOT**.
The project was written against MicroPython v1.27.0.
