# Case

Final design of the printed case, drawn in Fusion. All files are in millimetres.

![Exploded view of the case](renders/exploded.jpg)

The button caps are drawn outside so that they can be seen. They are mounted from the inside,
before the board.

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

## Button caps

The caps go in **from the inside of the back shell, before the board**. Their rim is larger
than the opening, so they cannot fall out, and the board keeps them in place.

## Screws and inserts

They are not in the model. The diameters were measured in the STEP:

- **Joining the two halves:** 4 M3 metal threaded inserts in the 4.2 mm holes of the back
  shell, and 4 M3 screws through the 3.5 mm holes of the front frame.
- **Board:** 4 Phillips self-tapping screws for plastic, in the 2.2 mm holes of the posts.
- **Wall:** 2 slots in the tabs, 4.5 mm wide and 24.5 mm long.
- **Antenna:** its connector goes through a 6.5 mm hole.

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
