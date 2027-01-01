/* Monitor-IC-HOME page and card. Plain web component, no external files. */
const DOMAIN = "monitor_ic_home";
const COLORS = {
  white: "#FFFFFF", black: "#000000", gray: "#808080", silver: "#C0C0C0", red: "#D6001C", orange: "#FF6A13",
  yellow: "#FFD100", gold: "#D4AF37", green: "#00AE42", light_green: "#8EDB5B", blue: "#0A4BC3",
  light_blue: "#5BC2E7", purple: "#7D3AC1", pink: "#FF77B7", brown: "#7A4A26", beige: "#E8D5B5",
};
const TEXTS = {
  en: {
    idle: "Idle", preparing: "Preparing", printing: "Printing", paused: "Paused", finished: "Finished",
    cancelled: "Cancelled", stopped: "Stopped", failed: "Error", offline: "Not connected", off: "Disconnected",
    left: "left", ready: "ready at", layer: "Layer", bed: "Bed", nozzle: "Nozzle", empty: "Empty",
    light: "Light", camera: "Show camera", stop: "Stop camera", waiting: "Waiting for the camera…",
    nocam: "No picture from the camera", spools: "Spools", set: "Set spool", external: "External", slot: "Slot",
    connect: "Connect", disconnect: "Disconnect", stay: "Stay connected", leave: "Home Assistant disconnects 2 minutes after the last person leaves this page. ", limit: "The P1S accepts only about 3 connections at the same time. Bambu Studio, Bambu Handy, Home Assistant and every phone with HOME count.",
    none: "No printers yet", add: "Connect a Snapmaker U1 or a Bambu Lab printer.", addPrinter: "Add printer",
    toolhead: "Toolhead", filament: "Filament", color: "Color", other: "Other", search: "Search filament",
    send: "Send to U1", sending: "Waiting for U1…", sent: "U1 confirmed: ", choose: "Choose a filament and a color.",
    nolist: "U1 did not send its filament list yet.", close: "Close", nojob: "No active job", h: "h", m: "min",
  },
  bg: {
    idle: "Готов", preparing: "Подготовка", printing: "Печата", paused: "На пауза", finished: "Завършен",
    cancelled: "Отказан", stopped: "Спрян", failed: "Грешка", offline: "Няма връзка", off: "Изключен от Home Assistant",
    left: "остават", ready: "готов в", layer: "Слой", bed: "Маса", nozzle: "Дюза", empty: "Празно",
    light: "Светлина", camera: "Покажи камерата", stop: "Спри камерата", waiting: "Изчакване на камерата…",
    nocam: "Няма картина от камерата", spools: "Ролки", set: "Задай ролка", external: "Външна", slot: "Слот",
    connect: "Свържи", disconnect: "Прекъсни", stay: "Остани свързан", leave: "Home Assistant прекъсва връзката 2 минути след като последният излезе от страницата. ", limit: "P1S приема само около 3 връзки едновременно. Броят се Bambu Studio, Bambu Handy, Home Assistant и всеки телефон с HOME.",
    none: "Още няма принтери", add: "Свържи Snapmaker U1 или принтер на Bambu Lab.", addPrinter: "Добави принтер",
    toolhead: "Глава", filament: "Филамент", color: "Цвят", other: "Друг", search: "Търси филамент",
    send: "Изпрати към U1", sending: "Изчакване на U1…", sent: "U1 потвърди: ", choose: "Избери филамент и цвят.",
    nolist: "U1 още не е изпратил списъка с филаменти.", close: "Затвори", nojob: "Няма активен печат", h: "ч", m: "мин",
  },
};
const ICONS = {
  pin: "M16 12V4h1V2H7v2h1v8l-2 2v2h5.2v6h1.6v-6H18v-2z",
  plus: "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z",
  menu: "M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z",
  light: "M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2zM9 21h6v-2H9z",
  camera: "M17 10.5V7a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3.5l4 4v-11z",
  stop: "M6 6h12v12H6z",
  link: "M3.9 12a3.1 3.1 0 0 1 3.1-3.1h4V7H7a5 5 0 0 0 0 10h4v-1.9H7A3.1 3.1 0 0 1 3.9 12zM8 13h8v-2H8zm9-6h-4v1.9h4a3.1 3.1 0 0 1 0 6.2h-4V17h4a5 5 0 0 0 0-10z",
  close: "M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12z",
  edit: "M3 17.2V21h3.8L17.8 9.9l-3.7-3.7zM20.7 7a1 1 0 0 0 0-1.4l-2.3-2.3a1 1 0 0 0-1.4 0l-1.8 1.8 3.7 3.7z",
};
const STYLE = `
:host { display:block; color:var(--primary-text-color); font-family:var(--ha-font-family-body, Roboto, sans-serif);
  --accent-a:#19b5ff; --accent-b:#3df06a; --panel:var(--ha-card-background, var(--card-background-color, #fff));
  --line:var(--divider-color, rgba(127,127,127,.25)); --muted:var(--secondary-text-color); }
:host([page]) { min-height:100vh; background:var(--primary-background-color); }
* { box-sizing:border-box; }
button { font:inherit; color:inherit; background:none; border:0; padding:0; cursor:pointer; }
button:focus-visible, input:focus-visible { outline:2px solid var(--accent-a); outline-offset:2px; }
svg.i { width:20px; height:20px; fill:currentColor; flex:none; display:block; }
header { display:flex; align-items:center; gap:12px; height:56px; padding:0 16px; position:sticky; top:0; z-index:2;
  background:var(--app-header-background-color, var(--primary-background-color)); color:var(--app-header-text-color, inherit);
  border-bottom:1px solid var(--line); }
header .menu { width:40px; height:40px; display:grid; place-items:center; margin-left:-8px; }
header h1 { font-size:20px; font-weight:500; margin:0; }
main { display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 360px), 1fr)); gap:16px; padding:16px;
  max-width:1180px; margin:0 auto; align-items:start; }
:host(:not([page])) main { padding:0; }
.add { white-space:nowrap; display:flex; align-items:center; gap:6px; height:40px; padding:0 16px 0 12px; border-radius:20px; font-size:14px; font-weight:600;
  color:#04121f; background:linear-gradient(100deg, var(--accent-a), var(--accent-b)); }
header .add { margin-left:auto; } .empty .add { margin:20px auto 0; }
.empty { grid-column:1/-1; text-align:center; padding:64px 16px; color:var(--muted); }
.empty b { display:block; color:var(--primary-text-color); font-size:20px; font-weight:500; margin-bottom:8px; }
article { background:var(--panel); border-radius:20px; border:1px solid var(--line); overflow:hidden; }
.view { position:relative; aspect-ratio:16/9; background:#0a1020; display:grid; place-items:center; overflow:hidden; }
.view.low { aspect-ratio:auto; height:64px; background:none; border-bottom:1px solid var(--line); }
.view.low .play { background:rgba(25,181,255,.14); color:inherit; right:auto; left:18px; }
.view img { position:absolute; inset:0; width:100%; height:100%; object-fit:contain; }
.view img.job { object-fit:contain; padding:16px; }
.view img[hidden] { display:none; }
.view .hint { color:#aab6cc; font-size:14px; }
.view .play { position:absolute; right:12px; bottom:12px; display:flex; gap:8px; align-items:center; height:40px; padding:0 14px;
  border-radius:20px; background:rgba(6,12,28,.78); color:#fff; font-size:14px; }
.body { padding:16px 18px 18px; }
.top { display:flex; align-items:center; gap:14px; }
.top h2 { font-size:20px; font-weight:600; margin:0; line-height:1.25; }
.state { display:flex; align-items:center; gap:8px; margin-top:2px; font-size:15px; color:var(--muted); }
.dot { width:9px; height:9px; border-radius:50%; background:currentColor; flex:none; }
.printing { color:#12a4ea; } .preparing { color:#12a4ea; } .paused { color:#e39a00; } .failed { color:#e5484d; }
.finished { color:#1fae55; } .idle { color:#1fae55; } .cancelled, .stopped, .offline, .off { color:var(--muted); }
.ring { position:relative; width:76px; height:76px; margin-left:auto; flex:none; }
.ring svg { width:100%; height:100%; transform:rotate(-90deg); }
.ring circle { fill:none; stroke-width:7; }
.ring .bg { stroke:var(--line); } .ring .fg { stroke-linecap:round; transition:stroke-dashoffset .6s; }
.ring b { position:absolute; inset:0; display:grid; place-items:center; font-size:18px; font-weight:600; font-variant-numeric:tabular-nums; }
.job { margin-top:12px; }
.job .name { font-size:15px; overflow-wrap:anywhere; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.job .time { color:var(--muted); font-size:14px; margin-top:2px; font-variant-numeric:tabular-nums; }
.alert { margin-top:12px; padding:10px 12px; border-radius:12px; background:rgba(229,72,77,.13); font-size:14px; overflow-wrap:anywhere; }
.temps { display:flex; flex-wrap:wrap; gap:6px 18px; margin-top:12px; font-size:14px; color:var(--muted); font-variant-numeric:tabular-nums; }
.temps b { color:var(--primary-text-color); font-weight:600; }
.line { display:flex; align-items:center; justify-content:space-between; margin:18px 0 8px; min-height:36px; }
.line h3 { font-size:15px; font-weight:600; margin:0; }
.link { display:flex; align-items:center; gap:6px; font-size:14px; font-weight:500; height:36px; padding:0 14px; border-radius:18px;
  background:rgba(25,181,255,.14); }
.spools { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:8px; }
.spool { display:flex; align-items:center; gap:10px; text-align:left; padding:10px; border-radius:14px; border:1px solid var(--line); min-width:0; min-height:60px; }
.roll { width:34px; height:34px; border-radius:50%; flex:none; position:relative; border:1px solid rgba(127,127,127,.55); background:var(--c, transparent); }
.roll::after { content:""; position:absolute; inset:11px; border-radius:50%; background:var(--panel); border:1px solid rgba(127,127,127,.55); }
.roll.none { border-style:dashed; }
.spool span { min-width:0; } .spool small { display:block; color:var(--muted); font-size:12px; font-variant-numeric:tabular-nums; }
.spool em { display:block; font-style:normal; font-size:14px; line-height:1.25; overflow-wrap:anywhere; }
.actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:16px; }
.toggle { display:flex; align-items:center; gap:8px; height:44px; padding:0 16px; border-radius:22px; border:1px solid var(--line); font-size:14px; }
.toggle[aria-pressed=true] { background:linear-gradient(100deg, var(--accent-a), var(--accent-b)); color:#04121f; border-color:transparent; font-weight:600; }
.toggle:disabled { opacity:.45; cursor:default; }
.note { color:var(--muted); font-size:13px; line-height:1.4; margin:12px 0 0; }
[hidden] { display:none !important; }
dialog { border:0; padding:0; margin:auto; width:min(100vw, 480px); max-height:92vh; border-radius:24px; color:var(--primary-text-color);
  background:var(--panel); overflow:hidden; }
dialog[open] { display:flex; flex-direction:column; }
dialog::backdrop { background:rgba(0,8,20,.6); }
@media (max-width:520px) { dialog { margin:auto 0 0; max-width:100vw; border-radius:24px 24px 0 0; } main { padding:12px; gap:12px; }
  header h1 { white-space:nowrap; } header .add { width:40px; padding:0; justify-content:center; } header .add span { display:none; } }
.dh { display:flex; align-items:center; justify-content:space-between; padding:16px 18px 4px; }
.dh h2 { margin:0; font-size:20px; font-weight:600; } .dh button { width:44px; height:44px; display:grid; place-items:center; margin-right:-10px; }
.db { padding:0 18px; overflow:auto; }
.db h3 { font-size:14px; font-weight:600; margin:14px 0 8px; }
.heads { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; }
.heads button { display:grid; justify-items:center; gap:6px; padding:10px 4px; border-radius:14px; border:1px solid var(--line); font-size:13px; }
.on { border-color:var(--accent-a) !important; box-shadow:inset 0 0 0 1px var(--accent-a); background:rgba(25,181,255,.1); }
input[type=search] { width:100%; height:44px; border-radius:12px; border:1px solid var(--line); background:transparent; color:inherit; font-size:16px; padding:0 14px; }
.list { margin-top:8px; max-height:190px; overflow:auto; border:1px solid var(--line); border-radius:12px; }
.list button { display:block; width:100%; text-align:left; padding:12px 14px; font-size:15px; border-bottom:1px solid var(--line); }
.list button:last-child { border-bottom:0; } .list p { margin:0; padding:14px; color:var(--muted); font-size:14px; }
.list .on { box-shadow:none; font-weight:600; }
.colors { display:grid; grid-template-columns:repeat(auto-fill, minmax(44px, 1fr)); gap:8px; justify-items:center; }
.colors button, .colors label { width:40px; height:40px; border-radius:50%; border:1px solid rgba(127,127,127,.6); position:relative; cursor:pointer; }
.colors .on { box-shadow:0 0 0 2px var(--panel), 0 0 0 4px var(--accent-a) !important; }
.colors label { background:conic-gradient(red, yellow, lime, aqua, blue, magenta, red); overflow:hidden; }
.colors input { position:absolute; inset:0; opacity:0; width:100%; height:100%; cursor:pointer; }
.df { padding:12px 18px calc(16px + env(safe-area-inset-bottom)); }
.df p { margin:0 0 10px; font-size:14px; min-height:20px; color:var(--muted); } .df p.bad { color:#e5484d; } .df p.good { color:#1fae55; }
.send { width:100%; height:50px; border-radius:25px; font-size:16px; font-weight:600; color:#04121f; background:linear-gradient(100deg, var(--accent-a), var(--accent-b)); }
.send:disabled { opacity:.45; cursor:default; }
@media (prefers-reduced-motion:reduce) { * { transition:none !important; } }
`;

