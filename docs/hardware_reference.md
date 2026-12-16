# Referencia de Hardware

---

## Display: 4.2" ePaper Monocromatico

| Spec       | Valor                          |
| ---------- | ------------------------------ |
| Resolucion | 400 x 300 px                   |
| Color      | Blanco / Negro                  |
| Driver IC  | SSD1683 (Solomon Systech)       |
| Interfaz   | SPI (4-wire)                    |
| Conector   | FPC 24 pines                    |
| Producto   | [Seeed Studio 4.2" ePaper](https://www.seeedstudio.com/4-2-Monochrome-ePaper-Display-with-400x300-Pixels-p-5784.html) |
| Datasheet  | [SSD1683 (PDF)](https://files.seeedstudio.com/wiki/Other_Display/42-epaper/IC%20Driver%20SSD1683%20Datasheet.PDF) |

> SSD1683: 400 source / 300 gate outputs, booster y oscilador integrados,
> sensor de temperatura interno, soporta partial refresh y deep sleep.

---

## Controlador: XIAO ePaper Display Board EE04

| Spec            | Valor                                       |
| --------------- | ------------------------------------------- |
| SoC             | XIAO ESP32-S3 Plus (ESP32-S3R8)             |
| CPU             | Dual-core LX7 @ 240 MHz                     |
| Flash           | 16 MB SPI                                   |
| PSRAM           | 8 MB (Octal)                                |
| WiFi            | 802.11 b/g/n                                |
| Bluetooth       | 5.0 LE                                      |
| USB             | Type-C 2.0                                  |
| Almacenamiento  | Slot MicroSD                                 |
| Bateria         | 3.7V Li-Ion (JST 2.0mm), carga integrada    |
| Dimensiones     | 80 x 43 x 7 mm                              |
| Producto        | [EE04 Board](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-ESP32-S3-EE04-p-6639.html) |

> **IMPORTANTE:** Jumper en posicion "24 Pin" para el display de 4.2".

---

## Pinout

### SPI (ESP32-S3 → ePaper)

| Signal | GPIO | Descripcion                |
| ------ | ---- | -------------------------- |
| SCK    | 7    | SPI Clock                  |
| MOSI   | 9    | SPI Data Out               |
| CS     | 44   | Chip Select (activo bajo)  |
| DC     | 10   | Data/Command select        |
| BUSY   | 4    | Estado busy (alto = ocupado) |
| RST    | 38   | Reset (activo bajo)        |

### Botones

| Boton | GPIO | Funcion    |
| ----- | ---- | ---------- |
| KEY1  | 2    | Sala ahora y consulta del calendario |
| KEY2  | 3    | Agenda     |
| KEY3  | 5    | Código QR para reservar |

### Bateria

| Funcion          | GPIO |
| ---------------- | ---- |
| Lectura voltaje  | 1    |
| ADC Enable       | 6    |

---

## Proyectos de referencia

| Proyecto | Enlace |
| -------- | ------ |
| CrowPanel 4.2" MicroPython | [GitHub](https://github.com/omiq/crowpanel) |
| CrowPanel Arduino           | [GitHub](https://github.com/Elecrow-RD/CrowPanel-ESP32-4.2-E-paper-HMI-Display-with-400-300) |
| Adafruit CircuitPython SSD1683 | [GitHub](https://github.com/adafruit/Adafruit_CircuitPython_SSD1683) |
| MicroPython nano-gui drivers  | [GitHub](https://github.com/peterhinch/micropython-nano-gui/blob/master/DRIVERS.md) |
