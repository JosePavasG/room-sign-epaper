/**
 * Room sign · booking form · v1.0.0
 *
 * The page behind the QR code of the sign's "Reservar" screen. Whoever scans it signs in
 * with their work account, types a title and the guests, and the room is booked: the event
 * is created in that person's own calendar with the room invited as a resource.
 *
 * This is a separate Apps Script project from room_sign_feed.gs because it is deployed
 * differently:
 *
 *   Deploy > New deployment > Web app
 *     Execute as:      User accessing the web app
 *     Who has access:  Anyone within <your organisation>
 *
 * The page only shows the form on phones (Android and iPhone).
 * With those two settings Google itself refuses personal accounts, and every booking is made
 * in the name of the person who scanned the code. Each person authorises the script once.
 * Put the /exec address in BOOKING_URL of the sign's sign_secrets.py and run tools/build_qr.py.
 */

/** Calendar ID of the room: Calendar > settings of the room's calendar > "Integrate calendar". */
const ROOM_CALENDAR_ID = "CHANGE-ME@resource.calendar.google.com";
const ROOM_NAME = "Sala Tech";
const DURATIONS_MIN = [15, 30, 45, 60, 90, 120];
const MAX_GUESTS = 30;
const MAX_DAYS_AHEAD = 30;

function doGet() {
  const page = HtmlService.createTemplate(PAGE);
  page.room = ROOM_NAME;
  page.account = Session.getActiveUser().getEmail();
  page.durations = DURATIONS_MIN;
  return page.evaluate()
    .setTitle("Reservar " + ROOM_NAME)
    .addMetaTag("viewport", "width=device-width, initial-scale=1");
}

/**
 * Called from the page. `request` is { title, guests, startMs, minutes }.
 * Returns { ok, message }; never throws to the page.
 */
function bookRoom(request) {
  try {
    const title = String(request.title || "").trim().slice(0, 120);
    const minutes = Number(request.minutes);
    const start = new Date(Number(request.startMs));
    const guests = String(request.guests || "").split(/[\s,;]+/).filter(Boolean);

    if (!title) return fail("Escribe el nombre de la reunión.");
    if (DURATIONS_MIN.indexOf(minutes) < 0) return fail("Elige una duración de la lista.");
    if (isNaN(start.getTime())) return fail("La hora de inicio no es válida.");
    const now = Date.now();
    if (start.getTime() < now - 10 * 60000) return fail("La hora de inicio ya pasó.");
    if (start.getTime() > now + MAX_DAYS_AHEAD * 86400000) return fail("Solo se puede reservar con " + MAX_DAYS_AHEAD + " días de anticipación.");
    if (guests.length > MAX_GUESTS) return fail("Máximo " + MAX_GUESTS + " invitados.");
    const wrong = guests.filter((guest) => !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(guest));
    if (wrong.length) return fail("Este correo no parece válido: " + wrong[0]);

    const end = new Date(start.getTime() + minutes * 60000);
    const clash = roomClash(start, end);
    if (clash) return fail("La sala ya está reservada en ese horario (" + clash + "). Elige otra hora.");

    CalendarApp.getDefaultCalendar().createEvent(title, start, end, {
      location: ROOM_NAME,
      guests: [ROOM_CALENDAR_ID].concat(guests).join(","),
      sendInvites: true,
    });
    const zone = Session.getScriptTimeZone();
    return {
      ok: true,
      message: "Listo: " + ROOM_NAME + " reservada el " + Utilities.formatDate(start, zone, "d/M") + " de " +
        Utilities.formatDate(start, zone, "h:mm a") + " a " + Utilities.formatDate(end, zone, "h:mm a") + ".",
    };
  } catch (error) {
    return fail("No se pudo reservar: " + error.message);
  }
}

/** Describes the booking that overlaps [start, end), or "" when the room is free or cannot be read. */
function roomClash(start, end) {
  const room = CalendarApp.getCalendarById(ROOM_CALENDAR_ID);
  if (!room) return ""; // this person cannot read the room's calendar: the room itself answers the invitation
  const events = room.getEvents(start, end);
  if (!events.length) return "";
  const zone = Session.getScriptTimeZone();
  return Utilities.formatDate(events[0].getStartTime(), zone, "h:mm a") + " a " + Utilities.formatDate(events[0].getEndTime(), zone, "h:mm a");
}

function fail(message) {
  return { ok: false, message: message };
}

