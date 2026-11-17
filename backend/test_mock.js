// Runs Code.gs against in-memory fakes of the Google services:  node backend/test_mock.js
const fs = require('fs'), vm = require('vm'), path = require('path');
const sheets = {}, sent = [], P = { DEVICE_TOKEN: 'tok', TG_BOT_TOKEN: 'b', TG_CHAT_ID: '1', DASH_KEY: 'k' };
let fakeNow = Date.parse('2026-11-17T08:35:10+05:30');

function Sheet() { this.d = []; }
Sheet.prototype = {
  getLastRow() { return this.d.length; }, getMaxRows() { return 1000; }, setFrozenRows() {},
  appendRow(r) { this.d.push(r.map(String)); },
  getDataRange() { return this.getRange(1, 1, Math.max(this.d.length, 1), 20); },
  getRange(row, col, nr = 1, nc = 1) {
    const s = this;
    return {
      getDisplayValues() { const o = []; for (let i = 0; i < nr; i++) { const src = s.d[row - 1 + i] || []; const a = [];
        const w = Math.min(nc, Math.max(src.length, 1)); for (let j = 0; j < w; j++) a.push(src[col - 1 + j] ?? ''); o.push(a); } return o; },
      setValues(v) { v.forEach((r, i) => r.forEach((x, j) => { (s.d[row - 1 + i] = s.d[row - 1 + i] || [])[col - 1 + j] = String(x); })); },
      setValue(x) { this.setValues([[x]]); }, setNumberFormat() {}
    };
  }
};
const RealDate = Date;
class FakeDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(fakeNow); } static now() { return fakeNow; } }
const ctx = {
  console, Date: FakeDate,
  SpreadsheetApp: { getActiveSpreadsheet: () => ({ getSheetByName: n => sheets[n], insertSheet: n => (sheets[n] = new Sheet()), setSpreadsheetTimeZone() {} }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => P[k] ?? null, setProperty: (k, v) => { P[k] = v; },
    deleteProperty: k => { delete P[k]; }, getKeys: () => Object.keys(P) }) },
  Utilities: { formatDate(d, tz, f) {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: tz, hour12: false, year: 'numeric', month: '2-digit',
      day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }).formatToParts(d).map(x => [x.type, x.value]));
    const H = +p.hour % 24, mon = new Intl.DateTimeFormat('en-GB', { timeZone: tz, month: 'long' }).format(d);
    const map = { yyyy: p.year, MMMM: mon, MMM: mon.slice(0, 3), MM: p.month, dd: p.day, d: String(+p.day), HH: String(H).padStart(2, '0'),
      H: String(H), h: String(H % 12 || 12), mm: p.minute, m: String(+p.minute), ss: p.second, a: H < 12 ? 'AM' : 'PM' };
    return f.replace(/yyyy|MMMM|MMM|MM|dd|d|HH|H|h|mm|m|ss|a/g, k => map[k]);
  }, getUuid: () => 'u-u' },
  UrlFetchApp: { fetch: (u, o) => { sent.push(o.payload.text); return { getContentText: () => '' }; } },
  ContentService: { MimeType: { JSON: 'j' }, createTextOutput: t => ({ t, setMimeType() { return this; } }) },
  HtmlService: { createHtmlOutput: t => ({ t, setTitle() { return this; }, addMetaTag() { return this; } }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
  ScriptApp: { getProjectTriggers: () => [], newTrigger: () => new Proxy({}, { get: (t, k, r) => () => r }) },
  Logger: { log() {} }
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, 'Code.gs'), 'utf8'), ctx);

let fails = 0;
const check = (c, m) => { if (!c) { fails++; console.log('  FAIL: ' + m); } };
const post = o => JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify(o) }, parameter: {} }).t);
const rec = (id, sid, ev, kg, prev, peak, dur = 0, fl = 0) =>
  post({ token: 'tok', device: 'SCALE-01', type: 'record', rec: { id, sid, ev, kg, prev, peak, ts: Math.floor(fakeNow / 1000), dur, fl } });

ctx.setup(); sent.length = 0;
check(post({ token: 'bad', type: 'record' }).ok === false, 'bad token rejected');

