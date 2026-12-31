"""Download monthly on-time files from the US Bureau of Transportation Statistics.

    flightops download --start 2025-01 --end 2025-06

Safe to rerun: months already on disk are skipped, and a month only appears
in the raw folder once its file has downloaded and unzipped completely.
"""

import argparse
import logging
import shutil
import time
import urllib.request
import zipfile

from flightops import config

log = logging.getLogger(__name__)

URL = (
    "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{y}_{m}.zip"
)


def month_range(start: str, end: str) -> list[tuple[int, int]]:
    (y, m), (ey, em) = (map(int, s.split("-")) for s in (start, end))
    if not (1 <= m <= 12 and 1 <= em <= 12):
        raise ValueError("Months must be written as YYYY-MM")
    months = []
    while (y, m) <= (ey, em):
        months.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    if not months:
        raise ValueError("--start must not be after --end")
    return months


def fetch_month(y: int, m: int, retries: int = 3) -> str:
    folder = config.RAW / f"year={y}" / f"month={m}"
    target = folder / "flights.csv"
    if target.exists():
        return "already here"
    folder.mkdir(parents=True, exist_ok=True)
    zip_path, partial = folder / "_download.zip", folder / "_partial"
    for attempt in range(1, retries + 1):
        try:
            url = URL.format(y=y, m=m)
            with urllib.request.urlopen(url, timeout=120) as r, open(zip_path, "wb") as f:
                shutil.copyfileobj(r, f)
            with zipfile.ZipFile(zip_path) as z:
                name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
                with z.open(name) as src, open(partial, "wb") as dst:
                    shutil.copyfileobj(src, dst)
            partial.rename(target)
            return f"{target.stat().st_size / 1e6:.0f} MB"
        except (OSError, zipfile.BadZipFile) as e:
            if attempt == retries:
                raise RuntimeError(f"Could not download {y}-{m:02d}: {e}") from e
            time.sleep(5 * attempt)
        finally:
            zip_path.unlink(missing_ok=True)
            partial.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--start", required=True, help="YYYY-MM")
    p.add_argument("--end", required=True, help="YYYY-MM")
    a = p.parse_args(argv)
    for y, m in month_range(a.start, a.end):
        log.info("%d-%02d: %s", y, m, fetch_month(y, m))


if __name__ == "__main__":
    main()
