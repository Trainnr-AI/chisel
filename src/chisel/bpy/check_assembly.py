"""Can it be built? Slide each part in, in build order, along its insertion direction, against what is already there."""

built = [Solid(o) for o in meshes(ARGS.get("base", []))] if ARGS.get("base") else []
results = []
for step in ARGS["steps"]:
    names = step["parts"] if isinstance(step["parts"], list) else [step["parts"]]
    direction = axis_vector(step.get("from", "Z")).normalized()  # the side the parts come in from
    distance, step_mm = step.get("distance_mm", 20.0), step.get("step_mm", 0.5)
    allow = set(step.get("allow_final", []))  # designed press fits / contacts at the final position
    against = [Solid(o) for o in meshes(step["against"])] if step.get("against") else built
    blocked = None
    for i in range(int(distance / step_mm), -1, -1):
        offset = direction * (i * step_mm / MM)
        moving = [Solid(obj(n), offset) for n in names]
        for m in moving:
            for s in against:
                if (i > 0 or s.name not in allow) and m.near(s, 0) and m.intersects(s):
                    blocked = {"part": m.name, "by": s.name, "at_mm": round(i * step_mm, 2)}
                    break
            if blocked:
                break
        if blocked:
            break
    results.append({"parts": names, "ok": blocked is None, "blocked": blocked})
    built += [Solid(obj(n)) for n in names]

emit({"steps": results, "failed": [r["parts"] for r in results if not r["ok"]]})
