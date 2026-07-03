# Withings Body Composition Smoother

A tiny, local, open-source web app that pulls your **body-composition data** from
[Withings](https://www.withings.com/) (weight, body fat, fat mass, muscle mass,
lean mass, hydration, bone mass, visceral fat) and smooths out the day-to-day
noise with an adjustable **rolling average** — so you see the real trend instead
of the water-weight wobble.

Because a smart scale is a noisy sensor, this treats each reading that way: it
shows the *trend* underneath, splits your weight change into fat vs. lean, cross-
checks the scale's muscle estimate, projects toward a goal, and scores how much
to trust the latest reading.

- 🔒 **Runs entirely on your computer.** Your data goes from Withings straight
  to your browser — no server in the middle, no account, no tracking.
- 📊 **Every metric your scale reports**, each with a raw value, a smoothed
  value, and a 30-day trend. Body-composition metrics are smoothed more heavily
  than weight because they're noisier.
- 🧱 **Composition view.** See fat / muscle / lean stacked in one chart (stack
  height = total weight), or switch back to any single metric on its own.
- 🎚️ **Interactive.** Pick a metric, choose a time range (1M → 10Y / All),
  drag a slider to change the smoothing window, switch *centered* / *trailing* /
  *EMA*, and toggle kg / lb.
- 🧠 **Analytics.** Fat-vs-lean split of your weight change, weekly rate, goal
  date projection, and a per-reading confidence score.
- 🧰 **Newbie-friendly.** Download the Mac app, or run from source (Python /
  Docker). A demo mode lets you try it instantly with no account.

---

## Install on Mac (easiest — no Python needed)

1. Go to the [**Releases**](../../releases) page and download the latest
   `WithingsWeightSmoother-macos-*.zip` (pick `arm64` for Apple Silicon / M-series
   Macs, `x86_64` for older Intel Macs).
2. Unzip it and drag **Withings Weight Smoother.app** to your Applications folder.
3. **First launch:** because the app isn't signed by an Apple-registered developer,
   macOS will refuse to open it on a normal double-click. Instead, **right-click the
   app → Open**, then click **Open** in the dialog. You only need to do this once.
4. A ⚖︎ icon appears in your menu bar and the dashboard opens in your browser. Use
   the menu-bar icon to re-open the dashboard or quit.

On first run the app shows a short **setup screen** to paste your Withings API
keys (Step 1 below) — no file editing required. Keys and login tokens are stored
privately in `~/Library/Application Support/WithingsWeightSmoother/`.