check(rec(157, 40, 'NEW', 52.6, 0, 52.6).ok, 'record accepted');
console.log('--- notification ---\n' + sent[0] + '\n--------------------');
check(/Stable weight: <b>52.6 kg/.test(sent[0]) && /Record ID: 000157/.test(sent[0]) && /8:35 AM/.test(sent[0]) &&
  /17 November 2026/.test(sent[0]) && /Morning/.test(sent[0]), 'notification content');
rec(157, 40, 'NEW', 52.6, 0, 52.6);
check(sheets.Records.d.length === 2 && sent.length === 1, 'duplicate upload ignored');

fakeNow += 60000; rec(158, 40, 'ADD', 78.4, 52.6, 78.4, 70);
fakeNow += 120000; rec(159, 40, 'REMOVED', 0, 78.4, 78.4, 190);
check(sheets.Sessions.d.length === 2 && sheets.Sessions.d[1][4] === '78.4' && sheets.Sessions.d[1][5] === 'CLOSED', 'session row: peak + closed');
check(ctx.totals('2026-11-17', '2026-11-17').kg === 78.4, 'daily total counts the session once (peak)');
check(sent.length === 2, 'REMOVED is silent when normal');

fakeNow = Date.parse('2026-11-17T22:10:00+05:30');
rec(160, 41, 'NEW', 150, 0, 150, 0, 2);
check(/outside every scheduled/.test(sent[2]) && /put back/.test(sent[2]) && /CHECK/.test(sent[2]), 'unusual record flagged');
rec(161, 41, 'REMOVED', 0, 150, 150, 6);
check(/only 6 s/.test(sent[3]), 'short on-scale time flagged');

fakeNow = Date.parse('2026-11-17T23:00:00+05:30'); sent.length = 0;
post({ token: 'tok', device: 'SCALE-01', fw: '1', type: 'hb', hb: { rssi: -60, queue: 0, up: 5, kg: 0, state: 0, scale: 1, rtc: 1, vin: 12.1, ts: 1 } });
fakeNow = Date.parse('2026-11-18T08:20:00+05:30'); rec(162, 42, 'NEW', 150, 0, 150);
check(/above expected maximum of 120/.test(sent[sent.length - 1]), 'over-max flagged');
rec(163, 42, 'REMOVED', 0, 150, 150, 200);
fakeNow = Date.parse('2026-11-18T15:00:00+05:30');
ctx.checkHealth();
check(sent.some(s => /offline/.test(s)), 'offline alert');
check(sent.some(s => /Missed feeding/.test(s) && /Afternoon/.test(s)) && !sent.some(s => /Missed/.test(s) && /Morning/.test(s)), 'missed feeding alert');
const n = sent.length; ctx.checkHealth(); check(sent.length === n, 'alerts not repeated');
post({ token: 'tok', device: 'SCALE-01', fw: '1', type: 'hb', hb: { rssi: -60, queue: 2, up: 5, kg: 0, state: 0, scale: 1, rtc: 1, vin: 12.1, ts: 1 } });
check(/back online/.test(sent[sent.length - 1]), 'back-online message');

sheets.Stock.appendRow(['2026-11-16', 'COUNT', 1000, '']); sheets.Stock.appendRow(['2026-11-17', 'PURCHASE', 500, '']);
sheets.Stock.appendRow(['2026-11-18', 'COUNT', 1250, '']);
const st = ctx.stockStatus();
check(Math.abs(st.variance - (1250 - (1000 + 500 - 228.4 - 150))) < 0.01, 'stock variance = ' + st.variance);
check(/Feed store should/.test(ctx.summaryText()), 'summary text');
check(ctx.doGet({ parameter: { key: 'k' } }).t.includes('feed weighed') && ctx.doGet({ parameter: {} }).t === 'Not authorised', 'dashboard');
fs.writeFileSync(process.argv[2] || '/dev/null', ctx.doGet({ parameter: { key: 'k' } }).t);
console.log(fails ? fails + ' FAILED' : 'ALL BACKEND TESTS PASSED');
process.exit(fails ? 1 : 0);
