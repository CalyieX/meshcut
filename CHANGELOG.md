# Changelog

## Unreleased (branch `ki-niveau`, not published)

### Changed default
- **`segment` now defaults to `--backend auto` instead of `kmeans`.** `auto` picks `components` for separate shells, a model command if
  `MESHCUT_SEGMENTER_CMD` is set, otherwise the new built-in `geometric` method. If `geometric` finds no part boundary (or not the requested
  number), `auto` falls back to `kmeans` and prints a notice. The output names the method that ran.
  **Known gap:** on meshes with non-manifold edges `geometric` can return more than 1024 parts, which `split` refuses, so `segment` returns
  nothing where 0.3.1 returned two parts (2 of 100 merged meshes in the second blind run). Not fixed yet; use `--backend kmeans` there.
  To get exactly the 0.3.1 result, use `--backend kmeans` (labels and files bit-identical to 0.3.1, checked by `bench/ki/bestand.py`). Library calls `segment_file`/`segment_mesh` without `backend` follow the same default.

### Added
- Verdict of `remove`/`swap` detects detail under the hole and folded fills (`unsicher`); 21 of 103 reference outputs get a stricter verdict
  with unchanged geometry.
- `split --cap auto` for meshes with holes.
- Filler as a plug-in: `--filler builtin|pmp|command` (`command` runs a separately installed filler such as CGAL; meshcut checks its result).
- `split --dowels` (pin holes with clearance, positions after mapbox/polylabel, ISC) and `meshcut testpiece`.
- `segment --backend geometric` and label transfer from a model that returns its own mesh.

### Fixed
- `serve`: a rejected request (401/413/...) is answered even when the client reads late (small body is drained before closing).
