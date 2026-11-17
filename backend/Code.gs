/**
 * Smart feed-scale backend: Google Sheet database + Telegram notifications
 * + phone dashboard. Runs free on Google Apps Script. Setup: backend/README.md
 *
 * Script properties (Project Settings > Script properties):
 *   DEVICE_TOKEN       same string as DEVICE_TOKEN in firmware config.h
 *   TG_BOT_TOKEN       from @BotFather
 *   TG_CHAT_ID         your chat or group id
 *   DASH_KEY           password-like key for the dashboard link
 *   TG_WEBHOOK_SECRET  optional, only for /today style bot commands
 */
var TZ = 'Asia/Kolkata';
var FARM_NAME = 'Fish Farm';
var OFFLINE_AFTER_MIN = 40;     // no heartbeat for this long = offline alert
var SHORT_ON_SCALE_S = 15;      // load removed sooner than this is suspicious
var NOTIFY_REMOVED = false;     // true = also message when the load is taken off

var HEAD = {
  Records: ['UID', 'Device', 'Record ID', 'Session UID', 'Event', 'Weight kg', 'Previous kg', 'Peak kg',
    'Date', 'Time', 'Received', 'On-scale s', 'Flags', 'Slot', 'Attendant', 'Notes'],
  Sessions: ['Session UID', 'Device', 'Date', 'First time', 'Feed kg', 'Status', 'Events', 'Flags',
    'Slot', 'Attendant', 'Removed time', 'On-scale s', 'Alerts'],
  Devices: ['Device', 'Last seen', 'RSSI', 'Queue', 'Uptime s', 'Live kg', 'Scale link', 'RTC', 'Vin', 'FW', 'Alert state'],
  Schedule: ['Slot', 'Time HH:mm', 'Window +/- min', 'Attendant', 'Min kg', 'Max kg'],
  Stock: ['Date yyyy-MM-dd', 'Type (PURCHASE or COUNT)', 'kg', 'Note']
};
var FLAG_TEXT = { 1: 'never settled (average used)', 2: 'feed taken off and put back', 4: 'power cut during weighing',
  8: 'OVERLOAD', 16: 'device clock invalid, server time used' };

// ---------------------------------------------------------------- helpers
function props() { return PropertiesService.getScriptProperties(); }
function sh(name) { return SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name); }
function fmt(d, f) { return Utilities.formatDate(d, TZ, f); }
function pad(n, w) { var s = String(n); while (s.length < w) s = '0' + s; return s; }
function num(v) { var n = parseFloat(v); return isNaN(n) ? 0 : n; }
function kg(v) { return (Math.round(num(v) * 10) / 10).toFixed(1); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
function rows(name) { // data rows as display strings, without the header
  var v = sh(name).getDataRange().getDisplayValues();
  return v.slice(1).filter(function (r) { return r[0] !== ''; });
}
function flagText(fl) {
  var a = [];
  for (var b in FLAG_TEXT) if (fl & b) a.push(FLAG_TEXT[b]);
  return a.join('; ');
}

function tg(text) {
  var p = props(), token = p.getProperty('TG_BOT_TOKEN'), chat = p.getProperty('TG_CHAT_ID');
  if (!token || !chat) return;
  try {
    UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/sendMessage', {
      method: 'post', muteHttpExceptions: true,
      payload: { chat_id: chat, text: text, parse_mode: 'HTML', disable_web_page_preview: 'true' }
    });
  } catch (err) { console.error('telegram: ' + err); }
}

