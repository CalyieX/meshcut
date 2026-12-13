"""Gemeinsame Hilfen des KI-Niveau-Pruefstands (bench/ki). Kein Eingriff in den Paketcode.

Plan: C:/Users/borro/specs/meshcut-ki-niveau-plan-2026-12-08.md (Spock, 08.12.2026).
Rechenlast: Prozess laeuft mit niedriger Prioritaet und begrenzten BLAS-Faeden (am Rechner wird gespielt).
"""
import hashlib
import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bench"))
sys.path.insert(0, str(HERE))

DEFAULT_CACHE = Path(os.environ.get("MESHCUT_KI_CACHE", str(Path.home() / "meshcut-ki-niveau-runs" / "cache")))
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def low_priority():
    """Eigenen Prozess auf 'unter normal' setzen (Windows) bzw. nice 10."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)   # BELOW_NORMAL
        else:
            os.nice(10)
    except Exception as e:                                       # nicht verschlucken: melden, weiterlaufen
        print("Hinweis: Prioritaet nicht gesenkt (%s)" % e, file=sys.stderr)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_payload(p):
    """Pruefsumme des Inhalts: bei 3MF (ZIP) ueber Namen und Inhalt der Eintraege, denn zipfile schreibt die Uhrzeit in jeden Eintrag;
    sonst die Dateibytes."""
    if str(p).lower().endswith(".3mf"):
        import zipfile
        h = hashlib.sha256()
        with zipfile.ZipFile(p) as z:
            for n in sorted(z.namelist()):
                h.update(n.encode("utf-8") + b"\0" + z.read(n) + b"\0")
        return "zip:" + h.hexdigest()
    return sha256_file(p)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def list_hash(names):
    """Pruefsumme einer Liste (sortiert, eine Zeile je Eintrag) - steht in den BLIND_*.md."""
    return sha256_bytes(("\n".join(sorted(names)) + "\n").encode("utf-8"))


def write_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")   # LF wie im Repo (.gitattributes), sonst aendert sich die Pruefsumme beim Auschecken


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))
