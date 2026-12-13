# meshcut

**Cut 3D meshes (STL, OBJ, 3MF, GLB) into watertight parts – and prove nothing was lost.**

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-informational) [![PyPI](https://img.shields.io/pypi/v/kk-meshcut)](https://pypi.org/project/kk-meshcut/) ![tests](https://github.com/CalyieX/meshcut/actions/workflows/ci.yml/badge.svg)

**English** | [Deutsch](README.de.md)

![Spot split into 8 watertight parts](https://raw.githubusercontent.com/CalyieX/meshcut/main/examples/meshcut_hero.png)

*Model "Spot" by Keenan Crane (CC0).*

## Quick start: a model too big for your print bed

```bash
pip install kk-meshcut
meshcut split model.stl parts --max 220x220x250 --verify   # every part fits the bed, each one closed
meshcut join parts back.stl                                # back together, triangle for triangle
```

No model at hand? The repo ships `examples/torus.stl` and `examples/cube.stl`: `meshcut split examples/torus.stl parts --plane x=0 --plane z=0 --verify`.

**Try it in your browser – nothing is uploaded: https://calyiex.github.io/meshcut/**

## At a glance

- **Round trip with proof:** `split` → `join` gives back the same triangles (SHA-256 over the triangle set); `verify` also checks volume, surface area, watertightness and Euler characteristic.
- **Many ways to cut:** planes (`x=12.5`, or oblique), grids (`--grid 2x2x3`), print volume (`--max 220x220x250`), wedges around an axis (`--wedges 8`) and a label map (one value per triangle, e.g. from an AI segmentation).
- **Clean cuts:** new vertices are created exactly **once per edge** and shared by both sides: no gaps, no T-junctions. Every cut gets a cap (including holes and islands).
- **Bring your own AI; the proof stays:** `meshcut segment` finds parts (built in, local model or hosted service) and names them if you like (`--names head,arms,legs` or `--prompt "separate head, arms, legs"`). Wherever the label map comes from, it goes through the same path; `join` and `verify` stay exact.
- **Edit by element:** `regions` numbers the elements of a model, `remove` and `swap` delete or replace one (hole closed, material, UV and normals kept), and a check line tells you what changed and that the rest is identical. No Blender, no parameters.
- **Built for agents:** MCP server (`meshcut serve --mcp`) and HTTP API (`meshcut serve --http 8765`), both confined to one root folder.
- **Runs everywhere:** Windows, macOS, Linux; numpy is the only dependency; and [in the browser](https://calyiex.github.io/meshcut/) (iPhone too), without upload.

meshcut is like [pixelcut](https://github.com/CalyieX/pixelcut), but for 3D meshes. pixelcut is its sister tool for images; both are built by K&K AI.

[![Support on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/kkwonderland)

---

## What sets meshcut apart

As of 10 November 2026: The cloud services (Meshy Auto Split, Tripo) change or invent geometry (reinforcement, "Part Completion") and require a paid account; AI models (PartField, SAMesh, P3-SAM) only deliver labels, no cut; slicer tools (PrusaSlicer, Bambu Studio) and Blender cut by hand and prove nothing.

1. **Exact cut with proof.** New vertices exactly once per edge, one watertight cap per cut, the original mesh stays unchanged outside the cut. Each part is closed on its own, and `verify` proves it (watertight, Euler, volume, surface area, caps on the planes).
2. **Bit-exact round trip.** `join` restores the *original triangles*; one SHA-256 over the triangle set, a second over their order and one hash per part prove it. If writing is interrupted halfway (error, `kill -9`, power cut), the folder is either entirely old or entirely new; files are flushed with `fsync` before renaming (the directory entries only on Linux/macOS; on Windows meshcut relies on NTFS).
3. **The label map as an open interface.** Any method that gives each triangle a part number can feed meshcut: built in, as a command for a local model, or as a hosted service. After that it is the same as a cut: exactly reassemblable and verifiable. The AI stays replaceable, the proof stays.

## Guiding idea

meshcut is an AI tool with a harness, not a modelling program to click through yourself. Nobody should spend hours Blender-style patching holes, smoothing normals and reassigning materials: the assistant states the goal, meshcut measures the model, decides by itself and delivers a result you cannot tell apart from the original (shading, UV and materials are kept). Every new feature follows this: one command per task, good defaults instead of parameter lists, one check line at the end.

## Installation

```bash
pip install kk-meshcut        # command: meshcut, Python module: kkmeshcut
```

(The name `meshcut` on PyPI belongs to an unrelated project, hence `kk-meshcut`. The command is still called `meshcut`.)

## Quick start with verification

```bash
# A torus, cut into four parts at two planes, then put back together
meshcut split examples/torus.stl parts --plane x=0 --plane z=0 --verify
meshcut join parts back.obj
```

`--verify` reads the *saved* files back in and reports (CLI messages are currently German):

```
4 Teile + meshcut.json in parts geschrieben (stl).
OK     teile       alle 4 Teile unveraendert (Hash je Teil)
OK     ebenen      alle Deckel-Dreiecke liegen auf den Schnittebenen (groesster Abstand 4.96e-15, erlaubt 0.000105)
OK     hash        zusammengesetzt 9e2b374f3c40... = Hash der Quelle (float32)
OK     reihenfolge Dreiecke in der Reihenfolge der Quelle
OK     wasserdicht jedes Teil wasserdicht
OK     euler       Euler-Zahl je Teil gerade
OK     volumen     Summe der Teile 19069.6383337, Original 19069.6383337
OK     flaeche     Flaeche ohne Deckel 5501.38007, Original 5501.38007
OK     quelle      Quelldatei 9e2b374f3c40... = Hash in der Begleitdatei
OK     quelle-reihenfolge Dreiecksreihenfolge der Quelldatei stimmt mit der Begleitdatei ueberein
OK     hausdorff   Hausdorff (Eckpunkte, ohne Begleitdatei zusammengesetzt) 0, erlaubt 0.000103
```

In English: every part unchanged (hash per part), all cap triangles lie on the cut planes, the joined hash equals the source hash (float32), triangle order matches, every part watertight, Euler characteristic even per part, volume and surface area (without caps) equal the original, the source file matches the hash in the sidecar, and the Hausdorff distance of a join without the sidecar is 0.

## Commands

| Command | What it does |
|---|---|
| `meshcut split IN OUTDIR ...` | cuts a mesh, writes the parts and `meshcut.json`; `--cap auto` for meshes with holes, `--dowels [N]` adds pin holes with clearance (`--dowel-d`, `--dowel-depth`, `--clearance`, `--depth-clearance`, `--wall`) and a pin |
| `meshcut testpiece --out DIR [--clearances 0.1,0.15,0.2]` | test block with holes for several clearances plus a pin, to find your printer's fit |
| `meshcut join DIR OUT.stl` | reassembles the parts of a folder bit-exactly (with `meshcut.json`) |
| `meshcut join part1.stl part2.stl OUT.stl` | without the sidecar: approximation (cap pairs removed, triangles stay fine) |
| `meshcut verify DIR [--source ORIGINAL]` | checks the round trip of the saved files |
| `meshcut segment IN OUTDIR [--parts N] [--names a,b,c] [--prompt "…"] [--backend …]` | finds parts automatically (and names them), writes them as a label map, checks the round trip |
| `meshcut regions IN OUTDIR` | numbers the elements (parts, objects, groups, materials): `regions.png` with numbers, `regions.json` with point, bounding box, area, material |
| `meshcut edit IN "remove the bump"` | **one sentence is enough**: meshcut understands remove/replace, picks the element, shape and everything else itself and ends with a verdict (see below) |
| `meshcut remove IN --region N [--filler builtin\|pmp\|command]` | removes an element, closes the hole cleanly (material, UV, normals of the surroundings), writes `IN_edit.obj`; `command` runs a separately installed filler (e.g. CGAL, `docs/filler_cgal.py`) whose result meshcut checks |
| `meshcut swap IN --region N [--shape box\|sphere\|cylinder]` | replaces an element with a primitive of the same size, with the original's material |
| `meshcut tools` | all commands as tool definitions (JSON Schema) for AI assistants, generated from the parser |
| `meshcut serve --root DIR --mcp` or `--http PORT` | MCP server (stdio) or HTTP API for agents |
| `meshcut info FILE` | vertices, triangles, volume, surface area, watertight, Euler characteristic, hash |
| `meshcut labels FILE MAP.npy --grid 2x2x2` | writes a label map (part number per triangle) for a grid |

### Ways to split (`split`)

```bash
meshcut split m.stl out --plane x=12.5                  # one plane (x, y or z = value)
meshcut split m.stl out --plane x=0 --plane 1,1,0,4     # several, also oblique: a,b,c,d  =  a*x+b*y+c*z = d (negative: --plane=-1,0,0,5)
meshcut split m.stl out --grid 2x2x3                    # grid over the bounding box, part number = cell
meshcut split m.stl out --max 220x220x250               # as many even cuts as needed so every part fits the print volume
meshcut split m.stl out --wedges 8 --axis z             # 8 wedges around the z axis (even number; --center 10,5 moves the axis)
meshcut split m.stl out --labels map.npy                # label mode: geometry stays unchanged
```

More options: `--format stl|obj|ply|3mf|glb` (3MF and GLB put all parts into **one** file), `--no-cap` (no caps, for open meshes), `--flip` (flip the triangles if the mesh is oriented inwards), `--snap` (see below), `--verify`.

**Label map:** a file (`.npy`, `.json` or `.csv`) with **one integer per triangle** (part number, gaps allowed, at most 1024 parts). This lets you use the results of a mesh segmentation (e.g. PartField, SAMesh, P3-SAM): just save their triangle labels as `.npy`. meshcut itself only draws grid maps (`meshcut labels`).

## AI: find and name parts (`segment`)

```bash
meshcut segment figure.stl parts                                   # default auto: separate shells -> components, one shell -> built-in geometric
meshcut segment figure.stl parts --parts 3 --backend kmeans        # spatial groups (k-means, the default up to 0.3.1), no model, no network
meshcut segment figure.stl parts --names head,body,legs --format 3mf   # count and names; names become object names in 3MF/GLB
meshcut segment scene.glb parts --backend components                # separate shells (housing, loose parts)
meshcut segment figure.stl parts --prompt "separate head, arms, legs"  # a language model takes the names from the sentence
```

The result is **always a label map** (one value per triangle). Part 0 is the topmost part (z), then downwards, so names stay stable. The names are stored in `meshcut.json` (`names`) and strictly checked when read (letters, digits, spaces, `- . _`, at most 64 characters, unique).

| Method (`--backend`) | Source | Setup |
|---|---|---|
| `auto` (default) | separate shells → `components`; otherwise `command` if `MESHCUT_SEGMENTER_CMD` is set; otherwise `geometric`. If `geometric` finds no (or not the requested number of) part boundaries, `auto` falls back to `kmeans` and says so in a notice. The output names the method that ran. Known gap: on meshes with non-manifold edges `geometric` can return more than 1024 parts, which is refused; use `--backend kmeans` there. | none |
| `geometric`, `kmeans`, `components` | built in, deterministic, numpy only. `geometric` splits at inner creases above 25° (parts fused into one body); `kmeans` groups by position only (same labels as 0.3.1) | none |
| `command` | local model as a command (PartField, SAMesh, your own script) | `MESHCUT_SEGMENTER_CMD='python my_model.py {input} {output} {parts}'` |
| `http` | hosted service that accepts a GLB and returns `{"labels": [...]}` | `MESHCUT_SEGMENT_URL`, `MESHCUT_SEGMENT_KEY` |

Language model for naming (`--prompt`): `ANTHROPIC_API_KEY` (model via `MESHCUT_LLM_MODEL`, default `claude-sonnet-5-5`) **or** an OpenAI-compatible endpoint with `MESHCUT_LLM_URL`, `MESHCUT_LLM_MODEL`, `MESHCUT_LLM_KEY`. If `MESHCUT_LLM_URL` is set, the endpoint wins; the Anthropic key is only sent to `api.anthropic.com`. The model only receives names and key figures of the parts (position, size), no mesh; its answer is checked (each name exactly once, only known parts).

**Security.** Keys come only from the environment, never from files or arguments, and appear neither in output nor in `meshcut.json`. Remote addresses must be `https` (`http` only for localhost), redirects are not followed, and whatever your own command writes to stderr is not passed on by meshcut. There is network access only if you set it up (`http` segmenter, `--prompt`); `--prompt` with `ANTHROPIC_API_KEY` calls `api.anthropic.com` (or the https endpoint from `MESHCUT_ANTHROPIC_URL` if you set it; the key then goes there).

**Licences of the known models (as of 10.11.2026, check yourself before use):** PartField (NVIDIA) non-commercial only; P3-SAM/Hunyuan3D-Part (Tencent) does not apply in the EU, UK and South Korea according to its licence; SAMesh has no licence file; PartCrafter (MIT) generates parts from an image but does not split an existing mesh. meshcut ships none of them; the adapter only calls what you have set up yourself.

## Using it with AI assistants

meshcut is built to be driven by an AI assistant (Claude, ChatGPT, Codex and others): one command per task, clear error lines, results as files. For example, say:

> "Take the antenna off the robot and close the spot cleanly."
> "Replace the knob with a sphere of the same size, with the same material."
> "Split the model so it fits my 220 × 220 print bed, and check that nothing is missing."

The assistant picks the command (`regions` + `remove`, `regions` + `swap`, `split --max` + `verify`), meshcut executes it exactly. meshcut itself does not understand sentences; it is the reliable execution behind them. Manual modelling goes away: the assistant says what it wants, meshcut handles selection, hole closing, material, UV and normals itself.

The tooling for assistants (harness):

- `meshcut regions model.obj folder` numbers the recognisable elements: connected parts, objects, groups and materials (`regions.png` with numbers in the image, `regions.json` with point, bounding box, area, volume and material). The assistant looks at the image and names the number, without guessing coordinates; alternatively `--at x,y,z` picks the smallest element at a point (for equal sizes the lower number wins) and `--name` a material, object or group (even if the element is listed as "Teil N"; if a name matches several elements, meshcut aborts). The image shows one view: hidden elements have no number in the image (`visible: false` in `regions.json`), but they can still be selected by number, `--at` or `--name`. More than 500 elements are not numbered; then `--at` picks the smallest among the numbered ones.
- `meshcut tools` prints all commands as tool definitions (JSON Schema) that any agent can register as-is. It is generated from the parser and therefore always up to date. The MCP server and the HTTP API also offer `regions`, `remove` and `swap`.
- `remove` and `swap` measure the model itself: the hole is closed by ear clipping in the boundary plane (no new points, each triangle with its own normal). If the surroundings follow a curvature (sphere, cylinder, shell), meshcut fits a paraboloid to the boundary and the first ring of neighbours and fills with intermediate rings on that surface; this only applies to a star-shaped boundary and a curvature of at least 1 % of the hole diameter, a flat surface stays exactly flat. Material and UV values come from the surroundings (the UVs of the intermediate rings from their position, fitted at the boundary), the smoothing of the replacement comes from its shape. A boundary that allows neither a planar triangulation nor a fan is rejected. If the volume of a single closed body changes by more than 2 %, the report states the number. If the boundary follows a sphere (caps up to a hemisphere), the fill becomes a spherical cap; otherwise a paraboloid is used, and if its bulge exceeds 15 % of the hole diameter the fill stays flat instead of putting a spike into empty space. A hole with a non-planar but triangulable boundary (such as a 180° window in a pipe) is filled flat and meshcut says so explicitly (`Hinweis`); `swap` without `--shape` also reports when no shape fits well (deviation above 0.15 of the diagonal). If the hole lies on a UV seam, the new corners get continuous UV values (e.g. 1.02 instead of 0.02); the texture must repeat for that. The replacement has the original's size times `--scale` (0.01 to 100); without a material in the original it stays without material (`usemtl off`). The assistant does not have to pass any parameters (`--shape`, `--axis`, `--scale`, `--material` are only fine-tuning).
- With `swap` without `--shape`, meshcut computes all candidates (box, sphere, cylinder per axis), measures the distance to the original in both directions for each and takes the best; the line "Kandidaten verglichen" shows the values. When closing a hole, ear clipping with slivers is weighed against a fan from the centre.
- The benchmark `bench/edit_bench.py` builds meshes with known ground truth (plate and sphere with a bump, rectangular and C-shaped, free parts to replace), removes/replaces and measures the outer region, open edges, deviation, area, normals, UV, winding, triangle quality and double run, at five scales from 1e-9 to 1e9. The thresholds are at the top of the file and were fixed before measuring; one later relaxation is marked there.
- At the end there is a check line: "von 24 Dreiecken 2 entfernt, 2 neu dazugekommen; die übrigen 22 sind unverändert (Eckpunkt, UV, Normale, Material verglichen)" (of 24 triangles 2 removed, 2 added; the other 22 are unchanged, vertex, UV, normal, material compared). For this meshcut reads the written file back, compares every untouched face and checks material, count and finite coordinates of the new faces; the numbers in the line come from that file. If something is wrong, it aborts and removes the output. The check does not prove that the result looks good; the caps are simple triangles, no remeshing. At most 500,000 faces are edited (split larger meshes with `split` first).

OBJ is carried through completely (material, UV, normals, object and group names, smoothing groups; `mtllib` is copied along). STL, PLY, 3MF and GLB are written here with geometry only (colours, materials, UV are lost); there meshcut checks triangle count and coordinates, and the check line says so. The input file is never overwritten.

## For agents: MCP and HTTP

```bash
meshcut serve --root ./work --mcp          # MCP over stdin/stdout (Claude, Codex and others)
MESHCUT_TOKEN=secret meshcut serve --root ./work --http 8765
```

Tools: `info`, `split`, `segment`, `join`, `verify`, `regions`, `remove`, `swap` (schema via `tools/list` or `GET /v1/tools`). Files are only read and written below `--root`, also not via links or `..`. The HTTP API binds to `127.0.0.1`; without `MESHCUT_TOKEN` it only accepts requests with `Host: localhost` and `Content-Type: application/json` (protection against attacks from the browser). Another address (`--host`) only works with a key (Bearer).

```bash
curl -s -H "Authorization: Bearer secret" -H "Content-Type: application/json" \
  -d '{"input":"figure.stl","outdir":"parts","parts":3}' http://127.0.0.1:8765/v1/segment
```

## One sentence, one verdict

```text
$ meshcut edit kugel.obj "entferne das rote Teil"
Verstanden: entfernen, Element nach der Beschreibung 'rote'.
Entfernt: Region 2 (bump, 72 Dreiecke) entfernt.
Loch geschlossen (1 Rand), Material und UV der Umgebung uebernommen.
Pruefung (aus der geschriebenen Datei): von 2592 Dreiecken 72 entfernt, 120 neu dazugekommen; die uebrigen 2520 sind unveraendert (Eckpunkt, UV, Normale, Material verglichen).
Geschrieben: kugel_edit.obj
Knick am Fuellrand (am Ergebnis gemessen): im Mittel 7.5 Grad, hoechstens 11.3 Grad an 24 Randkanten.
verdict: ok
```

(CLI output is currently German. The sentence here means "remove the red part"; besides German, English keywords such as `remove`, `delete`, `replace`, `swap`, `red`, `largest` are recognised. The output says: removed region 2 (bump, 72 triangles), hole closed with the material and UV of the surroundings, of 2592 triangles 72 removed and 120 added, the other 2520 unchanged, mean crease at the fill boundary 7.5°, at most 11.3° over 24 boundary edges.)

When editing (`edit`, `remove`, `swap`): the user says what should happen; meshcut picks the element, shape and fill itself, checks the result **on the finished output** and says honestly in the last line whether it would rely on it:

| Line | Meaning | Exit code |
|---|---|---|
| `verdict: ok` | hole closed, no visible crease at the boundary, nothing suspicious | 0 |
| `verdict: unsicher - <reason>` | the file is written, but meshcut would take a look (reason in plain words) – "unsicher" = uncertain | 0 |
| `verdict: nicht ok - <reason>` | the file is written, but there is definitely a fault (e.g. the hole is not fully closed, the surface creases sharply) – "nicht ok" = not ok | **2** |

`--json` prints the same as one object (`verdict`, `grund`, `knick_mittel_grad`, `offene_kanten_nachher`, ...). The Python functions and the service also return `verdict` and `reason`; a "nicht ok" is a result there, not an exception. You pick the element with `--region N`, `--name NAME` or `--was "das rote Teil"` / `"das größte"` / `"Teil 7"` (name also as a partial word, material, German colour words). The thresholds are in [`bench/OK_SCHWELLEN.md`](bench/OK_SCHWELLEN.md) and were fixed before the first measurement run; later additions are recorded there with date and reason.

The verdict is "unsicher" (uncertain) when one of these limits is touched (one test per limit): crease at the fill boundary above 25° on average (above 60°: "nicht ok") · volume more than 20 % different · removed area above 30 % of the model (content would have to be invented) · two or more separate holes · flat fill on a curved surface · hole of 2 % of the surface or more in curved surroundings (centre estimated) · no primitive fits (`swap`) · material typo · colours/material/UV are lost in the target format (everything except OBJ) · edges with more than two faces (non-manifold). New open edges are always "nicht ok".

**How good is this on real models?** `bench/real_bench.py` punches a patch of 1, 3 and 6 % of the triangles out of each of 11 freely available third-party models (alecjacobson/common-3d-test-models) and compares with the original (deviation ≤ 2 % of the diagonal, mean normal angle ≤ 30°). As of 17.11.2026, 33 cases: **30 % "ok" and genuinely good (95 % interval 17–47 %) with 0 silent failures; 33 of 33 passed (good or reported; interval 90–100 %).** 6 of these cases are trivial (patch exactly flat, models alligator and woody): **on curved surfaces it is only 4 of 27 = 15 % (interval 6–32 %); that is the honest headline number.** A cross-check with new random seeds and the Stanford bunny (Spock, 36 cases) confirms 0 silent failures. The test set is not blind: the rule below was derived on the same models; a never-used test set is still missing. The goal of 85 % "ok" is **not reached**: on curved models meshcut prefers to report "unsicher" rather than silently pass off an estimate as good. The path there (old filler: 27 % ok, 3 silent failures; smooth filler without the new rule: 7 silent) is in `bench/REAL_RESULTS*.md`. The rule "hole of 2 % or more in curved surroundings" comes from these measurements (fitted on 6 models, checked on 5 others); it is openly declared in the addendum of `bench/OK_SCHWELLEN.md`.

## What exactly is guaranteed

Two levels that must not be mixed up:

**Label mode.** Vertices and triangles stay unchanged; triangles are only distributed among parts. Reassembling the parts gives the same triangle set: same SHA-256, **bit-exact**.

**Cut mode.** Triangles are split at planes. The round trip is still exact, because meshcut stores in `meshcut.json`, for every part triangle, the number of its source triangle and, for every cut triangle, its original coordinates (64 bit). `join` removes the caps and puts the original triangles back; the hash matches the source's. Without the sidecar the geometry stays the same (Hausdorff distance ~ rounding error), only the triangles stay as fine as the cut made them.

**File format and precision.** STL and GLB store 32 bit: the hash is then computed after rounding to float32 (recorded in `meshcut.json` as `precision`). If you **really want 64 bit**, use `--format obj` or `3mf` (text with 17 digits, lossless).

**Round-trip criteria in cut mode** (all in `verify`):
- **Parts unchanged:** every part file has the same hash as when it was written (fragments and caps included). Moved, damaged or swapped parts are caught immediately, even without `--source`.
- **Caps on the cut planes:** every cap triangle lies with all three corners on one of the planes stored in `meshcut.json`. A cut in the wrong place is caught.
- Volume of all parts = volume of the original, area without caps = original area, every part watertight (each edge exactly twice, in opposite directions), Euler characteristic even, hash equal.
- With `--source`: hash of the source file and Hausdorff distance of the parts joined without the sidecar. For large meshes the Hausdorff distance checks a **sample** of the vertices (the text then says so); the certainty comes from the hashes, the Hausdorff distance is an additional, independent cross-check.

Allowed are 1e-9 relative at 64 bit and 1e-4 at 32 bit; for STL/GLB far from the origin the float32 rounding of the coordinates comes on top.

**Units.** 3MF files are converted to millimetres when read (`inch`, `centimeter`, `meter`, `micron`, `foot`); meshcut always writes 3MF in millimetres. The size in the world stays the same, only the numbers change.

**Interrupted writes.** `split` replaces an output folder as a whole: errors and exceptions roll back, and even after a hard abort (power cut, `kill -9`) a journal in the hidden `.meshcut_…` folder determines what happens: the next `split` call on that folder restores the old set (or completes a finished replacement) and reports this on stderr. `join` and `verify` only clean up their own leftovers (marker `.meshcut-staging` or journal, no links) that are older than ten minutes, so they do not disturb a `split` currently running in another process. Two `split` runs into the same folder at the same time are not supported (inside the service a lock makes sure only one tool runs at a time).

### How the cut works

1. Every vertex gets a sign relative to the plane (in front / behind / on the plane). Because the sign is fixed per vertex, both triangles at an edge decide the same way.
2. For each edge crossing the plane, **exactly one** new vertex is created (endpoints sorted, `p = a + t·(b−a)`, `t = da/(da−db)`), and both sides refer to it.
3. The boundary of each part then lies in the plane. Closed outlines are built from it; outer outlines and holes are detected, holes are attached via bridge edges, and the area is triangulated by ear clipping. All boundary points are kept, so the cap closes without a gap.
4. The cap of one part is the mirrored counterpart of the other. With several planes, caps are cut further too and stay pairs.
5. **Triangles lying in the plane** belong to the side behind which the material lies. Zero-area triangles in the plane go to the side of their neighbours.
6. `--snap` (default 1e-12): vertices that are off the plane only by rounding noise (e.g. `cos(90°)` on a sphere) count as *on* the plane. This moves no vertex; it only avoids hairline-crack triangles. `--snap 0` uses the exact sign.

## Python

```python
import kkmeshcut as mc

side = mc.split("examples/torus.stl", "parts", plane=["x=0", "z=0"], verify=True)   # dict from meshcut.json
mc.join("parts", "back.obj")
r = mc.verify("parts", source="examples/torus.stl")      # {'ok': True, 'checks': [...], ...}
print(mc.info("examples/torus.stl")["volume"])

mc.regions("figure.obj", "numbers")                         # numbers/regions.png + regions.json
r = mc.swap("figure.obj", region=3, shape="sphere")         # {'output': 'figure_edit.obj', 'text': '... Pruefung: ...'}
mc.remove("figure.obj", name="Antenna", out="without.obj")
```

The API runs the same commands as the command line (same options with underscores: `no_cap=True`), stays silent on stdout and stderr and raises `mc.MeshcutError` instead of exiting the program. Further down there are `Mesh`, `split_planes`, `split_labels`, `triangle_hash`, `mesh_stats` for your own pipelines with numpy arrays.

## In the browser

**[calyiex.github.io/meshcut](https://calyiex.github.io/meshcut/)** – the same core runs in Pyodide/WebAssembly, nothing is uploaded. Pick a file, set up the cut, save the parts as a ZIP; to join, select all parts together with `meshcut.json` again. Up to 40 MB per file. On every commit the CI tests the page in WebKit (Safari/iPhone engine), Chromium and Firefox: splitting and joining in the browser must reproduce the source hash.

## Limitations (honestly)

- **`split`, `join`, `segment` handle geometry only.** UV coordinates, colours, normals and materials are not carried over there, so textures and vertex colours are not preserved. (`regions`, `remove` and `swap` carry them in OBJ, see below.) Vertices with identical coordinates are merged on read (GLB seams, STL triangle soup).
- **Caps need a watertight, outward-oriented mesh.** Otherwise `split` aborts with a clear message (`--no-cap` cuts anyway, `--flip` flips the orientation).
- **Wedges only in even numbers.** Odd wedge counts would need half-planes.
- **Pins and fits:** `split --dowels` makes round pin holes with clearance for one plane only (no tenons, no dovetails); a hole without room for the wall is left out and reported. Not checked on a real print yet. Editing several objects of one file at once is not available (3MF/GLB with several objects are read as one mesh). manifold3d is only used in the tests as an independent cross-check (volume of the parts against `split_by_plane`), not at runtime.
- **Cap triangulation** is valid and congruent, but not "pretty": ear clipping tends to produce long thin triangles. Not a problem for printing, unsuitable for simulation. If ear clipping hits an emergency case (points exactly on top of each other), `split` reports it.
- **Editing (`remove`/`swap`) – known gaps:** textures in subfolders are not copied along with `--out` into a different folder (only the `.mtl`); OBJ inputs in UTF-16 or with line continuation `\` are rejected; vertex colours (`v x y z r g b`) get no colour for new vertices; a fill that follows neither a sphere nor a flat paraboloid (e.g. a tall spike) stays flat and reduces the volume without its own notice; very large meshes (100,000+ triangles) take seconds because editing uses Python loops; `remove` aborts with a number-range message for coordinates beyond about 1e76.
- **Holes with at least 12 boundary points and a non-planar boundary** (or in curved surroundings) have been filled smoothly by `remove`/`swap` since 0.3: minimum-area triangles in space, refined to the edge length of the boundary, then shifted so the surface joins the boundary and the first ring of neighbours without a jump in curvature. This is an estimate without knowledge of the original; it is often good on organic models (see third-party models above), not on edges and sharp shapes (CAD parts). Smaller holes stay with ear clipping or fan. The triangles of the smooth fill are not "pretty" (long thin ones possible).
- **The shape of the fill is an approximation.** On a real sphere with a smooth boundary it follows the sphere (caps up to a hemisphere; with a jagged boundary, e.g. a selection by centroid, it falls back to a flat fill and the report says so, example −17 % at 65°); otherwise a paraboloid through the boundary and the first ring is used, which can overshoot ellipsoids by about 9 % volume and may lie up to 0.14 of the sphere size off the surface. A hemisphere cap does lie on the sphere, but loses about 6 % volume because of the fixed density (below). Above 2 % volume change the report states the number; below that it stays silent. The notice uses the absolute value of the volume and only applies to a single closed body; for coordinates beyond about 1e100 or below 1e-100 it is missing. The fill has a fixed density (about 240 triangles); for very large caps it becomes coarse. Randomly jagged boundaries are often rejected (self-check, "too tangled"), not filled wrongly; on the test matrix with ellipsoids and spheres this was about 40 %. `swap` replaces an element with the best primitive and only reports that it fits roughly from a deviation of 0.15 of the diagonal.
- **Speed.** The core is numpy; cap triangulation is Python. Measured: `split` with one plane on about 100,000 triangles takes about 5 seconds (including writing and checks), a 3×3×3 grid about 18 seconds; caps with several thousand boundary points take seconds. `remove` takes about 10 seconds on 100,000 triangles.
- **Plane through a concave vertex or an edge of the mesh:** if the parts then touch along an edge, one part is not watertight. `split` reports it ("Teil … ist nicht wasserdicht", part … is not watertight), and so does `verify`.
- **32-bit target format (STL, GLB):** if a plane lies less than about 5e-7 of the mesh size next to a ring of vertices, cap vertices would coincide with mesh vertices after rounding. `split` detects this (test on the rounded parts) and then counts such vertices as on the plane; if the mesh is far from the origin (coarser 32-bit steps), the threshold grows with the distance; if that does not help (also with your own `--snap`), `split` refuses and writes nothing broken. If the 32-bit steps are coarse relative to the mesh size (above 1e-4), `split` says so in a notice; cut surfaces and sums then deviate measurably. The notices are also in the return value of `meshcut.split()` and in `warnings` in the service (not in `meshcut.json`); `verify` then allows the source's rounding error for volume and area. With your own `--snap` your value applies unchanged, and `--verify` then shows whether the files hold.
- **A plane with a negative first number** (`--plane -0.55,-0.43,0.72,4.1`) is read by argparse as an option; `--plane=-0.55,-0.43,0.72,4.1` works.
- **Far from the origin:** for a mesh located more than about 1e5 times its size away from the origin, volume and area fail in `verify` (and at even greater distance watertightness too), even with 64-bit formats; the computation loses digits there. `verify` reports this loudly; it does not stay a silent error. Move the mesh to the origin first.
- **The order of the triangles in a part file is part of the proof.** The caps are at the end of the file; if another program (slicer, mesh editor) rewrites a part file with the same triangles in a different order, `ebenen`, `hash`, `reihenfolge` and `flaeche` fail even though the geometry is the same. Then use `join` without a folder (from the files, approximation) or leave the parts unchanged.
- **`--flip` and the round-trip proof.** `--flip` flips the triangles before splitting; `meshcut.json` and `join` apply to the flipped mesh. A `verify --source` against the original file therefore shows deviations in source and order. `split` says so at the start.
- **3MF with 64 bit.** meshcut writes 3MF with float64 (hash bit-exact); some slicers read 3MF as float32, in which case the bit-exact round trip only holds within meshcut itself.
- **32-bit files and topology.** With STL/GLB, nearby intersection points can coincide when rounded to float32; `verify` may then report `wasserdicht` (watertight) even though the 64-bit set would be fine. If you do not want that, use `--format obj`, `ply` or `3mf`.
- **The sidecar is not a signature.** The hashes in `meshcut.json` prove that nothing was lost or swapped accidentally or unnoticed. Anyone who deliberately rewrites the parts *and* `meshcut.json` together and recomputes all numbers creates a self-consistent set that `verify` without a source cannot tell from a real one. For authenticity towards third parties: `verify --source ORIGINAL` with the original file, or keep the source hash (`source_hash`) separately.
- **Service: one tool at a time.** A call via MCP/HTTP holds the lock until it is finished, and the HTTP service has no limit on concurrent connections (it is meant for trusted users, not the open network); a custom segmentation command may run for up to an hour. If you share the service, protect it with `MESHCUT_TOKEN` and only let trusted users in: every caller can trigger the configured command or the language model (costs).
- **Input files are limited** (protection against files that are small but multiply when expanded): at most 10 million triangles after resolving all instances (GLB nodes, 3MF components), 100,000 node/component visits, 128 MiB unpacked 3MF model file, 5000 corners per face and a work budget for all faces with more than three corners (quads count too; convex quads take a fast path, everything else costs more). This is a cap against hangs, not memory protection: 10 million triangles need several GB of RAM, 3MF files about 20 times the XML size. If you run meshcut as a service for others, also limit the process's memory and runtime yourself.
- **Very large coordinates.** Far from the origin (from about 1e8 times the mesh size) 64 bit runs out of resolution; in STL/GLB (32 bit) already from about 1e5 times. Move the mesh close to the origin first.
- **Editing (`remove`, `swap`) is not an exact cut.** There is no round-trip proof as with `split`; instead meshcut reads the written file back and proves that every untouched face (vertex, UV, normal and material text, order) is unchanged, and checks that no new face lies back-to-back on an existing one (directed duplicate edges). Closing a hole and the replacement are a good, not a perfect choice: planar and concave boundaries are filled by ear clipping from boundary points (for concave holes on a curved surface the cap stays flat: in the benchmark it loses about 8 % area there), star-shaped holes on a curved surface follow the curvature; islands in the hole (a kept triangle in the middle of the boundary) are not detected; replacements are box, cylinder and sphere at the size of the original (no reproduction of the shape, no texture recomputation, the UVs take the original's range). If the model has no UVs or normals, meshcut does not write any either.
- **Elements are named by order.** The numbers from `regions` apply to exactly this file in its current state; renumber after an edit. Elements are connected parts (via identical vertex positions; UV seams do not separate anything), objects, groups and materials; elements with the same faces as an earlier one are not listed twice. Lines and points (`l`, `p`) of an OBJ are not carried over (meshcut says so).
- **The built-in methods are simple.** `kmeans` splits by position, not by meaning; real part recognition (arm, handle, wheel) needs a model via `command` or `http`. This is intentional: meshcut guarantees what comes after the map, not the quality of the map.
- **At most 1024 parts** (`--grid`, `--max`): checked before cutting.
- Non-manifold vertices where two parts touch at only one point are allowed; `verify` counts them separately for the Euler characteristic.

## Development

```bash
pip install -e ".[check]"     # pytest, hypothesis, trimesh, manifold3d (cross-checks)
python -m pytest -q tests
MESHCUT_EXAMPLES=300 python -m pytest -q tests/test_property.py     # more thorough
```

Among other things the tests check (findings from the review rounds are in `tests/test_review.py`, including the hard abort with `os._exit`): random planes, planes through vertices/edges/faces (hypothesis), triangles in the plane, wedges around an axis, torus/hollow sphere (holes and islands in the cap), all five formats, crash injection while writing, foreign files in the output folder and the comparison with trimesh and manifold3d. On top of that there is a mutation test (371 deliberately planted bugs in core, editing (159 of them), AI layer and service; each one is caught by the tests; `python tests/mutate.py`) as well as tests for the AI adapters (local fake services), MCP and HTTP API. The browser version is kept as a copy in `docs/kkmeshcut.py`; a test makes sure both files are identical.

Licence: MIT, © K&K AI.
