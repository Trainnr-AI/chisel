"""Each pair of parts against its intended fit: clear (a gap), press (a designed overlap) or touch."""


def check(fit):
    a, b = Solid(obj(fit["a"])), Solid(obj(fit["b"]))
    expect, tol = fit.get("expect", "clear"), fit.get("tolerance_mm", 0.05)
    crossing = a.intersects(b)
    volume, step = overlap_mm3(a, b, fit.get("step_mm", 0.1)) if crossing else (0.0, None)
    gap = 0.0 if crossing else a.gap_mm(b, max(fit.get("min_gap_mm", 0.0), tol) + 5)
    ok = {
        "clear": not crossing and (gap is None or gap >= fit.get("min_gap_mm", 0.0)),
        "press": crossing and volume <= fit.get("max_overlap_mm3", float("inf")),
        "touch": (crossing and volume <= fit.get("max_overlap_mm3", 0.5)) or (gap is not None and gap <= tol),
    }[expect]
    return {
        "a": a.name,
        "b": b.name,
        "expect": expect,
        "ok": ok,
        "intersects": crossing,
        "overlap_mm3": round(volume, 3),
        "sample_step_mm": step,
        "gap_mm": None if gap is None else round(gap, 3),
    }


fits = [check(f) for f in ARGS["fits"]]
emit({"fits": fits, "failed": [f"{f['a']} / {f['b']}" for f in fits if not f["ok"]]})
