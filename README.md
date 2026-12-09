# Live JSON Dashboard

A small live JSON monitoring dashboard using Python Flask on Vercel, MongoDB Atlas, and Chart.js.

## Project files

- `api/index.py` — Flask API
- `index.html` — static dashboard
- `requirements.txt` — Python dependencies
- `vercel.json` — Vercel routing/build configuration
- `sender_example.py` — sends random test sensor readings

## 1. Create a MongoDB Atlas database

1. Create an account at https://www.mongodb.com/atlas.
2. Create an **M0 Free** cluster.
3. Create a database user with a strong password.
4. Under **Network Access**, add an IP access-list entry. For a quick prototype, `0.0.0.0/0` allows connections from anywhere; use a strong database password and tighter access controls where possible.
5. In your cluster, choose **Connect → Drivers** and copy the connection string.

The URI should look similar to:

```text
mongodb+srv://USERNAME:PASSWORD@cluster-name.mongodb.net/?retryWrites=true&w=majority
```

Replace the username and password. If your password contains special characters, URL-encode them. Do not commit the URI to GitHub. The app uses the `live_dashboard` database and `readings` collection.

## 2. Upload to GitHub

Create a new GitHub repository, for example `live-json-dashboard`, and upload all files while preserving the `api` folder.

## 3. Deploy to Vercel

1. Sign in at https://vercel.com using GitHub.
2. Choose **Add New → Project**.
3. Import your repository.
4. Deploy using the included `vercel.json`.

## 4. Set environment variables

In **Vercel → Project → Settings → Environment Variables**, add:

- `MONGODB_URI` — your full Atlas connection string.
- `INGEST_TOKEN` — a long random secret token.

`INGEST_TOKEN` is optional. If it is set, every `POST /api/data` request must include the matching `X-Token` header. If it is not set, ingestion is unauthenticated.

Apply the variables to the environments you use, save, and redeploy.

## 5. Test the API

Replace `YOUR-PROJECT` and `YOUR_TOKEN` with your own values.

Health check:

```bash
curl https://YOUR-PROJECT.vercel.app/api/health
```

Expected:

```json
{"status":"ok"}
```

Send a reading:

```bash
curl -X POST "https://YOUR-PROJECT.vercel.app/api/data" \
  -H "Content-Type: application/json" \
  -H "X-Token: YOUR_TOKEN" \
  -d '{"voltage":230,"current":5.2,"temperature":32.5}'
```

If you did not configure `INGEST_TOKEN`, omit the `X-Token` header.

Retrieve the latest readings:

```bash
curl "https://YOUR-PROJECT.vercel.app/api/latest?limit=20"
```

The `limit` parameter defaults to 100 and is capped at 500.

## 6. Run the test sender

Python 3 is required. No extra Python package is needed for the sender.

Windows PowerShell:

```powershell
$env:API_URL="https://YOUR-PROJECT.vercel.app/api/data"
$env:INGEST_TOKEN="YOUR_TOKEN"
python sender_example.py
```

Linux/macOS:

```bash
export API_URL="https://YOUR-PROJECT.vercel.app/api/data"
export INGEST_TOKEN="YOUR_TOKEN"
python sender_example.py
```

If you did not configure `INGEST_TOKEN`, do not set it in the sender.

Stop with `Ctrl+C`.

## 7. Open the dashboard

Visit:

```text
https://YOUR-PROJECT.vercel.app
```

The page polls the API every two seconds, draws a line chart for each numeric field, and displays the newest 20 readings.

## API reference

### `GET /api/health`

Returns `{"status":"ok"}`.

### `POST /api/data`

Accepts a JSON object. The server adds its own UTC `received_at` timestamp and stores the document. Any `received_at` supplied by the sender is ignored.

Optional authentication header: `X-Token: YOUR_TOKEN`.

### `GET /api/latest?limit=N`

Returns newest-first readings. `N` defaults to 100 and cannot exceed 500.

## Notes

- Never commit MongoDB credentials or your ingestion token.
- Atlas M0 and Vercel Hobby have usage, storage, and execution limits.
- The dashboard uses two-second HTTP polling, not WebSockets.
- This is a prototype/monitoring dashboard, not a safety-critical control system.