const PAGE = `<!doctype html>
<html lang="es">
<head>
<base target="_top">
<style>
  :root { --navy: #1D2F3E; --sage: #98A386; --ochre: #C3884C; --mist: #EEF0EA; --error: #9B2C2C; }
  * { box-sizing: border-box; }
  body { margin: 0; font: 17px/1.4 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--navy); background: var(--mist); }
  main { max-width: 30rem; margin: 0 auto; padding: 1.25rem 1.25rem 2.5rem; }
  h1 { font-size: 1.9rem; line-height: 1.1; margin: 0.5rem 0 0.25rem; }
  .account { margin: 0 0 1.5rem; font-size: 0.95rem; }
  label, legend { display: block; font-weight: 600; margin: 1.1rem 0 0.35rem; padding: 0; }
  .hint { font-weight: 400; font-size: 0.9rem; display: block; }
  input[type=text], input[type=datetime-local], textarea {
    width: 100%; font: inherit; color: inherit; background: #fff; border: 2px solid var(--navy); border-radius: 12px; padding: 0.7rem 0.8rem;
  }
  textarea { min-height: 5rem; resize: vertical; }
  fieldset { border: 0; margin: 0; padding: 0; }
  .choices { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .choices label { margin: 0; font-weight: 600; }
  .choices input { position: absolute; opacity: 0; }
  .choices span { display: block; min-width: 4.2rem; text-align: center; padding: 0.65rem 0.8rem; border: 2px solid var(--navy); border-radius: 999px; background: #fff; }
  .choices input:checked + span { background: var(--navy); color: #fff; }
  .choices input:focus-visible + span, input:focus-visible, textarea:focus-visible, button:focus-visible { outline: 3px solid var(--ochre); outline-offset: 2px; }
  button { width: 100%; margin-top: 1.6rem; font: inherit; font-weight: 700; color: #fff; background: var(--navy); border: 0; border-radius: 14px; padding: 0.95rem; }
  button[disabled] { opacity: 0.6; }
  #status { margin-top: 1rem; padding: 0.85rem 1rem; border-radius: 12px; font-weight: 600; }
  #status:empty { display: none; }
  #status.ok { background: var(--navy); color: #fff; }
  #status.error { background: #fff; color: var(--error); border: 2px solid var(--error); }
</style>
</head>
<body>
<main id="desktop" hidden>
  <h1>Solo desde el celular</h1>
  <p>Esta página se abre escaneando con tu celular el código del letrero de <?= room ?>.</p>
</main>
<main id="phone">
  <h1>Reservar <?= room ?></h1>
  <p class="account">Reservas como <strong><?= account ?></strong></p>
  <form id="form" novalidate>
    <label for="title">Nombre de la reunión</label>
    <input id="title" type="text" maxlength="120" autocomplete="off" required>

    <label for="guests">Invitados <span class="hint">Correos separados por coma. Puedes dejarlo vacío.</span></label>
    <textarea id="guests" inputmode="email" autocapitalize="none" autocomplete="off" spellcheck="false"></textarea>

    <label for="start">Inicio</label>
    <input id="start" type="datetime-local" required>

    <fieldset>
      <legend>Duración</legend>
      <div class="choices">
        <? for (const minutes of durations) { ?>
          <label><input type="radio" name="minutes" value="<?= minutes ?>" <?= minutes === 30 ? "checked" : "" ?>><span><?= minutes ?> min</span></label>
        <? } ?>
      </div>
    </fieldset>

    <button id="send" type="submit">Reservar la sala</button>
    <div id="status" role="status" aria-live="polite"></div>
  </form>
</main>
<script>
  // Phones only (Android and iPhone): the form is meant for whoever is standing at the door.
  if (!/Android|iPhone|iPod/i.test(navigator.userAgent)) {
    document.getElementById("phone").hidden = true;
    document.getElementById("desktop").hidden = false;
  }
  const form = document.getElementById("form");
  const send = document.getElementById("send");
  const status = document.getElementById("status");
  const start = document.getElementById("start");

  // Default start: now, rounded up to the next five minutes, in the phone's own time.
  const soon = new Date(Math.ceil(Date.now() / 300000) * 300000);
  start.value = new Date(soon.getTime() - soon.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  function show(kind, text) {
    status.className = kind;
    status.textContent = text;
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const title = document.getElementById("title").value.trim();
    if (!title) { show("error", "Escribe el nombre de la reunión."); document.getElementById("title").focus(); return; }
    if (!start.value) { show("error", "Elige la hora de inicio."); start.focus(); return; }
    send.disabled = true;
    send.textContent = "Reservando…";
    show("", "");
    google.script.run
      .withSuccessHandler((answer) => {
        send.disabled = false;
        send.textContent = answer.ok ? "Reservar otra vez" : "Reservar la sala";
        show(answer.ok ? "ok" : "error", answer.message);
      })
      .withFailureHandler((error) => {
        send.disabled = false;
        send.textContent = "Reservar la sala";
        show("error", "No se pudo reservar: " + error.message);
      })
      .bookRoom({
        title: title,
        guests: document.getElementById("guests").value,
        startMs: new Date(start.value).getTime(),
        minutes: Number(form.elements.minutes.value),
      });
  });
</script>
</body>
</html>`;
