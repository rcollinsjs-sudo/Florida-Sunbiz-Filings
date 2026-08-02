import datetime as dt
import io
import os

from flask import Flask, render_template, request, send_file, flash

from downloader import download_daily_file, most_recent_business_day
from parser import parse_file
from exporter import export_to_xlsx

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "sunbiz-dev-key-change-me")

ACCESS_CODE = os.environ.get("ACCESS_CODE", "").strip()
DOWNLOAD_DIR = "/tmp/sunbiz_downloads"


def filter_by_cities(df, cities):
    cities_lower = {c.strip().lower() for c in cities if c.strip()}
    mask = (
        df["Principal City"].str.lower().isin(cities_lower)
        | df["Mailing City"].str.lower().isin(cities_lower)
    )
    return df[mask].reset_index(drop=True)


def fetch_daily_df(target_date):
    """Try the requested date, stepping backwards over weekends/holidays
    (up to 5 tries) if FL DOS didn't generate a file that day."""
    d = target_date
    last_error = None
    for _ in range(5):
        try:
            path = download_daily_file(d, DOWNLOAD_DIR)
            df = parse_file(path)
            return df, d
        except FileNotFoundError as e:
            last_error = e
            d -= dt.timedelta(days=1)
            while d.weekday() >= 5:
                d -= dt.timedelta(days=1)
    raise last_error or FileNotFoundError("No daily file found in the last 5 business days.")


def render_form(**kwargs):
    kwargs.setdefault("access_required", bool(ACCESS_CODE))
    return render_template("index.html", **kwargs)


@app.route("/", methods=["GET"])
def index():
    return render_form()


@app.route("/run", methods=["POST"])
def run():
    if ACCESS_CODE:
        submitted = request.form.get("access_code", "").strip()
        if submitted != ACCESS_CODE:
            return {"error": "Incorrect access code."}, 401

    cities_raw = request.form.get("cities", "").strip()
    date_raw = request.form.get("date", "").strip()

    if not cities_raw:
        return {"error": "Enter at least one city."}, 400

    cities = [c.strip() for c in cities_raw.split(",") if c.strip()]

    if date_raw:
        try:
            target_date = dt.datetime.strptime(date_raw, "%Y-%m-%d").date()
        except ValueError:
            return {"error": "Date must be in YYYY-MM-DD format."}, 400
    else:
        target_date = most_recent_business_day()

    try:
        df, actual_date = fetch_daily_df(target_date)
    except Exception as e:
        return {"error": f"Couldn't fetch the daily file: {e}"}, 502

    filtered = filter_by_cities(df, cities)

    if len(filtered) == 0:
        return {
            "error": (
                f"No filings found for {actual_date.isoformat()} matching "
                f"{', '.join(cities)}. (Total filings that day: {len(df)}.) "
                f"Try different cities or a different date."
            )
        }, 200

    buf = io.BytesIO()
    tmp_path = f"/tmp/sunbiz_{actual_date.isoformat()}_filtered.xlsx"
    export_to_xlsx(filtered, tmp_path)
    with open(tmp_path, "rb") as f:
        buf.write(f.read())
    buf.seek(0)
    os.remove(tmp_path)

    filename = f"sunbiz_{actual_date.isoformat()}_filtered.xlsx"
    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