const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && key !== "list") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((child) => child != null));
  return node;
};
const icon = (name) => {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "i");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", ICONS[name]);
  svg.append(path);
  return svg;
};
const known = (state) => state && state.state !== "unknown" && state.state !== "unavailable";
const isColor = (value) => /^#[0-9A-F]{6}$/i.test(value || "");

/** All entities of one printer, found by what they are and not by their names. */
function findPrinters(hass) {
  const printers = new Map();
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || !entity.device_id || !hass.states[entity.entity_id]) continue;
    if (!printers.has(entity.device_id)) printers.set(entity.device_id, { id: entity.device_id, spools: [], nozzles: [] });
    const printer = printers.get(entity.device_id);
    const key = entity.translation_key;
    if (["toolhead", "slot", "external_spool"].includes(key)) printer.spools.push(entity.entity_id);
    else if (key === "nozzle" || key === "nozzle_number") printer.nozzles.push(entity.entity_id);
    else printer[key] = entity.entity_id;
  }
  const order = new Intl.Collator("en", { numeric: true });
  for (const printer of printers.values()) {
    const device = hass.devices?.[printer.id];
    printer.name = device?.name_by_user || device?.name || "";
    printer.nozzles.sort(order.compare);
    // AMS, AMS HT, external spool
    const place = (id) => (hass.states[id].attributes.slot || "").replace(/^HT/, "Y").replace(/^EXT$/, "Z");
    printer.spools.sort((a, b) => order.compare(place(a), place(b)));
  }
  return [...printers.values()].sort((a, b) => order.compare(a.name, b.name));
}