// ---------------------------------------------------------------- one-time setup
function setup() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  ss.setSpreadsheetTimeZone(TZ);
  for (var name in HEAD) {
    var s = ss.getSheetByName(name) || ss.insertSheet(name);
    if (s.getLastRow() === 0) {
      s.appendRow(HEAD[name]);
      s.setFrozenRows(1);
      s.getRange(1, 1, s.getMaxRows(), HEAD[name].length).setNumberFormat('@'); // keep dates/times as plain text
    }
  }
  if (sh('Schedule').getLastRow() === 1) {
    sh('Schedule').appendRow(['Morning', '08:30', '60', 'Attendant A', '20', '120']);
    sh('Schedule').appendRow(['Afternoon', '13:00', '60', 'Attendant A', '20', '120']);
    sh('Schedule').appendRow(['Evening', '17:30', '60', 'Attendant B', '20', '120']);
  }
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('checkHealth').timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger('dailySummary').timeBased().atHour(20).nearMinute(30).inTimezone(TZ).everyDays(1).create();
  tg('✅ ' + FARM_NAME + ' feed-scale backend is set up. Telegram link works.');
}

// ---------------------------------------------------------------- HTTP entry points
function doPost(e) {
  var body;
  try { body = JSON.parse(e.postData.contents); } catch (err) { return out({ ok: false, error: 'bad json' }); }

  if (body.update_id !== undefined) { // Telegram webhook (optional bot commands)
    var secret = props().getProperty('TG_WEBHOOK_SECRET');
    if (secret && e.parameter.tg === secret) handleTelegram(body);
    return HtmlService.createHtmlOutput('ok');
  }

  if (!body.token || body.token !== props().getProperty('DEVICE_TOKEN')) return out({ ok: false, error: 'auth' });
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(25000);
    if (body.type === 'record') handleRecord(body.device, body.rec);
    else if (body.type === 'hb') handleHeartbeat(body.device, body.hb, body.fw);
    else return out({ ok: false, error: 'type' });
    return out({ ok: true });
  } catch (err) {
    console.error(err);
    return out({ ok: false, error: String(err) }); // device keeps the record and retries
  } finally {
    lock.releaseLock();
  }
}

