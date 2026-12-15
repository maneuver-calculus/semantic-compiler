"""Deterministic illustrative relationships. Never called by research builds."""
from hashlib import sha256

from .inputs import KINDS, SCHEMA


def fixtures(index):
    data = dict(schema=SCHEMA, synthetic=True, source="Synthetic lab",
                **{k: [] for k in KINDS})
    special = {"T1053.002": (2, 0), "T1053.005": (6, 2), "T1124": (3, 3)}
    names = {"T1053.005": ["schtasks.exe", "Register-ScheduledTask", "Task Scheduler COM API",
                           "Management console", "Management provider", "Scheduler service"],
             "T1124": ["Clock API", "Calendar display", "Time service query"]}
    for tid, row in index["rows"].items():
        seed = int(sha256(tid.encode()).hexdigest()[:8], 16)
        n = 1 + seed % 5
        n, reached = special.get(tid, (n, (seed // 5) % (n + 1)))
        core = "demo:" + tid
        signal = "signal:" + tid
        shared = tid in ("T1543.003", "T1569.002")
        if shared:
            signal = "event:7045"
            reached = n
        span = reached == n
        ids = [f"{tid}/{i+1}" for i in range(n)]
        for i, key in enumerate(ids):
            implementation = dict(id=key, technique=tid, maneuver=core,
                                  name=names[tid][i] if tid in names else f"Variant {i+1}")
            if tid == "T1124":
                implementation["atlas_core"] = "T1124-clock"
            data["implementations"].append(implementation)
            available = i < reached or i % 3 == 2 or tid == "T1053.002"
            data["telemetry"].append(dict(id="trace:"+key, implementation=key,
                status="available" if available else "unavailable", environment="Lab"))
            if i >= reached:
                data["gaps"].append(dict(id="review:"+key, implementation=key,
                    kind="rule" if available else "telemetry", basis="Illustrative lab review",
                    environment="Lab"))
        if shared:
            if tid == "T1543.003":
                data["observables"].append(dict(id=signal, name="Service installed",
                    spans=["demo:T1543.003", "demo:T1569.002"]))
        else:
            name = {"T1053.005": "Task registration event 4698", "T1124": "Clock read trace"}.get(
                tid, "Modeled event")
            data["observables"].append(dict(id=signal, name=name, **(
                dict(spans=[core]) if span else dict(implementations=ids))))
        if not reached:
            continue
        rule = "rule:" + tid
        condition = {"T1124": "Clock read trace recorded in the lab",
                     "T1053.005": "Task registration matches the two lab profiles"}.get(
                         tid, "Illustrative event condition")
        data["rules"].append(dict(id=rule, observables=[signal], conditions=[condition],
            robustness=1 + (seed // 7) % 5, precision=["High", "Moderate"][seed % 2],
            tested=True, **(dict(spans=[core]) if span else dict(implementations=ids[:reached]))))
        data["validations"].append(dict(id="test:"+tid, rule=rule, implementation=ids[0],
            result="pass" if seed % 4 else "fail", environment="Lab"))
    data["chains"].append(dict(id="lab-sequence", name="Illustrative sequence",
        steps=["demo:T1124", "demo:T1053.005", "demo:T1543.003", "demo:T1569.002"]))
    return data
