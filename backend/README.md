# Backend setup (Google Sheet + Telegram), about 20 minutes, free

The backend is one Google Sheet with a script attached. It receives records from
the scale module, stores them, sends Telegram messages and serves a phone dashboard.

## 1. Telegram bot

1. In Telegram, open **@BotFather**, send `/newbot`, choose a name. Copy the **bot token**.
2. Open your new bot and press **Start** (or add it to a group with your family/manager).
3. In a browser open `https://api.telegram.org/bot<TOKEN>/getUpdates` and note `"chat":{"id": ...}`. That number is your **chat id** (group ids are negative).

## 2. Sheet and script

1. Create a new Google Sheet, e.g. "Fish Farm Feed".
2. **Extensions → Apps Script**. Delete the sample code, paste all of `Code.gs`, save.
3. **Project Settings → Script properties**, add:

| Property | Value |
|---|---|
| `DEVICE_TOKEN` | a long random string; the same one goes into `firmware/src/config.h` |
| `TG_BOT_TOKEN` | from step 1 |
| `TG_CHAT_ID` | from step 1 |
| `DASH_KEY` | another random string; it protects the dashboard link |

4. In the editor choose the function **`setup`** and press **Run**. Approve the permissions. You should get a Telegram message, and the sheet now has the tabs Records, Sessions, Devices, Schedule, Stock.

## 3. Deploy

1. **Deploy → New deployment → Web app**. Execute as: **Me**. Who has access: **Anyone**.
2. Copy the web-app URL (ends in `/exec`) into `BACKEND_URL` in `config.h`.
3. Your dashboard is that URL plus `?key=<DASH_KEY>`. Bookmark it on your phone.

"Anyone" is required because the device cannot log in to Google. Records are
only accepted with the correct `DEVICE_TOKEN`. After changing the code later, use
**Deploy → Manage deployments → Edit → New version** so the URL stays the same.

## 4. Tell it your routine

- **Schedule** tab: one row per feeding (name, time, allowed window, attendant on duty, expected minimum and maximum kg). This drives attendant attribution, "missed feeding" alerts and "unusual weight" flags. Edit it whenever shifts change.
- **Stock** tab: add a `PURCHASE` row whenever feed is delivered and a `COUNT` row whenever the store is physically counted (weekly is enough). The summary then shows how much feed should be in the store and how far the last count was from it.

## 5. Optional: bot commands

To make `/today` and `/status` work: add script property `WEBAPP_URL` (your `/exec` URL), then run `setTelegramWebhook` once. Skip this if you only want notifications.

## Testing without hardware

```bash
node backend/test_mock.js      # logic test against fake Google services
curl -L -H 'Content-Type: application/json' \
  -d '{"token":"<DEVICE_TOKEN>","device":"SCALE-01","type":"record","rec":{"id":1,"sid":1,"ev":"NEW","kg":52.6,"prev":0,"peak":52.6,"ts":0,"dur":0,"fl":16}}' \
  '<your /exec URL>'
```

The `curl` should print `{"ok":true}`, add a row and send a Telegram message.
Delete the test rows from Records and Sessions afterwards.

## Limits

Free Google accounts allow far more than this needs (about 130 requests a day
against a 20,000/day quota). `mock` tests cover the logic; the script has not
yet been run inside a real Google account from this repository, so treat the
first deployment as a test.
