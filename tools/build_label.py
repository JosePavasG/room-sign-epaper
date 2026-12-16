"""Build the printable button label of the room sign (US Letter, 1:1 scale).

Usage: python tools/build_label.py FOLDER_WITH_VISBY_CF_FILES   -> case/label/button_label.pdf and .png

Needs PyMuPDF (pip install pymupdf) and the headless Chromium of Playwright
(playwright install chromium). Visby CF is licensed, so the text is converted to
outlines: the PDF does not carry the font files. Every drawing unit is one millimetre.
"""
import base64
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent.parent / "case/label"
NAME = "button_label"

NAVY, WHITE = "#1D2F3E", "#FFFFFF"
ACCENT = "#C3884C"
PAGE_W, PAGE_H = 215.9, 279.4

# Distance in mm from the top edge of the case to the centre of each opening (case/room_sign_case.step).
Y_SWITCH, Y_RESET, Y_KEY3, Y_KEY2, Y_KEY1, Y_USB = 20.34, 30.44, 39.74, 49.10, 58.42, 75.66
MARGIN = 2  # clear space between the cut line and the marks, in mm
TAPE_W = 48  # one strip of packing tape covers the whole label
SEAL = 2  # clear tape around the paper, where the front and back tape stick to each other, in mm
STRIP_W, STRIP_H = TAPE_W - 2 * SEAL, 100  # STRIP_H is the finished height, tape included: it equals the case

# Line icons on a 24 x 24 grid.
ICONS = {
    "home": '<path d="M3.5 11 12 3.800l8.500 7.200M5.800 9.300V20h12.400V9.300M10 20v-5.500h4V20"/>',
    "agenda": '<rect x="3.500" y="5" width="17" height="15.500" rx="2.500"/><path d="M8 2.800v4M16 2.800v4M7.500 11.500h9M7.500 15.800h6"/>',
    "qr": '<rect x="3.500" y="3.500" width="6.500" height="6.500" rx="1"/><rect x="14" y="3.500" width="6.500" height="6.500" rx="1"/>'
          '<rect x="3.500" y="14" width="6.500" height="6.500" rx="1"/><path d="M14 14.200h2.500v2.500M20.500 14v2.500M14 20.500h2.500M20.500 20.500v-.5"/>',
    "reset": '<path d="M19.500 12a7.500 7.500 0 1 1-2.300-5.400M19.800 3.200v4.300h-4.300"/>',
    "power": '<path d="M12 3.500v8M7.200 6.800a7.300 7.300 0 1 0 9.600 0"/>',
    "usb": '<path d="M13 2.500 5.500 13.500h5.500l-1 8 8-11.500h-5.700z"/>',
}


