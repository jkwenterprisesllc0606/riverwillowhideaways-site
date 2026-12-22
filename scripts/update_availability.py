"""Reads each home's Guesty calendar export and saves only the booked nights
(no guest details) to data/availability.json for the homepage calendars."""
import json, os, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

HOMES = {"wwh": "ICAL_WWH", "ddh": "ICAL_DDH", "tch": "ICAL_TCH"}
OUT = "data/availability.json"

def nights(ics):
    today = datetime.now(timezone.utc).date()
    limit = today + timedelta(days=400)
    days = set()
    for ev in ics.split("BEGIN:VEVENT")[1:]:
        s = re.search(r"DTSTART[^:\r\n]*:(\d{8})", ev)
        e = re.search(r"DTEND[^:\r\n]*:(\d{8})", ev)
        if not s:
            continue
        a = datetime.strptime(s.group(1), "%Y%m%d").date()
        b = datetime.strptime(e.group(1), "%Y%m%d").date() if e else a + timedelta(days=1)
        if b <= a:
            b = a + timedelta(days=1)
        d = a
        while d < b:
            if today <= d < limit:
                days.add(d)
            d += timedelta(days=1)
    runs = []
    for d in sorted(days):
        if runs and runs[-1][1] + timedelta(days=1) == d:
            runs[-1][1] = d
        else:
            runs.append([d, d])
    return [[a.isoformat(), b.isoformat()] for a, b in runs]

def main():
    try:
        old = json.load(open(OUT))
    except Exception:
        old = {"homes": {}}
    homes = dict(old.get("homes", {}))
    got = 0
    for key, env in HOMES.items():
        url = os.environ.get(env, "").strip()
        if not url:
            print(f"{key}: no link set, keeping old dates")
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "RiverWillowHomepage/1.0"})
            ics = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
            if "BEGIN:VCALENDAR" not in ics:
                raise ValueError("not a calendar")
            homes[key] = nights(ics)
            got += 1
            print(f"{key}: {len(homes[key])} booked stretches")
        except Exception as ex:
            print(f"{key}: could not read ({ex}), keeping old dates")
    if got == 0:
        print("Nothing new read.")
        return
    if homes == old.get("homes"):
        print("No change.")
        return
    new = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "homes": homes}
    json.dump(new, open(OUT, "w"), separators=(",", ":"))
    print("Saved.")

if __name__ == "__main__":
    main()