class PrinterCard {
  constructor(page, printer) {
    this.page = page;
    this.watching = false;
    this.camera = el("img", { alt: "", hidden: true });
    this.picture = el("img", { alt: "", className: "job", hidden: true });
    this.hint = el("span", { className: "hint" });
    this.play = el("button", { className: "play", onclick: () => this.watch(!this.watching) });
    this.view = el("div", { className: "view" }, this.picture, this.hint, this.camera, this.play);
    this.title = el("h2");
    this.state = el("div", { className: "state" });
    this.percent = el("b");
    this.ring = el("div", { className: "ring" });
    this.ring.innerHTML = '<svg viewBox="0 0 76 76"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#19b5ff"/><stop offset="1" stop-color="#3df06a"/></linearGradient></defs><circle class="bg" cx="38" cy="38" r="33"/><circle class="fg" cx="38" cy="38" r="33" stroke="url(#g)" stroke-dasharray="207.35" stroke-dashoffset="207.35"/></svg>';
    this.ring.append(this.percent);
    this.job = el("div", { className: "name" });
    this.time = el("div", { className: "time" });
    this.jobBox = el("div", { className: "job" }, this.job, this.time);
    this.alert = el("div", { className: "alert", role: "status" });
    this.temps = el("div", { className: "temps" });
    this.spoolTitle = el("h3");
    this.setButton = el("button", { className: "link", onclick: () => page.openSpool(this.printer) });
    this.spoolLine = el("div", { className: "line" }, this.spoolTitle, this.setButton);
    this.spools = el("div", { className: "spools" });
    this.light = el("button", { className: "toggle", onclick: () => this.toggle(this.printer.chamber_light, "light") });
    this.link = el("button", { className: "toggle", onclick: () => this.toggle(this.printer.connection, "switch") });
    this.stay = el("button", { className: "toggle", onclick: () => this.toggle(this.printer.stay_connected, "stay") });
    this.note = el("p", { className: "note" });
    this.root = el("article", {},
      this.view,
      el("div", { className: "body" },
        el("div", { className: "top" }, el("div", {}, this.title, this.state), this.ring),
        this.jobBox, this.alert, this.temps, this.spoolLine, this.spools,
        el("div", { className: "actions" }, this.light, this.link, this.stay), this.note));
    this.printer = printer;
  }

