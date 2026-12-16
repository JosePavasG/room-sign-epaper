# Case

Final design of the printed case, drawn in Fusion. All files are in millimetres.

![Exploded view of the case](renders/exploded.jpg)

## Printed parts

- **Front frame**, [`screen_case.stl`](screen_case.stl), print 1. 100 x 100 x 8 mm. Holds
  the 4.2" panel and has the window for the screen.
- **Back shell**, [`pcb_case.stl`](pcb_case.stl), print 1. 100 x 124 x 16.8 mm. Holds the
  board and has the openings for the switch, the four buttons, USB-C and the antenna, and
  two slotted tabs to fix the sign to the wall.
- **Button cap**, [`push_button.stl`](push_button.stl), print 4. 4 x 4.2 x 5.6 mm. For
  RESET, KEY3, KEY2 and KEY1.

<img src="screen_case.png" alt="Front frame" width="32%"> <img src="pcb_case.png" alt="Back shell" width="32%"> <img src="push_button.png" alt="Button cap" width="32%">

The STL files are exported from `room_sign_case.step`. STL has no units: import them in
millimetres.

## Fixing the panel

The panel has no screws. It goes inside the front frame, on the L-shaped guides of the four
inner corners, and is held there with silicone. Put it only on the corners, away from the
window and the flat cable, and let it cure before closing the case.

## Screw holes

The screws are not in the model. These are the holes, measured in the STEP:

- **Front frame:** 4 through holes of 3.5 mm, one per corner.
- **Back shell:** 4 holes of 4.2 mm, aligned with those of the frame.
- **Posts for the board:** 4 holes of 2.2 mm.
- **Wall tabs:** 2 slots, 4.5 mm wide and 24.5 mm long.
- **Antenna:** 1 hole of 6.5 mm.

## Full assembly

`room_sign_case.step` is the source of the three STL files. It also holds the
purchased parts, to check the fit: the EE04 board, the 4.2" panel and the antenna
with its connector.

![Board, buttons and antenna in the back shell](renders/inside.jpg)

## Button label

`label/button_label.pdf` is a label to stick on the wall, on the left of the sign. It
says what each control does, and every name sits exactly beside its control.

![Button label](label/button_label.png)

1. Print it in colour at 100 % (actual size). The check line must measure 50 mm.
2. Cut the label just inside its outline, so that no black line is left on the edge.
3. Laminate it with two strips of 48 mm packing tape, as the sheet explains. The
   finished label measures 48 x 100 mm.
4. Stick it with its top edge flush with the top edge of the case body, not of the tab.

If the openings of the case move, update the distances at the top of
[`tools/build_label.py`](../tools/build_label.py) and build the label again.
