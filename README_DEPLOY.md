# Sunbiz Daily Filings -- Web App

A hosted web page where you type in cities and get back a spreadsheet of
that day's new Florida business filings in those cities. No install, no
terminal -- just a URL you (or anyone) can open from a phone, tablet, or
any computer's browser.

## What's here

| File | Purpose |
|---|---|
| `app.py` | The Flask web app (the page + the logic) |
| `templates/index.html` | The page itself |
| `parser.py` | Parses the fixed-width Sunbiz file (same logic as before) |
| `downloader.py` | Connects to FL DOS's public SFTP server for the day's file |
| `exporter.py` | Writes the formatted `.xlsx` |
| `requirements.txt` | Python packages needed |
| `Procfile` | Tells the hosting service how to start the app |

---

## Deploying it (free, ~15 minutes, no terminal required)

This uses **GitHub** (to hold the code) + a hosting service to run it.
Two options below: **Render** (has a genuinely free tier, but the app
sleeps after inactivity) or **Railway** (nicer dashboard, but not free
long-term -- see the cost note in that section).

### Part 1: Put the code on GitHub

1. Go to github.com and sign up (free) if you don't already have an account.
2. Click the **+** in the top-right corner -> **New repository**.
3. Name it something like `sunbiz-filings` and click **Create repository**
   (public or private, either is fine).
4. On the next page, click **"uploading an existing file"** (a link in the
   middle of the page).
5. Drag all the files from this folder (`app.py`, `parser.py`,
   `downloader.py`, `exporter.py`, `requirements.txt`, `Procfile`, and the
   whole `templates` folder) into the upload box.
   - If it won't let you drag a folder, drag `templates/index.html` in --
     GitHub will recreate the `templates` folder automatically from the path.
6. Scroll down, click **Commit changes**.

### Part 2, Option A: Deploy it on Render

1. Go to render.com and sign up (free) -- easiest is "Sign up with GitHub"
   so the two are already connected.
2. Click **New +** -> **Web Service**.
3. Choose **"Build and deploy from a Git repository"** and connect the
   `sunbiz-filings` repo you just created.
4. Render should auto-detect it's a Python app. Set:
   - **Name:** anything you like (this becomes part of your URL)
   - **Region:** whichever is closest to you
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120`
   - **Instance Type:** **Free**
5. (Recommended) Under **Environment Variables**, add one:
   - Key: `ACCESS_CODE`   Value: *(make up a password, e.g. `sunny2026`)`*
   - This puts a simple access-code lock on the page so random visitors
     who stumble on your URL can't use it. Leave it out if you don't want
     this.
6. Click **Create Web Service**. Render will build and deploy it --
   watch the log; takes a couple of minutes the first time.
7. When it's live, Render shows you a URL like
   `https://sunbiz-filings.onrender.com`. Open it -- that's your app.

**Cost:** genuinely free indefinitely, but the free tier "spins down"
after 15 minutes of no traffic and takes ~30-60 seconds to wake back up
on the next visit.

### Part 2, Option B: Deploy it on Railway

Railway's dashboard is slicker and there's no cold-start sleep, but it's
worth knowing upfront: **Railway isn't free long-term.** New accounts get
a one-time $5 credit (no card required) that lasts 30 days; after that,
keeping one small app running costs roughly $1-5/month depending on
usage. If you want zero ongoing cost, use Render (Option A) instead.

1. Go to railway.com and sign up -- **"Login with GitHub"** is easiest,
   since it links the two accounts immediately.
2. Click **New Project** (top right of the dashboard).
3. Choose **"Deploy from GitHub repo"**.
4. If this is your first time, Railway will ask permission to access your
   GitHub account -- click **Configure GitHub App**, then select either
   "All repositories" or just the `sunbiz-filings` repo, and approve it.
5. Back in Railway, pick the `sunbiz-filings` repo from the list. Railway
   will start building it automatically (it detects Python from
   `requirements.txt`).
6. Click into the new service (it'll have a name like your repo). Go to
   the **Settings** tab:
   - Scroll to **Deploy** -> **Custom Start Command** and enter:
     ```
     gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120
     ```
     (Set this explicitly even though Railway may auto-detect something --
     it needs to bind to Railway's assigned port, and this guarantees it.)
7. Go to the **Variables** tab. Click **Raw Editor** and paste in:
   ```
   ACCESS_CODE=sunny2026
   ```
   (replace `sunny2026` with your own password, or skip this to leave the
   app unlocked).
8. Go back to **Settings** -> **Networking** and click **Generate Domain**.
   Railway gives you a public URL like `sunbiz-filings.up.railway.app`.
9. Wait for the deploy to finish (watch the **Deploy Logs** tab -- look
   for "Listening at: http://0.0.0.0:..."), then open that URL.

That's it -- open the URL, type cities, click **Get filings**.



## Using it

- Type cities comma-separated, e.g. `Miami, Orlando, Tampa` (match Sunbiz's
  spelling -- full names, not abbreviations).
- Leave the date blank for the most recent business day, or pick a specific
  date.
- Click **Get filings** -- the spreadsheet downloads when it's ready
  (usually a few seconds).
- If no filings matched, you'll see a message instead of a download --
  try different cities or a different date.

## If it says it can't reach Sunbiz's server

Both Render's and Railway's free/starter tiers *should* allow outbound
connections to any host and port, including the SFTP server this app needs
(port 22) -- but I can't guarantee it, and I wasn't able to test the live
connection myself while building this. If you deploy it and see a
connection error:

1. Check the service's logs (Render: click **Logs**; Railway: click
   **Deploy Logs** or **HTTP Logs**) for the exact error -- paste it to me
   and I'll help troubleshoot.
2. If one platform blocks that specific outbound port, try the other --
   the code doesn't need to change, just redeploy the same GitHub repo
   there instead.

## A couple of notes

- **Free tier sleep:** Render's free web services "spin down" after 15
  minutes of no traffic and take ~30-60 seconds to wake back up on the
  next visit. That's normal for a personal tool used occasionally -- if
  you want it always instantly responsive, that requires a paid instance
  ($7/mo on Render as of this writing).
- **The SFTP credentials are public** -- they're Florida DOS's published,
  read-only, public-data-access credentials (not a private account), so
  it's fine that they're sitting in this code on GitHub.
- **The `ACCESS_CODE` isn't strong security** -- it just deters random
  passersby, not a determined attacker. Don't rely on it for anything
  sensitive (which this isn't -- it's all public filing data anyway).