def text(x, y, value, size, color, weight=500, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{value}</text>'


def icon(name, cx, cy, size, color, stroke=2):
    scale = size / 24
    return (f'<g transform="translate({cx - size / 2} {cy - size / 2}) scale({scale})" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def control(kind, y, ink, paper):
    """The control as seen from the side of the case, at its real size (mm); the wall is to the left."""
    cx = STRIP_W - MARGIN - 6.4
    if kind == "button":    # 4.6 x 3.2, round on the side away from the wall
        return f'<path d="M{cx - 2.3} {y - 1.2}a.4.4 0 0 1 .4-.4H{cx + .7}a1.6 1.6 0 0 1 0 3.2H{cx - 1.9}a.4.4 0 0 1-.4-.4z" fill="{ink}"/>'
    if kind == "switch":    # opening 2.5 x 4.7, slider just past the middle
        return (f'<rect x="{cx - 1.25}" y="{y - 2.35}" width="2.5" height="4.7" rx=".5" fill="{ink}"/>'
                f'<rect x="{cx - .8}" y="{y + .3}" width="1.6" height="1.55" rx=".2" fill="{paper}"/>')
    return (f'<rect x="{cx - 2.1}" y="{y - 5}" width="4.2" height="10" rx="2" fill="{ink}"/>'  # opening 4.2 x 10
            f'<rect x="{cx - 1.35}" y="{y - 4.2}" width="2.7" height="8.4" rx="1.35" fill="{paper}"/>'
            f'<rect x="{cx - .3}" y="{y - 3.3}" width=".6" height="6.6" rx=".2" fill="{ink}"/>')


# Centre, control, icon, name, and whether it is one of the three keys of the room.
ROWS = ((Y_SWITCH, "switch", "power", "Encendido", False), (Y_RESET, "button", "reset", "Reiniciar", False), (Y_KEY3, "button", "qr", "Reservar", True),
        (Y_KEY2, "button", "agenda", "Agenda", True), (Y_KEY1, "button", "home", "Inicio", True), (Y_USB, "usb", "usb", "Carga", False))


def strip(accent):
    """One icon and one word per control; all in the same type; the colour marks the three keys of the room."""
    out = [f'<rect x=".1" y="{SEAL + .1}" width="{STRIP_W - .2}" height="{STRIP_H - 2 * SEAL - .2}" rx="3" fill="{WHITE}" stroke="{NAVY}" stroke-width=".2"/>']
    tip = STRIP_W - MARGIN
    for y, kind, name, title, is_key in ROWS:
        out += [icon(name, MARGIN + 2.5, y, 5.4, NAVY, 2.2), text(MARGIN + 6.3, y + 1.7, title, 4.8, NAVY, 800), control(kind, y, NAVY, WHITE)]
        if is_key:
            out.append(f'<path d="M{tip - 3.1} {y - 2.6}L{tip} {y}L{tip - 3.1} {y + 2.6}z" fill="{accent}"/>')
    return "".join(out)


def template():
    """Assembly guide: where the paper goes and where to cut the tape."""
    width, paper_h = STRIP_W + 2 * SEAL, STRIP_H - 2 * SEAL
    return (f'<rect width="{width}" height="{STRIP_H}" rx="4" fill="none" stroke="{NAVY}" stroke-width=".35"/>'
            f'<rect x="{SEAL}" y="{SEAL}" width="{STRIP_W}" height="{paper_h}" rx="3" fill="none" stroke="{NAVY}" stroke-width=".25" stroke-dasharray="1.6 1.2"/>'
            + text(width / 2, 42, "Papel aquí", 4.2, NAVY, 800, "middle") + text(width / 2, 48, f"{STRIP_W} × {paper_h} mm", 3, NAVY, 500, "middle")
            + text(width / 2, 60, "Corta la cinta por", 2.8, NAVY, 500, "middle") + text(width / 2, 64.5, "la línea de afuera", 2.8, NAVY, 500, "middle")
            + text(width / 2, 69, f"{width} × {STRIP_H} mm", 3, NAVY, 500, "middle"))


def page(accent):
    label_x, guide_x, top, middle = 44, 122, 46, PAGE_W / 2
    steps = ("1. Recorta la etiqueta de la izquierda.", "2. Pon una tira de cinta sobre la plantilla, con el pegante hacia arriba.",
             "3. Pega la etiqueta encima, dentro de la línea punteada.", "4. Cubre con otra tira y presiona desde el centro hacia afuera.",
             "5. Corta arriba y abajo por la línea de afuera: ese borde va a ras de la caja.")
    return "".join([
        text(middle, 24, "Imprime a color y al 100 % (tamaño real)", 3.8, NAVY, 700, "middle"),
        text(label_x, 40, "Etiqueta", 3.4, NAVY, 700), text(guide_x, 40, "Plantilla para la cinta", 3.4, NAVY, 700),
        f'<g transform="translate({label_x} {top})">{strip(accent)}</g><g transform="translate({guide_x} {top})">{template()}</g>',
        *(text(label_x, 162 + 6 * row, step, 3.1, NAVY) for row, step in enumerate(steps)),
        f'<path d="M{middle - 25} 204v3M{middle - 25} 205.5h50M{middle + 25} 204v3" stroke="{NAVY}" stroke-width=".25" fill="none"/>',
        text(middle, 212, "Esta línea debe medir 50 mm con una regla.", 2.8, NAVY, 500, "middle")])


def find_chromium():
    """Return the headless Chromium that Playwright installed (macOS, Linux or Windows)."""
    caches = (Path.home() / "Library/Caches", Path.home() / ".cache", Path.home() / "AppData/Local")
    for cache in caches:
        for found in (cache / "ms-playwright").glob("chromium_headless_shell-*/*/*headless*shell*"):
            return found
    raise SystemExit("Headless Chromium not found: run 'playwright install chromium'")


def document(body, style=""):
    return (f'<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Room sign button label</title><style>{style}'
            f'@page{{size:{PAGE_W}mm {PAGE_H}mm;margin:0}}*{{-webkit-print-color-adjust:exact}}'
            f'html,body{{margin:0;background:#fff}}svg{{display:block}}text{{font-family:Visby}}</style>{body}</html>')


def build(fonts):
    """Print the page with the real font, turn its text into outlines and print it again."""
    faces = "".join(f"@font-face{{font-family:Visby;font-weight:{weight};src:url(data:font/ttf;base64,"
                    f"{base64.b64encode((fonts / f'VisbyCF-{name}.ttf').read_bytes()).decode()})}}"
                    for name, weight in (("Medium", 500), ("Bold", 700), ("ExtraBold", 800)))
    size = f'width="{PAGE_W}mm" height="{PAGE_H - .1}mm"'
    chromium = str(find_chromium())
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        source, draft = Path(folder) / "page.html", Path(folder) / "draft.pdf"

        def print_pdf(html, target):
            source.write_text(html, encoding="utf-8")
            subprocess.run([chromium, "--no-pdf-header-footer", f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True)

        print_pdf(document(f'<svg {size} viewBox="0 0 {PAGE_W} {PAGE_H - .1}">{page(ACCENT)}</svg>', faces), draft)
        with pymupdf.open(draft) as pdf:
            outlines = pdf[0].get_svg_image(text_as_path=True)
            width, height = pdf[0].rect.width, pdf[0].rect.height
        outlines = outlines[outlines.index("<svg"):]
        outlines = outlines.replace(f'width="{width:g}" height="{height:g}"', f'width="{width}pt" height="{height}pt"', 1)
        print_pdf(document(outlines, f"body{{height:{PAGE_H - 1}mm;overflow:hidden}}"), OUT / f"{NAME}.pdf")
    with pymupdf.open(OUT / f"{NAME}.pdf") as pdf:
        pdf[0].get_pixmap(dpi=200).save(OUT / f"{NAME}.png")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]))
