
from itertools import count

def eliminate(e):
    if isinstance(e, str):
        return e

    op, *a = e

    if op == "->":
        return ("|", ("~", eliminate(a[0])), eliminate(a[1]))

    if op == "<->":
        return eliminate(("&", ("->", a[0], a[1]),
                               ("->", a[1], a[0])))

    return (op, *(eliminate(x) for x in a))


def nnf(e, neg=False):
    if isinstance(e, str):
        return ("~", e) if neg else e

    op, *a = e

    if op == "~":
        return nnf(a[0], not neg)

    if op in ("&", "|"):
        if neg:
            op = "|" if op == "&" else "&"
        return (op, nnf(a[0], neg), nnf(a[1], neg))

    if op in ("forall", "exists"):
        if neg:
            op = "exists" if op == "forall" else "forall"
        return (op, a[0], nnf(a[1], neg))

    return ("~", e) if neg else e


def substitute(e, old, new):
    if isinstance(e, str):
        return new if e == old else e
    return (e[0], *(substitute(x, old, new) for x in e[1:]))


def standardize(e, env=None):
    if env is None:
        env = {}

    if isinstance(e, str):
        return env.get(e, e)

    op, *a = e

    if op in ("forall", "exists"):
        v = "v" + str(next(var_ids))
        return (op, v, standardize(a[1], {**env, a[0]: v}))

    return (op, *(standardize(x, env) for x in a))


def skolemize(e, universal=()):
    if isinstance(e, str):
        return e

    op, *a = e

    if op == "forall":
