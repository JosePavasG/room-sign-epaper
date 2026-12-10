// Google Apps Script web app: the bookings of one meeting room for the next 30 days, as JSON for the PocketCHIP door sign.
// Deploy as: Web app, "Execute as: Me", "Who has access: Anyone". The KEY below keeps strangers out.
// Run testFeed() once from the editor before deploying: it asks for calendar permission and logs what the sign will receive.
const ROOM = "Edificio Zona Franca-3-Sala Tech (6) [V]"; // exact name of the room calendar (it must be in your "Other calendars" list)
const LABEL = "SALA TECH";                               // short name shown on the sign
const KEY = "CHANGE-ME-to-a-long-random-text";
const DAYS_AHEAD = 30;

function roomEvents() {
  const calendar = CalendarApp.getCalendarsByName(ROOM)[0];
  if (!calendar) throw new Error("Room calendar not found. Add it to 'Other calendars' first: " + ROOM);
  const nameOf = (email) => email.split("@")[0].replace(/[._]/g, " ");
  const from = new Date();
  const until = new Date(from.getTime() + DAYS_AHEAD * 86400000);
  return calendar.getEvents(from, until).map((event) => {
    const organizer = event.getCreators()[0] || "";
    const guests = event.getGuestList(true).filter((guest) =>
      !guest.getEmail().endsWith("resource.calendar.google.com") &&  // skip the room itself
      guest.getEmail() !== organizer &&
      guest.getGuestStatus() !== CalendarApp.GuestStatus.NO);        // skip people who declined
    const wholeDay = event.isAllDayEvent();                          // whole-day and multi-day bookings run midnight to midnight
    return {
      title: event.getTitle() || "Reservada",
      start: (wholeDay ? event.getAllDayStartDate() : event.getStartTime()).getTime() / 1000,
      end: (wholeDay ? event.getAllDayEndDate() : event.getEndTime()).getTime() / 1000,
      organizer: nameOf(organizer),
      guests: guests.map((guest) => guest.getName() || nameOf(guest.getEmail())),
    };
  });
}

function doGet(request) {
  if (request.parameter.key !== KEY) return ContentService.createTextOutput("{}");
  return ContentService.createTextOutput(JSON.stringify({ room: LABEL, events: roomEvents() })).setMimeType(ContentService.MimeType.JSON);
}

function testFeed() {
  Logger.log(JSON.stringify(roomEvents(), null, 2));
}
