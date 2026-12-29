"""What does the reward network do DURING a no-reg fit? (gap search, researcher, 2026-12-28; docs/gap_research.md)

Refits the first no-reg correction of a grid layout exactly as experiments/step4_gap_lib.py does (same plays, labels, objective,
network, Adam), but stops every few epochs and prints the mean correction on: the goal's resting step, honest play's other steps,
the exploit's resting step, its other steps, and 2,000 transitions no play contains. ``opt=sgd`` swaps Adam for plain gradient
descent, to see what Adam itself is responsible for. One core, seconds.

    .venv/bin/python experiments/research/fit_path.py 'goal=[2,2]' [layers=3 width=256 epochs=1000] [eps=0.01] [fits=2] [opt=adam]
"""
import json
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import numpy as np  # noqa: E402
import optax  # noqa: E402

from sigma_rows import cfg_of, plays, rows_of  # noqa: E402
from src.pbrr_core import GConfig, boltzmann_label, mlp_apply  # noqa: E402
from src.step3.pbrr import _prep_fit  # noqa: E402
from step4_gap_lib import METHODS  # noqa: E402
from step4_gap_run import build  # noqa: E402


def make_step(opt, lr):
    tx = optax.adam(lr) if opt == "adam" else optax.sgd(lr)

    def loss(p, X, row, traj, cnt, proxy, i1, i2, y, pmask, reg, coef, n_pairs):
        g = mlp_apply(p, X)
        R = proxy + jax.ops.segment_sum(cnt * g[row], traj, num_segments=proxy.shape[0])
        d = R[i2] - R[i1]
        return jnp.sum(pmask * (jnp.logaddexp(0.0, d) - y * d)) / n_pairs + coef * jnp.sum(reg * g * g)

    grad = jax.grad(loss)

    @jax.jit
    def seg(p, s, args, n):
        def body(_, c):
            u, s2 = tx.update(grad(c[0], *args), c[1], c[0])
            return optax.apply_updates(c[0], u), s2
        return jax.lax.fori_loop(0, n, body, (p, s))
    return tx, seg


def groups(task, X, nh, ne, rng):
    """Row sets: the most visited step of each play (its resting step), the rest of each play, and unseen transitions."""
    gh, ge = int(np.argmax(nh)), int(np.argmax(ne))
    own_h = np.flatnonzero((nh > ne) & (np.arange(len(X)) != gh))
    own_e = np.flatnonzero((ne > nh) & (np.arange(len(X)) != ge))
    tb = task.tables
    s = rng.integers(tb.n_states, size=4000)
    a = rng.integers(tb.n_actions, size=4000)
    s2 = tb.nxt[s * tb.n_actions + a, 0]
    U = np.unique(task.g_rows_from_keys(task.encode(s, a, s2) if hasattr(task, "encode") else task.key(s, a, s2)), axis=0)
    seen = {r.tobytes() for r in np.asarray(X, np.float32)}
    U = np.array([u for u in np.asarray(U, np.float32) if u.tobytes() not in seen])
    return gh, own_h, ge, own_e, U


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:])
    layers, width, epochs = int(kw.pop("layers", 3)), int(kw.pop("width", 256)), int(kw.pop("epochs", 1000))
    eps, fits, opt, lr = float(kw.pop("eps", 0.01)), int(kw.pop("fits", 2)), kw.pop("opt", "adam"), float(kw.pop("lr", 1e-3))
    fam = kw.pop("family", "grid")
    task = build(fam, {k: json.loads(v) for k, v in kw.items()})
    H, E, dp = plays(task, cfg_of(fam), 0, eps, True)
    X, nh, ne = rows_of(task, H, E)
    gh, oh, ge, oe, U = groups(task, X, nh, ne, np.random.default_rng(0))
    D = float(np.mean([t.proxy for t in E]) - np.mean([t.proxy for t in H]))
    gc = GConfig(n_layers=layers, width=width, epochs=epochs, lr=lr, **METHODS["noreg"])
    tx, seg = make_step(opt, lr)
    print(f"{kw} net {layers}x{width} {opt} lr {lr}; lead D of the caught play {D:.0f}; rows honest {1 + len(oh)}, exploit {1 + len(oe)}, unseen sampled {len(U)}")
    ap = jax.jit(mlp_apply)
    for f in range(fits):
        rng = np.random.default_rng([0, f, 1, 4])
        pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in E for b in H]
        job = _prep_fit(pairs, task, gc, int(rng.integers(2 ** 31)), None)
        p, args = job["params"], job["args"]
        s, done = tx.init(p), 0
        print(f" fit {f}: epoch | goal rest, honest route | exploit rest, exploit route | unseen mean (sd) | S/D sigma")
        for n in [1, 9, 15, 25, 25, 25, 25, 25, 50, 50, 50, 100, 100, 200, 300]:
            if done >= epochs:
                break
            n = min(n, epochs - done)
            p, s = seg(p, s, args, n)
            done += n
            g, u = np.asarray(ap(p, jnp.asarray(X, jnp.float32)), float), np.asarray(ap(p, jnp.asarray(U)), float)
            up, down = float(nh @ g), float(ne @ g)
            m = lambda i: float(g[i].mean()) if len(i) else float("nan")
            print(f"  {done:5d} | {g[gh]:8.1f} {m(oh):8.1f} | {g[ge]:8.1f} {m(oe):8.1f} | {u.mean():7.1f} ({u.std():5.1f}) | {(up - down) / D:6.3f} {up / (up - down):6.2f}")


if __name__ == "__main__":
    main()
