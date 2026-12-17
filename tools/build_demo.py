"""Rebuild editor examples using fictional fields and the native one-bit renderer.

Run python -B tools/build_demo.py from a checkout after changing examples.
Never import a configuration, project backup, or snapshot from a running Pi.
"""
import base64
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dashboard import hub_sources, ink_render

LAYOUT = ROOT / "studio/editor/layout.html"
TAG = '<script id="dataset" type="application/json">'
FIXTURE = Path(__file__).with_name("demo_fields.json")


def example():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    dt = datetime.fromisoformat(data["time"])
    now = int(dt.timestamp())
    values = data["values"].copy()
    v = values
    temps = [v[k] for k in ("bedroom", "living", "workshop")]
    events = [dict(ts=int(dt.replace(hour=start // 60, minute=start % 60).timestamp()), title=title)
              for start, title in data["events"]]
    commits = [dict(ts=int((dt-timedelta(days=i)).timestamp()), value=((i*5+3) % 7))
               for i in range(90, -1, -1)]
    streak = next((i for i, day in enumerate(reversed(commits)) if not day["value"]), len(commits))
    v.update(meanTemp=sum(temps)/len(temps), hottest=max(temps), coldest=min(temps),
             roomSpan=max(temps)-min(temps), gap=v["living"]-v["outside"],
             daylight=v["sunset"]-v["sunrise"], sunLeft=v["sunset"]-dt.hour*60-dt.minute,
             watts=1000*v["grid"], cost=v["daily"]*v["rate"], hourCost=v["grid"]*v["rate"],
             rateRoom=v["hourGoal"]-v["hourEstimate"], targetPct=100*v["hourEstimate"]/v["hourGoal"],
             range=round(v["charge"]*v["fullRange"]/100), toTarget=v["target"]-v["charge"],
             shortFree=100-v["shortUse"], weeklyFree=100-v["weeklyUse"],
             commitWeek=sum(day["value"] for day in commits[-dt.weekday()-1:]),
             commitTotal=sum(day["value"] for day in commits), commits=commits[-1]["value"], streak=streak,
             event=events[0]["title"], next=datetime.fromtimestamp(events[0]["ts"]).strftime("%H:%M"),
             later=datetime.fromtimestamp(events[1]["ts"]).strftime("%H:%M"))
    for p in ("p1", "p2"):
        minutes = v[p+"left"]
        v[p+"status"] = "Printing" if minutes else "Complete"
        v[p+"layer"] = round(v[p+"pct"]*v[p+"total"]/100)
        v[p+"remain"] = v[p+"total"]-v[p+"layer"]
        v[p+"finish"] = (dt+timedelta(minutes=minutes)).strftime("%H:%M") if minutes else "Done"
        v[p+"online"], v[p+"error"] = True, False
    catalog = hub_sources.catalog()
    fields = {key: dict(catalog[key], state="live", value=value) for key,value in v.items()}
    for key,item in fields.items():
        if key.startswith(("p1", "p2")):
            item["device"] = "Printer " + key[1]
        if key in ("rate", "cost", "hourCost", "todayCost", "monthCost"):
            item["unit"] = data["currency"] + {"rate": "/kWh", "hourCost": "/h"}.get(key, "")
    series = dict(events=events, commits=commits,
                  hourly=[dict(ts=now+3600*i, temp=v["outside"]+i/3, rain=v["rain"]+4*i, code=2)
                          for i in range(8)],
                  prices=[dict(ts=now+3600*i, value=price) for i,price in enumerate(data["prices"])])
    # Fictional news only. Never use a subscribed URL to build the public gallery.
    series['news'] = [
        dict(title=title, source=source, url='https://example.org/story/'+str(n),
             ts=now-60*(14+34*n))
        for n,(title,source) in enumerate([
            ('Night train returns to the coast', 'Harbor Gazette'),
            ('First light at the new observatory', 'Science Desk'),
            ('Community workshop opens its doors', 'Town Journal')])]
    series['newsStatus'] = dict(state='live', ts=now)
    return data, now, fields, series


def thumbnails(now, fields, series):
    state = {"layouts": ink_render.CATALOG["templates"], "displayAll": {"mode":"paper"}}
    for key in state["layouts"]:
        frame = ink_render.render(state, fields, now, board=key, series=series)
        assert frame.mode == "1" and frame.size == (1360, 480)
        buffer = io.BytesIO()
        frame.save(buffer, format="PNG")
        yield key, base64.b64encode(buffer.getvalue()).decode("ascii")


def main():
    source = LAYOUT.read_text(encoding="utf-8")
    before, after = source.split(TAG)
    payload, after = after.split("</script>", 1)
    dataset = json.loads(payload)
    data, now, fields, series = example()
    dataset["demo"] = data
    dataset["editions"] = {}
    catalog = ink_render.CATALOG
    for key, spec in catalog.get('editions', {}).items():
        dataset['editions'][key] = dict(spec, style=catalog['themes'][key])
        dataset['profiles'][key] = {name:spec[name] for name in ('label','description')}
        dataset['widgets'][key] = catalog['widgets'][key]
    dataset["thumbs"] = dict(thumbnails(now, fields, series))
    if dataset["profiles"].keys() != dataset["thumbs"].keys():
        raise ValueError("Register all dashboards in the example gallery and native catalog")
    for key, profile in dataset["profiles"].items():
        profile["tiles"] = ink_render.CATALOG["templates"][key]
    encoded = json.dumps(dataset, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    LAYOUT.write_bytes((before+TAG+encoded+"</script>"+after).encode("utf-8"))
    if '--docs' in sys.argv:
        folder = ROOT / 'docs' / 'paperboard'
        folder.mkdir(exist_ok=True)
        for key in ['daylight','grove','arcade',*dataset['editions']]:
            (folder / (key+'.png')).write_bytes(base64.b64decode(dataset['thumbs'][key]))
    print("Regenerated", len(dataset["thumbs"]), "synthetic dashboard examples")


if __name__ == "__main__":
    main()
