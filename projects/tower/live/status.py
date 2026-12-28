#!/usr/bin/env python3
"""Состояние бюро для окна на экране. Только настоящие события.
   status.py set роль[,роль] work|done|wait "что делает"   ;   status.py log "Кто" "Что случилось" """
import json, sys, datetime
from pathlib import Path
p = Path(__file__).with_name("status.json"); d = json.loads(p.read_text()) if p.exists() else {"agents": {}, "log": []}
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
a = sys.argv[1:]
if a[0] == "set":
    for r in a[1].split(","): d["agents"][r] = [a[2], a[3] if len(a) > 3 else ""]
else: d["log"] = (d["log"] + [[now, a[1], a[2]]])[-60:]
d["updated"] = now; p.write_text(json.dumps(d, ensure_ascii=False, indent=0)); p.with_name("status.js").write_text("BURO_SET(" + json.dumps(d, ensure_ascii=False) + ")")
