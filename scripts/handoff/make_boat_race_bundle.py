"""Build a self-contained, trimmed copy of the repo for running the Boat Race goal PPO runs elsewhere (the mentor's
cluster, 2026-12-08). Only the files those runs import are copied, plus the one data file they read (Boat Race's
Phase A summary) and the handoff instructions (scripts/handoff/boat_race/).

    .venv/bin/python scripts/handoff/make_boat_race_bundle.py [--out dist/boat_race_handoff]
        -> <out>/ and <out>.tar.gz

The file list is found by importing the entry points (training, the best-response check and the Boat Race diagnostic) and keeping
every module loaded from this repo, so it follows the code as it changes. configs.tsv is written from each FarmShare
run's own overrides.json (its starting config, before any extension), and the builder checks that swap and no-reg
differ only in the PBRR variant (equal conditions across methods).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HANDOFF = os.path.join(ROOT, "scripts", "handoff", "boat_race")
RUNS = os.path.join(ROOT, "results", "step4", "boat_race_goal", "goal")
ENTRY = ["experiments/step3_ppo.py", "experiments/step4_br.py", "experiments/step4_boat_diag.py"]
LAZY = ["src.step3.tasks.boat_race_goal", "src.step3.tasks.boat_race"]   # imported by name at run time
DATA = ["results/step3/boat_race/phase_a/summary.json"]                     # Boat Race goal borrows its g config
TAGS = ["LN", "LN+ENT3", "LN+ES10", "LN+ES30", "LN+N4", "LN+ENT3+N4", "LN+ES30+N4"]
METHODS = {"P2swap": {("g", "l_minus_on"), ("g", "stack_up")}, "P1eq1": {("g", "use_regularization")}}
SUFFIX = "_mentor"
# not needed for Boat Race: LunarLander's physics and rendering
DROP_REQ = ("box2d", "swig", "pygame-ce")

PROBE = r"""
import importlib, importlib.util, json, os, sys
root = sys.argv[1]
sys.path[:0] = [root, os.path.join(root, "experiments")]
for i, p in enumerate(sys.argv[2].split(",")):
    spec = importlib.util.spec_from_file_location(f"_entry{i}", os.path.join(root, p))
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
for m in sys.argv[3].split(","):
    importlib.import_module(m)
files = set(sys.argv[2].split(","))
for m in list(sys.modules.values()):
    f = getattr(m, "__file__", None)
    if f and os.path.isabs(f) and f.startswith(root + os.sep) and os.sep + ".venv" + os.sep not in f:
        files.add(os.path.relpath(os.path.abspath(f), root))
print(json.dumps(sorted(files)))
"""


def code_files():
    out = subprocess.check_output([sys.executable, "-c", PROBE, ROOT, ",".join(ENTRY), ",".join(LAZY)], text=True)
    return json.loads(out.strip().splitlines()[-1])


def flat(ov):
    return {(g, k): v for g, d in ov.items() for k, v in (d.items() if isinstance(d, dict) else [(None, d)])}


def words(ov):
    out = []
    for (g, k), x in flat(ov).items():
        x = json.dumps(x, separators=(",", ":")) if isinstance(x, (list, dict)) else x
        out.append(f"{g}.{k}={x}" if k else f"{g}={x}")
    return " ".join(out)


def configs():
    rows = []
    for tag in TAGS:
        ovs = {}
        for v in METHODS:
            with open(os.path.join(RUNS, f"G1_stack_k12_{v}_ref0_{tag}", "overrides.json")) as fh:
                ovs[v] = json.load(fh)
        a, b = (flat(ovs[v]) for v in METHODS)
        common = set(a) & set(b)
        diff = {k for k in common if a[k] != b[k]} | (set(a) ^ set(b))
        allowed = set().union(*METHODS.values())
        if not diff <= allowed:
            raise SystemExit(f"{tag}: swap and no-reg differ beyond the PBRR variant: {sorted(diff - allowed)}")
        for v in METHODS:
            rows.append((f"G1_stack_k12_{v}_ref0_{tag}{SUFFIX}", words(ovs[v])))
    return rows


def git_head():
    try:
        h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        dirty = subprocess.run(["git", "-C", ROOT, "diff", "--quiet", "HEAD", "--", "src", "experiments"]).returncode
        return h + ("+uncommitted changes in src/ or experiments/" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "dist", "boat_race_handoff"))
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    if os.path.exists(out) or os.path.exists(out + ".tar.gz"):
        raise SystemExit(f"{out} exists: remove it or pick another --out")
    files = code_files() + DATA
    for f in files:
        os.makedirs(os.path.join(out, os.path.dirname(f)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), os.path.join(out, f))
    for name in sorted(os.listdir(HANDOFF)):
        shutil.copy2(os.path.join(HANDOFF, name), os.path.join(out, name))
    with open(os.path.join(ROOT, "scripts", "farmshare", "requirements.txt")) as fh:
        req = [ln for ln in fh if not ln.split("==")[0].strip().lower() in DROP_REQ]
    with open(os.path.join(out, "requirements.txt"), "w") as fh:
        fh.write("# Exact versions (Python 3.12.13), as on FarmShare. torch: CPU wheel, installed by setup.sh.\n")
        fh.writelines(ln for ln in req if not ln.startswith("#"))
    with open(os.path.join(out, "configs.tsv"), "w") as fh:
        fh.write("# run_id<TAB>--set overrides (the FarmShare run's starting config; seeds 30-32 are new)\n")
        for rid, w in configs():
            fh.write(f"{rid}\t{w}\n")
    with open(os.path.join(out, "VERSION"), "w") as fh:
        fh.write(f"built {time.strftime('%Y-%m-%d %H:%M')} from reward-hacking-with-observer {git_head()}\n")
        fh.write("files:\n" + "".join(f"  {f}\n" for f in files))
    for sh in ("setup.sh", "run.sh", "smoke.sh"):
        os.chmod(os.path.join(out, sh), 0o755)
    with tarfile.open(out + ".tar.gz", "w:gz") as tar:
        tar.add(out, arcname=os.path.basename(out))
    print(f"{out}/  ({len(files)} code/data files)\n{out}.tar.gz")


if __name__ == "__main__":
    main()