  toggle(entityId, domain) {
    const on = this.page.hass.states[entityId]?.state === "on";
    if (domain === "switch" && on) this.watch(false);
    this.page.hass.callService(domain === "stay" ? "switch" : domain, on ? "turn_off" : "turn_on", {}, { entity_id: entityId });
  }

  watch(on) {
    this.watching = on;
    clearTimeout(this.timer);
    if (on) this.nextFrame();
    else {
      this.camera.hidden = true;
      this.camera.removeAttribute("src");
      this.failed = false;
    }
    this.update(this.printer);
  }

  /** Single pictures, so that the camera is free again shortly after the page is left. */
  nextFrame() {
    const state = this.page.hass.states[this.printer.camera];
    const address = state?.attributes.entity_picture;
    if (!this.watching || !this.page.isConnected) return;
    if (!address || document.hidden) {
      this.timer = setTimeout(() => this.nextFrame(), 1500);
      return;
    }
    const frame = new Image();
    const done = (shown) => {
      if (!this.watching) return;
      this.failed = !shown;
      if (shown) this.camera.src = frame.src;
      this.camera.hidden = !shown;
      this.update(this.printer);
      this.timer = setTimeout(() => this.nextFrame(), shown ? 1000 : 4000);
    };
    frame.onload = () => done(true);
    frame.onerror = () => done(false);
    frame.src = address + (address.includes("?") ? "&" : "?") + "_=" + Date.now();
  }

