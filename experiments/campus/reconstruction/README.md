# Ruoshui reconstruction tools

Local evidence and measurement tools, separate from the web product. Run from repository root, with the existing OpenCV/NumPy environment in outputs/library/env. For commands and current output layout, see ../README.md (产物管理). No new Python environment, database, or external model is required.

    py=outputs/library/env/bin/python
    tool=experiments/campus/reconstruction/reconstruct.py
    "$py" "$tool" status --verify-hashes
    "$py" "$tool" region
    "$py" "$tool" region 若水广场及若水路
    "$py" "$tool" --help

## Evidence workflow

1. Read status and the existing region index. Choose actual candidate pointers, not the greatest version number. Existing region-index.json and local-sources.json own source annotations. Do not copy annotations or automatically assign region labels.
2. Use manifest with explicit image roots, then retrieve with one or more seed images. Output paths must be new. macOS Vision is a candidate ranker, not a verified place classifier. Cache and compiled tool remain local; RAW/video require explicit derived previews. Never scan unrelated photos. Capture sequences and duplicate images are not independent viewpoints.
3. Use match on two files. SIFT reciprocal matches and held-out homography are screening evidence, not reliable metric registration. High homography consistency flags possible insufficient parallax. Low matches do not exclude same place. Inspect correspondence semantics and history.
4. Use pose, triangulate and fit with explicit named frames, calibrated cameras, measured pixel correspondences, independent holdout observations and provenance. The JSON examples and actual prior benchmark reports are in outputs/studies/geometry-feedback-pilot/. Input contracts documented in geometry.py and solve_case.py and their tests. Geometry coordinates are not meters unless scale was separately established. Do not accept a low residual as physical truth.
5. Use patch on the fit input with a new folder under outputs/studies/. Optional --reference takes the actual held-out original image; caller confirms identity. Each variant must pass its own holdout gate. Creates only editable landmark triangles/points, separate .blend, projection verification after reopen and optional reference overlay. It never loads or writes a campus source scene. Centered square-pixel cameras only. Failed/rejected groups remain in the report, not the candidate mesh.
6. Agent reviews the diagnostic and determines whether a region candidate is warranted. Follow existing region version, source hash and visual acceptance rules in ../README.md. No automated promotion. Actual complete-building parameter updates, dedicated VPR, semantic segmentation and cross-view evidence automation are unfinished.

## Real local replay

    p=outputs/studies/geometry-feedback-pilot
    "$py" "$tool" pose "$p/pose-example-input.json" "$p/new-pose-result.json"
    "$py" "$tool" triangulate "$p/tri-example-input.json" "$p/new-tri-result.json"
    "$py" "$tool" patch "$p/parameter-fit/blender-loop/case.json" "$p/new-patch" --reference outputs/library/sfm50/images/102_0279.jpg
    "$py" -m unittest discover -s experiments/campus/reconstruction -p 'test_*.py' -v

Use new output names each time. Tests are synthetic and tracked; actual photo fixtures and smoke output remain private. Historical prototype sources under outputs/studies/geometry-feedback-pilot/ are frozen snapshots for report reproducibility, not active tooling. The local retrieval feature cache remains shared with the original prototype. Other research (Sculta, tree assets, old survey approaches) stays in existing study directories; do not promote it just because it exists.

status reads live links and report statuses. Optional hash checking only checks selected candidates with a recorded candidate SHA256 and path; not_recorded means no self-hash in that report, not a verification pass. It does not authorize model promotion.
