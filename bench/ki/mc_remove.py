"""meshcut `remove` aus einem bestimmten Codestand (0.3.1, Zweig fueller-pmp, aktueller Stand) als getrennter Prozess.
Aufruf: python mc_remove.py CODE-ORDNER eingabe.obj ausgabe.obj [OPTIONEN als JSON]   -> druckt {"verdict":..., "reason":...}
"""
import json
import sys

code, inp, outp = sys.argv[1:4]
opts = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
sys.path.insert(0, code)
import kkmeshcut as mc  # noqa: E402

try:
    r = mc.remove(inp, name="patch", out=outp, **opts)
    print(json.dumps({"verdict": r.get("verdict"), "reason": r.get("reason")}))
except mc.MeshcutError as e:
    print(json.dumps({"verdict": "abgelehnt", "reason": str(e)[:200]}))
