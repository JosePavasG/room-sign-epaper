"""Window that shows the virtual board: its panel and its buttons."""

from __future__ import annotations

import io
import queue
import threading
import time
import tkinter as tk
import traceback
from collections.abc import Callable

from PIL import Image, ImageOps

from virtual_board import PAPER, SIZE, VirtualBoard

FLASHES = 4
CASE, TEXT = "#3a3a3a", "#ffffff"
HELP = "1, 2, 3: keys    R: reset    Right arrow: jump to the next wake    Esc: close"


def to_photo(picture: Image.Image, scale: int) -> tk.PhotoImage:
    """Convert through PPM, which Tk reads natively."""
    data = io.BytesIO()
    picture.resize((SIZE[0] * scale, SIZE[1] * scale), Image.NEAREST).save(data, "PPM")
    return tk.PhotoImage(data=data.getvalue())


class Simulator:
    """Runs the board in a thread and draws its pictures."""

    def __init__(self, scale: int) -> None:
        self.frames: queue.Queue[Image.Image | None] = queue.Queue()
        self.scale = scale
        self.board: VirtualBoard | None = None
        self.refreshing = self.stopped = False
        self.root = tk.Tk()
        self.root.title("Room sign simulator - 400 x 300")
        self.root.configure(bg=CASE)
        self.root.resizable(False, False)
        self.photo = to_photo(Image.new("RGB", SIZE, PAPER), scale)
        self.screen = tk.Label(self.root, image=self.photo, bd=0)
        self.screen.pack(padx=28, pady=(28, 12))
        self.status = tk.Label(self.root, text="Starting...", fg=TEXT, bg=CASE)
        self.status.pack()
        row = tk.Frame(self.root, bg=CASE)
        row.pack(pady=8)
        # Named as on the label beside the real buttons, in the same order.
        for name, shortcut, action in (
                ("Reiniciar", "r", lambda: self.board.reset()), ("Reservar", "3", lambda: self.board.press(3)),
                ("Agenda", "2", lambda: self.board.press(2)), ("Inicio", "1", lambda: self.board.press(1)),
                ("Next wake", "<Right>", lambda: self.board.skip())):
            self.add_button(row, name, shortcut, action)
        tk.Label(self.root, text=HELP, fg="#d0d0d0", bg=CASE).pack(pady=(2, 14))
        self.root.bind("<Escape>", lambda _event: self.root.destroy())

    def add_button(self, row: tk.Frame, name: str, shortcut: str, action: Callable[[], None]) -> None:
        tk.Button(row, text=name, command=action, highlightbackground=CASE).pack(side=tk.LEFT, padx=4)
        self.root.bind(shortcut, lambda _event: action())

    def run_board(self) -> None:
        try:
            self.board.run()
        except Exception:
            traceback.print_exc()
            self.frames.put(None)

    def poll(self) -> None:
        """Draw new pictures and the state of the board; Tk only allows this from its own thread."""
        if not self.refreshing and not self.frames.empty():  # one flash at a time
            picture = self.frames.get_nowait()
            if picture is None:
                self.stopped = True
            else:
                self.refreshing = True
                self.flash(picture, ImageOps.invert(picture), FLASHES)
        self.status.config(text=self.describe())
        self.root.after(50, self.poll)

    def describe(self) -> str:
        if self.stopped:
            return "The board program stopped: see the terminal"
        clock = time.strftime("%a %d %b %H:%M:%S", time.localtime(self.board.now()))
        if self.refreshing:
            return clock + "   Refreshing the panel"
        if self.board.sleeping:
            return clock + "   Asleep until " + time.strftime("%H:%M:%S", time.localtime(self.board.wakes_at))
        return clock + "   Awake"

    def flash(self, picture: Image.Image, negative: Image.Image, left: int) -> None:
        """Imitate the black and white flashing of a full refresh."""
        self.photo = to_photo(negative if left % 2 else picture, self.scale)
        self.screen.config(image=self.photo)
        if left:
            self.root.after(int(self.board.panel.refresh_s * 1000 / FLASHES), self.flash, picture, negative, left - 1)
        else:
            self.refreshing = False

    def run(self, board: VirtualBoard) -> None:
        """Open the window until the user closes it."""
        self.board = board
        threading.Thread(target=self.run_board, daemon=True).start()
        self.poll()
        self.root.lift()
        self.root.focus_force()
        self.root.mainloop()


class StatesViewer:
    """Shows every state of the sign, one by one."""

    def __init__(self, states: list[tuple[str, Image.Image]], scale: int) -> None:
        self.states, self.scale, self.index = states, scale, 0
        self.root = tk.Tk()
        self.root.title("Room sign simulator - every state")
        self.root.configure(bg=CASE)
        self.root.resizable(False, False)
        self.name = tk.Label(self.root, fg=TEXT, bg=CASE, font=("TkDefaultFont", 16))
        self.name.pack(pady=(20, 0))
        self.screen = tk.Label(self.root, bd=0)
        self.screen.pack(padx=28, pady=12)
        row = tk.Frame(self.root, bg=CASE)
        row.pack()
        for text, shortcut, step in (("Previous", "<Left>", -1), ("Next", "<Right>", 1)):
            tk.Button(row, text=text, command=lambda step=step: self.move(step), highlightbackground=CASE).pack(side=tk.LEFT, padx=4)
            self.root.bind(shortcut, lambda _event, step=step: self.move(step))
        tk.Label(self.root, text="Left and right arrows: change state    Esc: close", fg="#d0d0d0", bg=CASE).pack(pady=(6, 14))
        self.root.bind("<Escape>", lambda _event: self.root.destroy())
        self.move(0)

    def move(self, step: int) -> None:
        self.index = (self.index + step) % len(self.states)
        name, picture = self.states[self.index]
        self.name.config(text=f"{self.index + 1} of {len(self.states)}   {name}")
        self.photo = to_photo(picture, self.scale)
        self.screen.config(image=self.photo)

    def run(self) -> None:
        self.root.lift()
        self.root.focus_force()
        self.root.mainloop()
