"""
Downloads the daily corporate data file from Florida DOS's public SFTP server.

Credentials and paths are published by FL DOS here:
https://dos.fl.gov/sunbiz/other-services/data-downloads/daily-data/

  Host:     sftp.floridados.gov
  Port:     22
  Username: Public
  Password: PubAccess1845!
  Path:     doc/cor/yyyymmddc.txt   (daily new corporate filings)

These are public, published, read-only access credentials for open government
data -- not a private account of yours. FL DOS may rotate this password
occasionally; if login fails, check the page above for the current one.
"""
import datetime as dt
import os

import paramiko

SFTP_HOST = "sftp.floridados.gov"
SFTP_PORT = 22
SFTP_USER = "Public"
SFTP_PASS = "PubAccess1845!"
REMOTE_DIR = "doc/cor"


def _filename_for(date: dt.date) -> str:
    return f"{date.strftime('%Y%m%d')}c.txt"


def download_daily_file(date: dt.date, local_dir: str, overwrite: bool = False) -> str:
    """
    Download the daily corporate filings file for `date` into `local_dir`.
    Returns the local file path. Raises FileNotFoundError if FL DOS has no
    file for that date (e.g. it's a weekend/holiday).
    """
    os.makedirs(local_dir, exist_ok=True)
    remote_name = _filename_for(date)
    local_path = os.path.join(local_dir, remote_name)

    if os.path.exists(local_path) and not overwrite:
        return local_path

    transport = paramiko.Transport((SFTP_HOST, SFTP_PORT))
    try:
        transport.connect(username=SFTP_USER, password=SFTP_PASS)
        sftp = paramiko.SFTPClient.from_transport(transport)
        remote_path = f"{REMOTE_DIR}/{remote_name}"
        try:
            sftp.stat(remote_path)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"No daily file found at {remote_path} -- FL DOS doesn't "
                f"generate one on weekends/holidays or for future dates."
            )
        sftp.get(remote_path, local_path)
        sftp.close()
    finally:
        transport.close()

    return local_path


def most_recent_business_day(reference: dt.date = None) -> dt.date:
    """Best-effort guess at the most recent weekday (doesn't account for
    FL state holidays -- if that day 404s, the script steps back further)."""
    d = reference or dt.date.today()
    d -= dt.timedelta(days=1)
    while d.weekday() >= 5:  # Sat=5, Sun=6
        d -= dt.timedelta(days=1)
    return d