  update(printer) {
    this.printer = printer;
    const { hass } = this.page;
    const t = this.page.texts;
    const at = (id) => hass.states[id];
    const value = (id) => (known(at(id)) ? at(id).state : null);
    const wanted = !printer.connection || at(printer.connection)?.state !== "off";
    const state = value(printer.status) || (wanted ? "offline" : "off");
    const online = state !== "offline" && state !== "off";
    const active = state === "printing" || state === "paused" || state === "preparing";

    this.title.textContent = printer.name;
    this.state.className = `state ${state}`;
    this.state.replaceChildren(el("span", { className: "dot" }), t[state] || state);
    const progress = value(printer.progress);
    this.ring.hidden = progress === null || !online || state === "idle";
    this.percent.textContent = `${Math.floor(Number(progress))}%`;
    this.ring.querySelector(".fg").style.strokeDashoffset = 207.35 * (1 - Number(progress) / 100);

    this.job.textContent = value(printer.job)?.replace(/^.*\//, "").replace(/\.(gcode|3mf)$/gi, "") || t.nojob;
    const times = [];
    const minutes = value(printer.remaining);
    if (active && minutes !== null) {
      const total = Math.round(Number(minutes));
      const hours = Math.floor(total / 60);
      times.push(`${hours ? `${hours} ${t.h} ` : ""}${total % 60} ${t.m} ${t.left}`);
      const end = new Date(Date.now() + total * 60000);
      times.push(`${t.ready} ${end.toLocaleTimeString(hass.language, { hour: "2-digit", minute: "2-digit" })}`);
    }
    if (value(printer.layer)) times.push(`${t.layer} ${value(printer.layer)}${value(printer.total_layers) ? ` / ${value(printer.total_layers)}` : ""}`);
    this.time.textContent = times.join(" · ");
    this.jobBox.hidden = !online;
    this.alert.textContent = value(printer.message) || "";
    this.alert.hidden = !value(printer.message);

    const temps = [];
    const degrees = (id) => `${Math.round(Number(value(id)))}°`;
    printer.nozzles.forEach((id, index) => {
      if (value(id) !== null) temps.push(el("span", {}, `${t.nozzle}${printer.nozzles.length > 1 ? ` ${index + 1}` : ""} `, el("b", {}, degrees(id))));
    });
    if (value(printer.bed) !== null) temps.push(el("span", {}, `${t.bed} `, el("b", {}, degrees(printer.bed))));
    this.temps.replaceChildren(...temps);
    this.temps.hidden = !temps.length;

    this.spoolTitle.textContent = t.spools;
    this.setButton.hidden = !printer.set_filament || !online;
    this.setButton.replaceChildren(icon("edit"), t.set);
    // Buttons are only built again when something changed, otherwise a tap could get lost.
    const shown = JSON.stringify([hass.language, online, printer.spools.map((id) => [id, at(id).state, at(id).attributes])]);
    if (this.shown !== shown) {
      this.shown = shown;
      this.spools.replaceChildren(...printer.spools.map((id) => this.spool(at(id), id, printer)));
    }
    this.spoolLine.hidden = this.spools.hidden = !online || !printer.spools.length;

    const lit = at(printer.chamber_light);
    this.light.hidden = !lit || !online;
    this.light.setAttribute("aria-pressed", lit?.state === "on");
    this.light.replaceChildren(icon("light"), t.light);
    this.link.hidden = !printer.connection;
    this.link.setAttribute("aria-pressed", wanted);
    this.link.replaceChildren(icon("link"), wanted ? t.disconnect : t.connect);
    this.note.hidden = !printer.connection;
    const stays = at(printer.stay_connected)?.state === "on";
    this.stay.hidden = !printer.stay_connected || !wanted;
    this.stay.setAttribute("aria-pressed", stays);
    this.stay.replaceChildren(icon("pin"), t.stay);
    this.note.textContent = (wanted && printer.stay_connected && !stays ? t.leave : "") + t.limit;

    if (this.watching && !online) { this.watch(false); return; }
    const picture = at(printer.job_picture)?.attributes.entity_picture;
    const showJob = Boolean(picture && value(printer.job) && online);
    if (showJob) {
      const address = `${picture}${picture.includes("?") ? "&" : "?"}t=${encodeURIComponent(at(printer.job_picture).state)}`;
      if (this.picture.getAttribute("src") !== address) {
        this.picture.onerror = () => { this.picture.hidden = true; this.picture.dataset.bad = "1"; };
        this.picture.onload = () => { delete this.picture.dataset.bad; this.update(this.printer); };
        this.picture.src = address;
      }
    }
    this.picture.hidden = !showJob || this.watching || Boolean(this.picture.dataset.bad) || !this.picture.complete;
    this.hint.textContent = this.watching ? (this.failed ? t.nocam : this.camera.hidden ? t.waiting : "") : this.picture.hidden && !online ? t[state] : "";
    this.play.hidden = !printer.camera || !online;
    this.play.replaceChildren(icon(this.watching ? "stop" : "camera"), this.watching ? t.stop : t.camera);
    this.view.classList.toggle("low", !this.watching && this.picture.hidden);
    this.view.hidden = !online || (!printer.camera && !showJob);
  }

  spool(state, id, printer) {
    const t = this.page.texts;
    const { slot, color, brand, material, variant } = state.attributes;
    const filled = known(state);
    const roll = el("span", { className: `roll${filled ? "" : " none"}` });
    if (filled && isColor(color)) roll.style.setProperty("--c", color);
    const label = slot === "EXT" ? t.external : printer.set_filament ? `${t.toolhead} ${slot}` : slot?.startsWith("HT") ? `AMS HT ${slot.slice(2)}` : `${t.slot} ${slot}`;
    const name = filled ? [material, variant].filter(Boolean).join(" ") || state.state : t.empty;
    return el("button", {
      className: "spool",
      title: filled ? state.state : t.empty,
      onclick: () => (printer.set_filament ? this.page.openSpool(printer, slot) : this.page.moreInfo(id)),
    }, roll, el("span", {}, el("small", {}, label + (filled && brand && brand !== "Generic" ? ` · ${brand}` : "")), el("em", {}, name)));
  }
}

class MonitorIcHome extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.cards = new Map();
    this.main = el("main");
    this.dialog = el("dialog", { onclose: () => { this.choice = null; } });
    this.dialog.addEventListener("click", (event) => { if (event.target === this.dialog) this.dialog.close(); });
    this.shadowRoot.append(el("style", {}, STYLE), this.main, this.dialog);
    this.onVisibility = () => this.presence();
  }

  connectedCallback() {
    document.addEventListener("visibilitychange", this.onVisibility);
    this.presence();
  }

  /** Tells Home Assistant that somebody is looking; it frees the Bambu printers afterwards. */
  presence() {
    const here = this.isConnected && !document.hidden && Boolean(this._hass?.connection?.subscribeMessage);
    if (here && !this.leave) {
      const entered = this._hass.connection.subscribeMessage(() => {}, { type: `${DOMAIN}/watch` });
      entered.catch(() => { this.leave = null; });
      this.leave = () => entered.then((end) => end()).catch(() => {});
    } else if (!here && this.leave) {
      this.leave();
      this.leave = null;
    }
  }

  disconnectedCallback() {
    document.removeEventListener("visibilitychange", this.onVisibility);
    this.presence();
    for (const card of this.cards.values()) card.watch(false);
    if (this.dialog.open) this.dialog.close();
  }

  setConfig(config) { this.config = config; }
  getCardSize() { return 8; }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }

  set panel(_panel) {
    if (this.header) return;
    this.setAttribute("page", "");
    this.addButton = this.newAddButton();
    this.header = el("header", {}, el("button", {
      className: "menu",
      ariaLabel: "Menu",
      onclick: () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })),
    }, icon("menu")), el("h1", {}, "Monitor-IC-HOME"), this.addButton);
    this.main.before(this.header);
    this.narrow = this._narrow;
    if (this._hass) this.drawAddButton(this.addButton);
  }

  set narrow(value) {
    this._narrow = value;
    if (this.header) this.header.firstChild.hidden = !value;
  }

  set hass(hass) {
    const before = this._hass;
    this._hass = hass;
    if (!before) this.presence();
    const ours = (source) => Object.values(source?.entities || {}).filter((e) => e.platform === DOMAIN);
    if (before && before.entities === hass.entities && before.devices === hass.devices && before.language === hass.language
      && ours(hass).every((e) => before.states[e.entity_id] === hass.states[e.entity_id])) return;
    this.texts = TEXTS[(hass.language || "").startsWith("bg") ? "bg" : "en"];
    this.render();
  }

  get hass() { return this._hass; }

  newAddButton() {
    return el("button", { className: "add", hidden: true, onclick: () => {
      // Opens the setup of Home Assistant, where the address and the Access Code are entered.
      history.pushState(null, "", `/config/integrations/dashboard/add?domain=${DOMAIN}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } });
  }

  drawAddButton(button) {
    if (!button) return;
    button.hidden = !this._hass.user?.is_admin;
    if (button.title !== this.texts.addPrinter) {
      button.title = this.texts.addPrinter;
      button.ariaLabel = this.texts.addPrinter;
      button.replaceChildren(icon("plus"), el("span", {}, this.texts.addPrinter));
    }
  }

  render() {
    this.drawAddButton(this.addButton);
    let printers = findPrinters(this._hass);
    if (this.config?.device) printers = printers.filter((p) => p.id === this.config.device || p.name === this.config.device);
    for (const [id, card] of this.cards) {
      if (!printers.some((p) => p.id === id)) { card.watch(false); card.root.remove(); this.cards.delete(id); }
    }
    this.blank?.remove();
    for (const printer of printers) {
      if (!this.cards.has(printer.id)) {
        const card = new PrinterCard(this, printer);
        this.cards.set(printer.id, card);
        this.main.append(card.root);
      }
      this.cards.get(printer.id).update(printer);
    }
    if (!printers.length) {
      this.blank = el("div", { className: "empty" }, el("b", {}, this.texts.none), this.texts.add);
      const button = this.newAddButton();
      this.drawAddButton(button);
      this.blank.append(button);
      this.main.append(this.blank);
    }
    if (this.choice) {
      const printer = printers.find((p) => p.id === this.choice.printer.id);
      const shown = JSON.stringify(printer && [...printer.spools, printer.set_filament].map((id) => [this._hass.states[id]?.state, this._hass.states[id]?.attributes]));
      if (this.choice.shown !== shown) {
        this.choice.shown = shown;
        this.drawSpool(printer);
      }
    }
  }

  moreInfo(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  openSpool(printer, head = "1") {
    const t = this.texts;
    this.choice = { printer, filament: null, color: null, busy: false, message: "", kind: "" };
    this.heads = el("div", { className: "heads" });
    this.search = el("input", { type: "search", placeholder: t.search, ariaLabel: t.search, oninput: () => this.drawList() });
    this.list = el("div", { className: "list" });
    this.colors = el("div", { className: "colors" });
    this.message = el("p", { role: "status" });
    this.send = el("button", { className: "send", onclick: () => this.sendSpool() });
    this.dialog.replaceChildren(
      el("div", { className: "dh" }, el("h2", {}, t.set), el("button", { ariaLabel: t.close, onclick: () => this.dialog.close() }, icon("close"))),
      el("div", { className: "db" }, this.heads, el("h3", {}, t.filament), this.search, this.list, el("h3", {}, t.color), this.colors),
      el("div", { className: "df" }, this.message, this.send));
    this.chooseHead(head);
    this.dialog.showModal();
  }

  chooseHead(head) {
    const { choice } = this;
    choice.head = head;
    const state = this._hass.states[choice.printer.spools.find((id) => this._hass.states[id].attributes.slot === head)];
    if (state && isColor(state.attributes.color)) choice.color = state.attributes.color.toUpperCase();
    choice.message = "";
    const select = choice.printer.set_toolhead;
    if (this._hass.states[select]?.state !== head)
      this._hass.callService("select", "select_option", { option: head }, { entity_id: select });
    this.drawSpool(choice.printer);
  }

  drawSpool(printer) {
    const { choice, texts: t } = this;
    if (!printer) { this.dialog.close(); return; }
    choice.printer = printer;
    this.heads.replaceChildren(...printer.spools.map((id) => {
      const state = this._hass.states[id];
      const roll = el("span", { className: `roll${known(state) ? "" : " none"}` });
      if (known(state) && isColor(state.attributes.color)) roll.style.setProperty("--c", state.attributes.color);
      const { slot } = state.attributes;
      return el("button", { className: slot === choice.head ? "on" : "", onclick: () => this.chooseHead(slot) }, roll, `${t.toolhead} ${slot}`);
    }));
    this.drawList();
    const swatch = (name, color) => {
      const button = el("button", { className: choice.color === color ? "on" : "", title: name, ariaLabel: name, onclick: () => this.chooseColor(color) });
      button.style.background = color;
      return button;
    };
    const names = this._hass.states[printer.set_color];
    const label = (key) => (names && this._hass.formatEntityState ? this._hass.formatEntityState(names, key) : key);
    const custom = el("input", { type: "color", ariaLabel: t.other, value: (choice.color || "#808080").toLowerCase(), onchange: (event) => this.chooseColor(event.target.value.toUpperCase()) });
    const listed = Object.values(COLORS);
    const extra = choice.color && !listed.includes(choice.color) ? [swatch(choice.color, choice.color)] : [];
    this.colors.replaceChildren(...extra, ...Object.entries(COLORS).map(([key, color]) => swatch(label(key), color)), el("label", { title: t.other }, custom));
    this.drawFooter();
  }

  drawList() {
    const { choice, texts: t } = this;
    const options = this._hass.states[choice.printer.set_filament]?.attributes.options || [];
    const words = this.search.value.toLowerCase().split(/\s+/).filter(Boolean);
    const found = options.filter((name) => words.every((word) => name.toLowerCase().includes(word)));
    if (choice.filament && !options.includes(choice.filament)) choice.filament = null;
    const scroll = this.list.scrollTop;
    this.list.replaceChildren(...(found.length ? found.map((name) => el("button", {
      className: name === choice.filament ? "on" : "",
      onclick: () => { choice.filament = name; choice.message = ""; this.drawList(); this.drawFooter(); },
    }, name)) : [el("p", {}, options.length ? "—" : t.nolist)]));
    this.list.scrollTop = scroll;
  }

  chooseColor(color) {
    this.choice.color = color;
    this.choice.message = "";
    this.drawSpool(this.choice.printer);
  }

  drawFooter() {
    const { choice, texts: t } = this;
    const ready = Boolean(choice.filament && choice.color);
    this.message.className = choice.kind;
    this.message.textContent = choice.message || (ready ? `${t.toolhead} ${choice.head}: ${choice.filament}` : t.choose);
    if (!choice.message) this.message.className = "";
    this.send.disabled = !ready || choice.busy;
    this.send.textContent = choice.busy ? t.sending : t.send;
  }

  async sendSpool() {
    const { choice } = this;
    const target = choice.printer.spools.find((id) => this._hass.states[id].attributes.slot === choice.head);
    const color = [1, 3, 5].map((start) => parseInt(choice.color.slice(start, start + 2), 16));
    Object.assign(choice, { busy: true, message: "", kind: "" });
    this.drawFooter();
    try {
      await this._hass.callService(DOMAIN, "set_spool", { filament: choice.filament, color }, { entity_id: target }, false);
      Object.assign(choice, { message: this.texts.sent + choice.filament, kind: "good" });
    } catch (error) {
      Object.assign(choice, { message: error?.message || String(error), kind: "bad" });
    }
    choice.busy = false;
    if (this.choice === choice) this.drawFooter();
  }
}

class MonitorIcHomeCard extends MonitorIcHome {
  static getStubConfig() { return {}; }
}

if (!customElements.get("monitor-ic-home-page")) {
  customElements.define("monitor-ic-home-page", MonitorIcHome);
  customElements.define("monitor-ic-home-card", MonitorIcHomeCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "monitor-ic-home-card", name: "Monitor-IC-HOME", description: "3D printers: camera, progress and spools", preview: true });
}
