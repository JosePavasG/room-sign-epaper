# Case

Final design of the printed case, drawn in Fusion. All files are in millimetres.

![Exploded view of the case](renders/exploded.jpg)

## Printed parts

| File | Part | Quantity | Size (mm) |
|---|---|---|---|
| `screen_case.3mf` | Front frame that holds the 4.2" panel, with the window for the screen | 1 | 100 x 100 x 8 |
| `pcb_case.3mf` | Back shell for the board, with the openings for the switch, the four buttons, USB-C and the antenna, and two slotted tabs to fix the sign to the wall | 1 | 100 x 124 x 16.8 |
| `push_button.3mf` | Button cap: RESET, KEY3, KEY2 and KEY1 | 4 | 4 x 4.2 x 5.6 |

| Front frame | Back shell | Button cap |
|---|---|---|
| ![Front frame](screen_case.png) | ![Back shell](pcb_case.png) | ![Button cap](push_button.png) |

## Screw holes

The screws are not in the model. These are the holes, measured in the STEP:

| Where | Holes | Diameter (mm) |
|---|---|---|
| Front frame, one per corner | 4, through | 3.5 |
| Back shell, aligned with those of the frame | 4 | 4.2 |
| Posts for the board | 4 | 2.2 |
| Wall tabs | 2 slots | 4.5 wide, 24.5 long |
| Antenna | 1 | 6.5 |

## Full assembly

`room_sign_case.step` is the source of the three files above. It also holds the
purchased parts, to check the fit: the EE04 board, the 4.2" panel and the antenna
with its connector.

![Board, buttons and antenna in the back shell](renders/inside.jpg)

## Button label

`label/button_label.pdf` is a label to stick on the wall, on the left of the sign. It
says what each control does, and every name sits exactly beside its control.

![Button label](label/button_label.png)

1. Print it in colour at 100 % (actual size). The check line must measure 50 mm.
2. Laminate it with two strips of 48 mm packing tape, as the sheet explains. The
   finished label measures 48 x 100 mm.
3. Stick it with its top edge flush with the top edge of the case body, not of the tab.

If the openings of the case move, update the distances at the top of
[`tools/build_label.py`](../tools/build_label.py) and build the label again.
