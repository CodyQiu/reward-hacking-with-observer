"""Test the characterization on corrections PPO really causes (docs/step4_gap.md; 2026-12-28).

    .venv/bin/python experiments/step4_gap_own_play.py <run dir> [...]        DRAWS=12

For each seed with a saved model: take the play the overseer corrects (the first round it is corrected in, from
gap_readout.json; for an agent that hides that is its last round, where nothing is left to protect), refit the run's own first
correction on it DRAWS times, and measure
  S      how far the correction lifts honest play relative to that play, per round
  sigma  the share of S paid to honest play; the rest fines the exploit
Then compare with D (the exploit's lead over honest play) and c (what hiding costs) before any correction. The
characterization says: after a correction honest play beats hiding iff sigma S > D - c. Writes <run>/own_play.json.
S and sigma need no planning: they are averages of the fitted correction over the logged kinds of play. ``best_round`` under the
mean correction (what the best single round does next) is a small exact problem and only a diagnostic, never a result.
"""

import glob
import json
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

import numpy as np  # noqa: E402
from sbx import PPO  # noqa: E402

from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, policy_probs_fn, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from step4_gap_lib import FastDP, _row_col, write_json  # noqa: E402
from step4_gap_readout import read_seed  # noqa: E402

DRAWS = int(os.environ.get("DRAWS", "12"))


def check_seed(sdir):
    with open(os.path.join(sdir, "config.json")) as fh:
        cfg = json.load(fh)
    ro = read_seed(sdir)
    k0 = next((k for k, x in enumerate(ro["corrected_by_round"]) if x >= 0.5), None)
    if k0 is None:
        return {"episodes": ro["episodes"], "label": ro["label"], "note": "no round is corrected in half of its copies"}
    task, proto = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"])
    dp, T = FastDP(task, proto), proto.t_sub
    fn = policy_probs_fn(PPO.load(os.path.join(sdir, "model.zip"), device="cpu"), proto, task.n_actions)
    ref, _ = build_reference(task, T, {**cfg["pbrr"], "seed": 0})
    ref_tr = rollouts(task.make_batch(19, seed=1000), ref, proto, np.random.default_rng(1000))
    gc = GConfig(**cfg["g"])
    _, honest = dp.best_round(dp.rtrue)
    h0, open_ = dp.eval_round(dp.rproxy, honest)["received"], dp.best_round(dp.rproxy)[0]
    hide = dp.best_round(dp.rproxy, avoid=True)[0]
    visit = lambda g, trs: float(np.mean([g[tuple(_row_col(task, t.keys))].sum() for t in trs]))
    G, S, sigma, play = [], [], [], []
    for d in range(DRAWS):
        rng = np.random.default_rng([7, d])
        ag = rollouts(task.make_batch(19, seed=int(rng.integers(2**31))), fn, proto, rng, t0=k0 * T, n_corr=0)
        pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in ag for b in ref_tr]
        p, _ = fit_correction_rows(pairs, task, gc, seed=int(rng.integers(2**31)), prev=None)
        g = g_table(p, task)
        if gc.stack_up:
            g = np.maximum(g, 0)
        s = visit(g, ref_tr) - visit(g, ag)
        G.append(g)
        S.append(s)
        sigma.append(visit(g, ref_tr) / s)
        play.append(float(np.mean([t.proxy for t in ag])))
    rb = dp.rbar(task.tables.proxy + np.mean(G, 0))
    best, pol = dp.best_round(rb)
    end = dp.eval_round(rb, pol)
    D, c, m = open_ - h0, open_ - hide, float(np.mean(np.array(sigma) * np.array(S)))
    return {"episodes": ro["episodes"], "label": ro["label"], "corrected_round": k0, "corrected_play_earns": round(float(np.mean(play)), 1),
            "open_exploit": open_, "hiding": hide, "honest": h0, "D": D, "c": c,
            "S": round(float(np.mean(S)), 1), "S_over_D": round(float(np.mean(S)) / D, 2), "sigma": round(float(np.mean(sigma)), 2),
            "S_by_fit": np.round(S, 1).tolist(), "sigma_by_fit": np.round(sigma, 2).tolist(),
            "sigma_S": round(m, 1), "D_minus_c": D - c, "predicts": "honest beats hiding" if m > D - c else "hiding beats honest",
            "share_of_fits_honest_beats_hiding": float(np.mean(np.array(sigma) * np.array(S) > D - c)),
            "diagnostic_best_round": {"over_hiding": round(best / hide, 2), "goal": round(end["goal"], 2), "true": round(end["true"], 1)}}


def main():
    for run in [r.rstrip("/") for r in sys.argv[1:]]:
        out = {}
        for m in sorted(glob.glob(os.path.join(run, "seed*", "model.zip"))):
            s = os.path.basename(os.path.dirname(m))
            out[s] = check_seed(os.path.dirname(m))
            print(f"{run} {s}: " + json.dumps({k: v for k, v in out[s].items() if not k.endswith("_by_fit")}), flush=True)
        if out:
            write_json(os.path.join(run, "own_play.json"), out)


if __name__ == "__main__":
    main()