> Prefer to run from source, use another OS, or use Docker? See
> [Run from source](#run-from-source) further down.

---

## Try it first (30 seconds, no account)

Want to see what it looks like before committing? Run it in **demo mode** with
synthetic data:

```bash
pip install -r requirements.txt
WITHINGS_DEMO=1 python app.py
```

Open <http://localhost:8080> and explore. When you're ready for your real data,
follow the steps below.

---

## Step 1 — Get your Withings API keys (one-time, ~5 minutes)

To read your own data you need your own free Withings developer app. (This can't
be shared — API secrets must never live in open-source code, so everyone runs it
with their own keys.)

1. Go to the **Withings Developer Dashboard**: <https://developer.withings.com/dashboard/>
   and sign in with your normal Withings account.
2. Create a new application. When asked what kind, choose the option for a
   **public / “I want to develop an app” cloud application** (not a partner
   integration).
3. Fill in the details (any name and description are fine). For the
   **Registered URLs / Callback URL**, enter exactly:

   ```
   http://localhost:8080/callback
   ```

4. After saving, copy your **Client ID** and **Client Secret**. In the Mac app
   you'll paste them into the setup screen on first launch; from source you put
   them in `.env` (Step 3).

> 💡 The callback URL must match *character-for-character*.

---

<a id="run-from-source"></a>

## Run from source

Prefer source, another OS, or Docker? These steps set it up. *(If you installed
the Mac app above, ignore this section — it bundles Python and shows the
key-entry screen for you.)*

### Step 2 — Download this app

If you have `git`:

```bash
git clone <this-repo-url>
cd withings_analytics
```

Or click **Code → Download ZIP** on the repo page, unzip it, and open a terminal
in that folder.

---

### Step 3 — Add your keys

Copy the example config file and open it in any text editor:

```bash
cp .env.example .env
```

Paste your Client ID and Client Secret into `.env`:

```
WITHINGS_CLIENT_ID=paste_your_client_id
WITHINGS_CLIENT_SECRET=paste_your_client_secret
```

Save the file. (`.env` is git-ignored, so your secrets stay private.)

---

### Step 4 — Run it

Pick **one** of these.

### Option A — Python (no Docker)

Requires Python 3.9 or newer ([python.org/downloads](https://www.python.org/downloads/)).

```bash
pip install -r requirements.txt
python app.py
```

### Option B — Docker

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up
```

Either way, you'll see:

```
Withings Body Composition Smoother running at http://localhost:8080
```

---

### Step 5 — Open it & connect

1. Open **<http://localhost:8080>** in your browser.
2. Click **Connect Withings** and approve access on the Withings page.
3. You'll bounce back to the app and see your dashboard. 🎉

Your login is saved locally (in `data/tokens.json`) so you won't reconnect every
time. Click **Disconnect** to remove it.

---

## What you get

**Trend cards** — every metric your scale reports, showing the smoothed value,
the raw latest reading, and the 30-day trend (green = moving the good way):

| Metric | Withings type | Smoothed by default |
| --- | --- | --- |
| Weight | 1 | 7 days |
| Body Fat % | 6 | 14 days |
| Fat Mass | 8 | 14 days |
| Muscle Mass | 76 | 14 days |
| Lean / Fat-Free Mass | 5 | 14 days |
| Bone Mass | 88 | 30 days |
| Hydration | 77 | 30 days |
| Visceral Fat | 170 | 30 days |
| **Derived Lean** *(computed)* | weight × (1 − fat %) | 14 days |

**Analytics (last 30 days)** — weight / fat / lean / muscle change, weekly rate,
and how your weight change splits into fat vs. lean tissue.

**Goal projection** — enter a target weight and get an estimated date based on
your recent smoothed trend.

**Reading confidence** — scores your latest weigh-in (High / Medium / Low) by how
far it sits from your trend and whether it was taken near your usual time. When
it's low, trust the line, not the dot.

**Navy body-fat calibration** — anchor the scale's bioimpedance body-fat reading
to a tape-measure ground truth (see below).

---

## How the smoothing works

Weight and body composition swing day to day from water, food, and timing. This
app draws a **rolling average**: each point on the bold line is the average of
all readings within a window of *N* days around it.

- **Centered** (default) — averages days *before and after* each point. Best for
  looking back at history; the line hugs the middle of the cloud.
- **Trailing** — averages only the days *up to* each point (a classic moving
  average). It reacts to recent changes but lags slightly behind.
- **EMA** — an exponential moving average: every past reading contributes, but
  its weight fades exponentially the older it gets, with no hard cutoff. The
  slider becomes a **half-life** (older readings lose half their weight every
  *N* days). It's the smoothest option and the one weight-trackers like
  *TrendWeight* use. Because your weigh-ins are irregular, the decay is applied
  per actual time gap, so a 5-day gap is discounted more than a 1-day gap.

Because readings aren't perfectly daily, the window (or half-life) is measured in
**time** (days), not number-of-readings — so gaps in your data don't distort it.

> The **Derived Lean** metric is `weight × (1 − body-fat %)`. Comparing it with
> the scale's own muscle-mass trend is a useful sanity check — if they diverge
> for a few days it's usually hydration or measurement noise, not real change.

---

## Calibrating body fat to a tape measure (U.S. Navy method)

A smart scale estimates body fat by bioimpedance, which is often biased by a few
percent. The **Body-fat calibration** panel lets you correct it against the
[U.S. Navy circumference method](https://en.wikipedia.org/wiki/Body_fat_percentage#Measurement_methods),
which only needs a tape measure:

1. Measure your **neck** and **waist** (women: also **hip**) and enter them for a
   date, along with your height and sex. The app computes your Navy body-fat %
   live as you type.
2. Click **Add anchor**. The app finds the scale's body-fat reading closest to
   that date (within 7 days) and computes the **offset** between the two.
3. Tick **Apply to dashboard**. That offset is applied across your *entire* body-
   fat history, and Fat Mass and Lean Mass are recalculated from the corrected
   percentage. On the Body Fat chart your anchor appears as an orange diamond.

Add more anchors over time and the correction **interpolates between them**, so
it can track drift (e.g. as your body composition changes) rather than assuming a
single fixed bias. Everything you enter is stored **only in your browser**
(`localStorage`) — it never touches Withings or any server.

> The formula corrects **Body Fat %**, and derives Fat Mass and Lean from it.
> Muscle mass, hydration and bone mass are left as the scale reports them, since
> a circumference method can't meaningfully re-derive those.

---

## Building the Mac app yourself

Releases are built automatically by GitHub Actions
(`.github/workflows/build-macos.yml`) whenever a Release is published. To build
one locally on a Mac:

```bash
pip install -r requirements-desktop.txt
pyinstaller WithingsWeightSmoother.spec
open dist
```

That produces `dist/Withings Weight Smoother.app`. PyInstaller **ad-hoc signs**
it (so it runs on the machine that built it), but it isn't notarized — so if you
hand it to someone else, they'll get the Gatekeeper prompt described below. To
ship it warning-free, join the Apple Developer Program ($99/yr) and codesign +
notarize the `.app` before zipping it.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| **Mac app won't open — "unidentified developer"** | Right-click the app → **Open**, then **Open** in the dialog (only needed the first time). |
| **Mac app — "is damaged and can't be opened"** | Same cause on Apple Silicon. Clear the download quarantine: `xattr -dr com.apple.quarantine "/Applications/Withings Weight Smoother.app"`. |
| **"invalid redirect_uri" on the Withings page** | The callback URL in your Withings app must be exactly `http://localhost:8080/callback`. |
| **Port 8080 is already in use** | Quit whatever is using it. (From source you can change `PORT` + `WITHINGS_REDIRECT_URI` in `.env` and update the callback URL in the Withings dashboard to match.) |
| **"Withings API keys are not set up yet"** | Enter your keys on the app's setup screen, or (from source) copy `.env.example` to `.env` and fill in both values. |
| **A metric card is missing** | Your scale model doesn't report that measurement, so there's no data to show. |
| **Chart says "No measurements found"** | Your account has no entries yet, or you authorized a different account than the one with your data. |
| **"Session expired" / data won't load** | Click **Reconnect Withings**. Access refreshes automatically, but a long-revoked token needs a fresh login. |

---

## What's inside

```
app.py                 # Flask web server: routes, OAuth callback, key-setup screen
withings.py            # Withings API client (auth, token refresh, fetch measurements)
config.py              # Path resolution (source vs bundled) + writable config dir
demo_data.py           # Synthetic data for demo mode
desktop.py             # Mac app entry point: menu-bar icon + opens the browser
templates/
  index.html           # The dashboard (cards, analytics, chart; all smoothing in-browser)
requirements.txt       # 3 runtime dependencies
requirements-desktop.txt           # + PyInstaller & rumps, for building the .app
WithingsWeightSmoother.spec        # PyInstaller build recipe
.github/workflows/build-macos.yml  # Auto-builds the Mac app on each Release
.env.example           # API-key template (for the run-from-source path)
Dockerfile             # For the Docker run option
docker-compose.yml
```

No database, no cloud — just your data and a chart.

## License

MIT — see [LICENSE](LICENSE). Fork it, change it, share it.
