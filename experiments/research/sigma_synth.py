"""Which property of two plays decides how a no-reg correction is split? A synthetic test (gap search, researcher, 2026-12-28).

No environment: two plays of T = 100 steps are given as rows (s, s', a) with mean visits per round. Honest play rests on step H,
the exploit on step E; both may also have extra steps. The network, its initialisation, Adam and the loss (one pair, the exploit
ahead by D) are the ones of the real fit (src/pbrr_core.py). Prints the correction on H and E, S/D and sigma, mean over inits.

    .venv/bin/python experiments/research/sigma_synth.py [layers=3 width=256 epochs=200 inits=4 opt=adam|gd lr=0.001 cases=all|short]

``opt=gd`` = gradient descent with the whole gradient scaled to a fixed length: the same speed overall as Adam, but a weight whose
input is rare moves little. If rare steps matter only through Adam, they stop mattering here.
"""
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import numpy as np  # noqa: E402
import optax  # noqa: E402

from src.pbrr_core import mlp_apply, mlp_init  # noqa: E402

KW = dict(a.split("=", 1) for a in sys.argv[1:])
L, W, EP, INITS = (int(KW.get(k, v)) for k, v in (("layers", 3), ("width", 256), ("epochs", 200), ("inits", 4)))
OPT, LR, CASES = KW.get("opt", "adam"), float(KW.get("lr", 1e-3)), KW.get("cases", "all")
NS, NA, T, D = 160, 5, 100.0, float(KW.get("D", 8700))
RMAX = 160 if CASES == "all" else 32


def unit_length():
    return optax.GradientTransformation(lambda p: (), lambda g, s, p=None: (jax.tree_util.tree_map(
        lambda x: x / (optax.global_norm(g) + 1e-30), g), s))


tx = optax.adam(LR) if OPT == "adam" else optax.chain(unit_length(), optax.trace(0.9), optax.scale(-LR))


def loss(p, X, nh, ne):
    g = mlp_apply(p, X)
    d = -D + (nh - ne) @ g
    return jnp.logaddexp(0.0, -d)                                    # honest play preferred


@jax.jit
def fit(keys, X, nh, ne):
    def one(k):
        p = mlp_init(k, [2 * NS + NA] + [W] * (L - 1) + [1], "torch_default")
        s = tx.init(p)

        def body(_, c):
            u, s2 = tx.update(jax.grad(loss)(c[0], X, nh, ne), c[1], c[0])
            return optax.apply_updates(c[0], u), s2
        p, _ = jax.lax.fori_loop(0, EP, body, (p, s))
        return mlp_apply(p, X)
    return jax.vmap(one)(keys)


def case(name, rows):
    """rows: [(s, s2, a, visits by honest, visits by exploit)]; the first is H, the second E. Resting visits fill up to T."""
    X, nh, ne = np.zeros((RMAX, 2 * NS + NA), np.float32), np.zeros(RMAX), np.zeros(RMAX)
    for i, (s, s2, a, h, e) in enumerate(rows):
        X[i, s] = X[i, NS + s2] = X[i, 2 * NS + a] = 1.0
        nh[i], ne[i] = h, e
    nh[0] += T - nh.sum()
    ne[1] += T - ne.sum()
    g = np.asarray(fit(jax.random.split(jax.random.PRNGKey(0), INITS), jnp.asarray(X), jnp.asarray(nh, jnp.float32), jnp.asarray(ne, jnp.float32)), float)
    up, dn = g @ nh, g @ ne
    print(f"{name:74s} | H {g[:, 0].mean():6.1f}  E {g[:, 1].mean():6.1f} | S/D {((up - dn) / D).mean():.2f} | sigma {(up / (up - dn)).mean():.2f} (sd {(up / (up - dn)).std():.2f})", flush=True)


H, E = 0, 1
new = lambda i: 10 + i                                               # cells no other row uses


def extra(m, w, side, base=0, a=1, chain=None, into=None):
    """m extra steps visited w times each by one play. Own cells; ``chain``: consecutive cells; ``into``: the last one enters it."""
    out = []
    for i in range(m):
        s, s2 = (new(base + i), new(base + i + 1)) if chain else (new(base + 2 * i), new(base + 2 * i + 1))
        if into is not None and i == m - 1:
            s2 = into
        out.append((s, s2, a, w if side == "h" else 0.0, w if side == "e" else 0.0))
    return out


if __name__ == "__main__":
    print(f"net {L}x{W}, {EP} epochs, {INITS} inits, D {D:.0f}, {OPT} lr {LR}")
    rest = lambda ah, ae: [(H, H, ah, 0, 0), (E, E, ae, 0, 0)]
    if CASES == "short":
        case("two resting steps", rest(0, 0))
        for w in (0.01, 1.0):
            case(f"  + 16 exploit steps, {w} visits each", rest(0, 0) + extra(16, w, "e"))
            case(f"  + 16 honest steps, {w} visits each", rest(0, 0) + extra(16, w, "h"))
        sys.exit()
    case("two resting steps, nothing shared", rest(0, 4))
    case("two resting steps, same action", rest(0, 0))
    for m in (1, 4, 16, 60):
        case(f"  + {m} exploit steps, 0.2 visits each", rest(0, 0) + extra(m, 0.2, "e"))
    for m in (4, 16, 28):
        case(f"  + {m} honest steps, 1 visit each", rest(0, 0) + extra(m, 1.0, "h"))
    case("  + 16 exploit steps, 0.01 visits each", rest(0, 0) + extra(16, 0.01, "e"))
    case("  + 16 exploit steps, 1 visit each", rest(0, 0) + extra(16, 1.0, "e"))
    case("  + 16 exploit steps, own action, nothing shared", rest(0, 0) + extra(16, 0.2, "e", a=3))
    case("  + 28 honest and 40 exploit steps, different actions", rest(0, 0) + extra(28, 1.0, "h", a=1) + extra(40, 0.2, "e", base=60, a=2))
    case("  + 28 honest and 40 exploit steps, same action", rest(0, 0) + extra(28, 1.0, "h", a=1) + extra(40, 0.2, "e", base=60, a=1))