function doGet(e) {
  var key = props().getProperty('DASH_KEY');
  if (!key || e.parameter.key !== key) return HtmlService.createHtmlOutput('Not authorised');
  return HtmlService.createHtmlOutput(dashboardHtml())
    .setTitle(FARM_NAME + ' feed').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

// ---------------------------------------------------------------- schedule
function schedule() {
  return rows('Schedule').map(function (r) {
    var hm = r[1].split(':');
    return { name: r[0], minutes: num(hm[0]) * 60 + num(hm[1]), window: num(r[2]) || 60,
      attendant: r[3], min: num(r[4]), max: num(r[5]) };
  });
}
function matchSlot(date) {
  var m = num(fmt(date, 'H')) * 60 + num(fmt(date, 'm')), best = null;
  schedule().forEach(function (s) {
    var d = Math.abs(m - s.minutes);
    if (d <= s.window && (!best || d < best.d)) best = { d: d, s: s };
  });
  return best ? best.s : null;
}

// ---------------------------------------------------------------- records
function handleRecord(device, rec) {
  var S = sh('Records'), uid = device + '-' + pad(rec.id, 6);
  // duplicate upload (device retried after a lost reply): accept silently
  var last = S.getLastRow();
  if (last > 1) {
    var n = Math.min(last - 1, 400);
    var recent = S.getRange(last - n + 1, 1, n, 1).getDisplayValues();
    for (var i = 0; i < recent.length; i++) if (recent[i][0] === uid) return;
  }

  var now = new Date(), notes = [];
  var clockBad = (rec.fl & 16) || rec.ts < 1700000000 || rec.ts * 1000 > now.getTime() + 600000;
  var when = clockBad ? now : new Date(rec.ts * 1000);
  var fl = clockBad ? (rec.fl | 16) : rec.fl;
  if (fl) notes.push(flagText(fl));
  var day = fmt(when, 'yyyy-MM-dd'), sessUid = device + '-S' + pad(rec.sid, 5);

  // find or create the session row
  var T = sh('Sessions'), all = T.getDataRange().getDisplayValues(), row = -1;
  for (var r = all.length - 1; r >= 1 && r >= all.length - 200; r--) if (all[r][0] === sessUid) { row = r + 1; break; }
  var sess = row > 0 ? all[row - 1] : null;
  var slot = sess ? null : matchSlot(when);
  var slotName = sess ? sess[8] : (slot ? slot.name : ''), attendant = sess ? sess[9] : (slot ? slot.attendant : '');
  var alerts = [];

  if (rec.ev !== 'REMOVED') {
    var sl = slot || schedule().filter(function (s) { return s.name === slotName; })[0];
    if (!slotName && schedule().length) alerts.push('outside every scheduled feeding window');
    if (sl && sl.max && rec.peak > sl.max) alerts.push('above expected maximum of ' + sl.max + ' kg');
    if (sl && sl.min && rec.ev === 'NEW' && rec.kg < sl.min) alerts.push('below expected minimum of ' + sl.min + ' kg');
    if (fl & 15) alerts.push(flagText(fl & 15));
  } else if (rec.dur < SHORT_ON_SCALE_S && !(fl & 4)) {
    alerts.push('load was on the scale for only ' + rec.dur + ' s');
  }

  S.appendRow([uid, device, pad(rec.id, 6), sessUid, rec.ev, rec.kg, rec.prev, rec.peak, day, fmt(when, 'HH:mm:ss'),
    fmt(now, 'yyyy-MM-dd HH:mm:ss'), rec.dur, fl, slotName, attendant, notes.concat(alerts).join(' | ')]);

  if (!sess) {
    T.appendRow([sessUid, device, day, fmt(when, 'HH:mm:ss'), rec.peak, rec.ev === 'REMOVED' ? 'CLOSED' : 'ON SCALE', 1, fl,
      slotName, attendant, rec.ev === 'REMOVED' ? fmt(when, 'HH:mm:ss') : '', rec.ev === 'REMOVED' ? rec.dur : '',
      alerts.join(' | ')]);
  } else {
    var upd = sess.slice();
    upd[4] = Math.max(num(sess[4]), rec.peak);
    upd[6] = num(sess[6]) + 1;
    upd[7] = num(sess[7]) | fl;
    if (rec.ev === 'REMOVED') { upd[5] = 'CLOSED'; upd[10] = fmt(when, 'HH:mm:ss'); upd[11] = rec.dur; }
    if (alerts.length) upd[12] = (sess[12] ? sess[12] + ' | ' : '') + alerts.join(' | ');
    T.getRange(row, 1, 1, upd.length).setValues([upd]);
  }

  // phone notification
  var t = totals(day, day), head, lines = [];
  if (rec.ev === 'NEW') head = '🐟 <b>' + FARM_NAME + ' – Feed Measurement Recorded</b>';
  else if (rec.ev === 'ADD') head = '➕ <b>' + FARM_NAME + ' – Feed added to the same load</b>';
  else if (rec.ev === 'PARTIAL') head = '➖ <b>' + FARM_NAME + ' – Part of the load removed</b>';
  else { if (!NOTIFY_REMOVED && !alerts.length) return; head = '📤 <b>' + FARM_NAME + ' – Load removed from scale</b>'; }
  lines.push(head, '', 'Date: ' + fmt(when, 'd MMMM yyyy'), 'Time: ' + fmt(when, 'h:mm a'));
  if (rec.ev === 'NEW') lines.push('Stable weight: <b>' + kg(rec.kg) + ' kg</b>');
  else if (rec.ev === 'REMOVED') lines.push('Feed weighed in this load: <b>' + kg(rec.peak) + ' kg</b>', 'Time on scale: ' + rec.dur + ' s');
  else lines.push('Weight: ' + kg(rec.prev) + ' → <b>' + kg(rec.kg) + ' kg</b>', 'Counted for this load: ' + kg(rec.peak) + ' kg');
  lines.push('Machine ID: ' + device, 'Record ID: ' + pad(rec.id, 6));
  if (slotName) lines.push('Feeding: ' + slotName + (attendant ? ' (' + attendant + ')' : ''));
  lines.push('Status: ' + (alerts.length ? 'Recorded – CHECK' : 'Successfully recorded'));
  alerts.forEach(function (a) { lines.push('⚠️ ' + a); });
  lines.push('', 'Today so far: ' + kg(t.kg) + ' kg in ' + t.count + ' load(s)');
  tg(lines.join('\n'));
}

// ---------------------------------------------------------------- totals
function totals(fromDay, toDay) { // inclusive yyyy-MM-dd strings; feed = peak weight of each session
  var o = { kg: 0, count: 0, alerts: 0, byAttendant: {}, byDay: {}, sessions: [] };
  rows('Sessions').forEach(function (r) {
    if (r[2] < fromDay || r[2] > toDay) return;
    var w = num(r[4]);
    o.kg += w; o.count++; if (r[12]) o.alerts++;
    var a = r[9] || 'Unassigned';
    o.byAttendant[a] = (o.byAttendant[a] || 0) + w;
    o.byDay[r[2]] = (o.byDay[r[2]] || 0) + w;
    o.sessions.push(r);
  });
  return o;
}
function dayOffset(n) { return fmt(new Date(Date.now() + n * 86400000), 'yyyy-MM-dd'); }
function periodText() {
  var today = dayOffset(0), d = totals(today, today), w = totals(dayOffset(-6), today),
    m = totals(today.slice(0, 8) + '01', today);
  return { d: d, w: w, m: m };
}

// stock reconciliation: what was weighed is not automatically what was fed
function stockStatus() {
  var st = rows('Stock').map(function (r) { return { day: r[0], type: r[1].toUpperCase(), kg: num(r[2]) }; });
  var counts = st.filter(function (r) { return r.type === 'COUNT'; }).sort(function (a, b) { return a.day < b.day ? -1 : 1; });
  if (!counts.length) return null;
  function expectedAfter(c, untilDay) { // stock expected at end of untilDay, starting from count c
    var bought = st.filter(function (r) { return r.type === 'PURCHASE' && r.day > c.day && r.day <= untilDay; })
      .reduce(function (s, r) { return s + r.kg; }, 0);
    var nextDay = fmt(new Date(new Date(c.day + 'T12:00:00+05:30').getTime() + 86400000), 'yyyy-MM-dd');
    return c.kg + bought - (nextDay <= untilDay ? totals(nextDay, untilDay).kg : 0);
  }
  var lastC = counts[counts.length - 1], res = { expectedNow: expectedAfter(lastC, dayOffset(0)), lastCount: lastC };
  if (counts.length > 1) {
    var prev = counts[counts.length - 2];
    res.variance = lastC.kg - expectedAfter(prev, lastC.day); // negative = feed missing from the store
    res.prevCount = prev;
  }
  return res;
}

// ---------------------------------------------------------------- heartbeats & watchdogs
function handleHeartbeat(device, hb, fw) {
  var D = sh('Devices'), all = D.getDataRange().getDisplayValues(), row = -1;
  for (var r = 1; r < all.length; r++) if (all[r][0] === device) { row = r + 1; break; }
  var state = row > 0 ? all[row - 1][10] : '';
  if (state.indexOf('OFFLINE') >= 0) { tg('🟢 ' + device + ' is back online. Stored records are uploading.'); state = state.replace('OFFLINE', '').trim(); }
  if (!hb.scale && state.indexOf('NOSCALE') < 0) {
    tg('🔌 ' + device + ': no data from the weighing indicator (switched off, or cable unplugged/damaged).');
    state = (state + ' NOSCALE').trim();
  } else if (hb.scale && state.indexOf('NOSCALE') >= 0) {
    tg('🟢 ' + device + ': weighing indicator data is back.'); state = state.replace('NOSCALE', '').trim();
  }
  var v = [device, fmt(new Date(), 'yyyy-MM-dd HH:mm:ss'), hb.rssi, hb.queue, hb.up, hb.kg, hb.scale ? 'OK' : 'NO DATA',
    hb.rtc ? 'OK' : 'FAULT', hb.vin, fw || '', state];
  if (row > 0) D.getRange(row, 1, 1, v.length).setValues([v]); else D.appendRow(v);
}

function checkHealth() {
  var now = new Date(), today = fmt(now, 'yyyy-MM-dd'), p = props();
  // 1. devices that stopped reporting
  var D = sh('Devices'), all = D.getDataRange().getDisplayValues();
  for (var r = 1; r < all.length; r++) {
    if (!all[r][0] || all[r][10].indexOf('OFFLINE') >= 0) continue;
    var seen = new Date(all[r][1].replace(' ', 'T') + '+05:30');
    var mins = Math.round((now - seen) / 60000);
    if (mins > OFFLINE_AFTER_MIN) {
      tg('🔴 ' + all[r][0] + ' has been offline for ' + mins + ' min (power or internet). ' +
        'Weighings are still stored on the device and will upload when it reconnects.');
      D.getRange(r + 1, 11).setValue((all[r][10] + ' OFFLINE').trim());
    }
  }
  // 2. scheduled feedings with no weighing
  var nowMin = num(fmt(now, 'H')) * 60 + num(fmt(now, 'm')), done = totals(today, today).sessions;
  schedule().forEach(function (s) {
    var deadline = s.minutes + s.window, key = 'missed_' + today + '_' + s.name;
    if (nowMin <= deadline || nowMin > deadline + 360 || p.getProperty(key)) return;
    if (done.some(function (x) { return x[8] === s.name; })) return;
    p.setProperty(key, '1');
    tg('⏰ <b>Missed feeding?</b> No feed was weighed for "' + esc(s.name) + '" (due ' + pad(Math.floor(s.minutes / 60), 2) + ':' +
      pad(s.minutes % 60, 2) + ' ± ' + s.window + ' min' + (s.attendant ? ', ' + esc(s.attendant) : '') + ').');
  });
}

function summaryText() {
  var t = periodText(), L = ['📊 <b>' + FARM_NAME + ' – feed summary ' + fmt(new Date(), 'd MMM yyyy') + '</b>', '',
    'Today: <b>' + kg(t.d.kg) + ' kg</b> in ' + t.d.count + ' load(s)' + (t.d.alerts ? ', ' + t.d.alerts + ' flagged' : ''),
    'Last 7 days: ' + kg(t.w.kg) + ' kg', 'This month: ' + kg(t.m.kg) + ' kg'];
  for (var a in t.d.byAttendant) L.push('• ' + esc(a) + ': ' + kg(t.d.byAttendant[a]) + ' kg');
  var st = stockStatus();
  if (st) {
    L.push('', 'Feed store should now hold about ' + kg(st.expectedNow) + ' kg');
    if (st.variance !== undefined) L.push('Last stock count vs expected: ' + (st.variance >= 0 ? '+' : '') + kg(st.variance) + ' kg');
  }
  return L.join('\n');
}
function statusText() {
  return rows('Devices').map(function (r) {
    return (r[10].indexOf('OFFLINE') >= 0 ? '🔴 ' : '🟢 ') + r[0] + ' – last seen ' + r[1] + ', signal ' + r[2] + ' dBm, ' +
      r[3] + ' record(s) waiting, scale link ' + r[6] + ', supply ' + r[8] + ' V';
  }).join('\n') || 'No device has reported yet.';
}
function dailySummary() {
  tg(summaryText());
  var p = props(), keep = 'missed_' + dayOffset(0);
  p.getKeys().forEach(function (k) { if (k.indexOf('missed_') === 0 && k.indexOf(keep) !== 0) p.deleteProperty(k); });
}

// ---------------------------------------------------------------- optional bot commands
function handleTelegram(u) {
  var p = props(), msg = u.message;
  if (!msg || !msg.text || String(msg.chat.id) !== p.getProperty('TG_CHAT_ID')) return;
  if (num(p.getProperty('tg_last')) >= u.update_id) return; // Telegram retries
  p.setProperty('tg_last', String(u.update_id));
  var c = msg.text.split(/[ @]/)[0].toLowerCase();
  if (c === '/today' || c === '/week' || c === '/month' || c === '/summary') tg(summaryText());
  else if (c === '/status') tg(statusText());
  else tg('Commands: /today  /status');
}
function setTelegramWebhook() { // run once, after deploying, with WEBAPP_URL set in script properties
  var p = props(), secret = p.getProperty('TG_WEBHOOK_SECRET') || Utilities.getUuid().replace(/-/g, '');
  p.setProperty('TG_WEBHOOK_SECRET', secret);
  var url = p.getProperty('WEBAPP_URL') + '?tg=' + secret;
  Logger.log(UrlFetchApp.fetch('https://api.telegram.org/bot' + p.getProperty('TG_BOT_TOKEN') + '/setWebhook?url=' +
    encodeURIComponent(url)).getContentText());
}

// ---------------------------------------------------------------- dashboard
function dashboardHtml() {
  var t = periodText(), days = [], max = 1, i, h = [];
  for (i = -13; i <= 0; i++) { var d = dayOffset(i), v = totals(d, d).kg; days.push([d, v]); if (v > max) max = v; }
  h.push('<style>body{font-family:system-ui,sans-serif;margin:0;padding:16px;background:#f3f6f8;color:#13232e}' +
    'h1{font-size:20px;margin:0 0 12px}h2{font-size:15px;margin:22px 0 8px}' +
    '.c{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.k{background:#fff;border-radius:10px;padding:12px}' +
    '.k b{display:block;font-size:22px}.k span{font-size:12px;color:#5b6b76}' +
    'table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;font-size:13px}' +
    'td,th{padding:7px 8px;text-align:left;border-bottom:1px solid #e6ebee}.w{color:#b3261e}' +
    '.bar{background:#1f7a8c;height:14px;border-radius:3px;min-width:2px}.o{overflow-x:auto}</style>');
  h.push('<h1>' + esc(FARM_NAME) + ' – feed weighed</h1><div class="c">' +
    '<div class="k"><span>Today</span><b>' + kg(t.d.kg) + ' kg</b><span>' + t.d.count + ' loads</span></div>' +
    '<div class="k"><span>Last 7 days</span><b>' + kg(t.w.kg) + ' kg</b><span>' + t.w.count + ' loads</span></div>' +
    '<div class="k"><span>This month</span><b>' + kg(t.m.kg) + ' kg</b><span>' + t.m.count + ' loads</span></div></div>');
  var st = stockStatus();
  if (st) h.push('<h2>Feed store reconciliation</h2><div class="k">Expected in store now: <b>' + kg(st.expectedNow) + ' kg</b>' +
    (st.variance !== undefined ? '<span class="' + (st.variance < -5 ? 'w' : '') + '">Last count (' + st.lastCount.day +
      ') differed from expected by ' + kg(st.variance) + ' kg</span>' : '') + '</div>');
  h.push('<h2>Device</h2><div class="k">' + esc(statusText()).replace(/\n/g, '<br>') + '</div>');
  h.push('<h2>Today\'s loads</h2><div class="o"><table><tr><th>Time</th><th>kg</th><th>Feeding</th><th>Attendant</th><th>Status</th><th>Check</th></tr>');
  t.d.sessions.forEach(function (r) {
    h.push('<tr><td>' + esc(r[3]) + '</td><td><b>' + kg(r[4]) + '</b></td><td>' + esc(r[8]) + '</td><td>' + esc(r[9]) +
      '</td><td>' + esc(r[5]) + '</td><td class="w">' + esc(r[12]) + '</td></tr>');
  });
  if (!t.d.sessions.length) h.push('<tr><td colspan="6">Nothing weighed yet today.</td></tr>');
  h.push('</table></div><h2>Today by attendant</h2><table>');
  for (var a in t.d.byAttendant) h.push('<tr><td>' + esc(a) + '</td><td>' + kg(t.d.byAttendant[a]) + ' kg</td></tr>');
  h.push('</table><h2>Last 14 days</h2><table>');
  days.reverse().forEach(function (d) {
    h.push('<tr><td style="width:90px">' + d[0].slice(5) + '</td><td style="width:70px">' + kg(d[1]) +
      '</td><td><div class="bar" style="width:' + Math.round(d[1] / max * 100) + '%"></div></td></tr>');
  });
  h.push('</table>');
  return h.join('');
}
