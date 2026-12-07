# First-Order Logic Resolution (proof by refutation)
#
# Premises and query use:  ~P   P & Q   P | Q   P -> Q
# Variables start with a lowercase letter, constants with an uppercase letter.
# All variables in a premise are universally quantified.

import re
from itertools import count

TOKEN = re.compile(r"\s*(->|[A-Za-z_][A-Za-z0-9_]*|[(),~&|])")


# ---------------- Parsing ----------------

def tokenize(text):
    tokens, pos = [], 0
    text = text.strip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise SyntaxError("Unexpected symbol at: " + text[pos:])
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


def parse(text):
    tokens = tokenize(text)
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def take():
        pos[0] += 1
        return tokens[pos[0] - 1]

    def imp():
        left = disj()
        if peek() == "->":
            take()
            return ("imp", left, imp())
        return left

    def disj():
        left = conj()
        while peek() == "|":
            take()
            left = ("or", left, conj())
        return left

    def conj():
        left = unary()
        while peek() == "&":
            take()
            left = ("and", left, unary())
        return left

    def unary():
        if peek() == "~":
            take()
            return ("not", unary())
        if peek() == "(":
            take()
            f = imp()
            take()
            return f
        name = take()
        args = []
        if peek() == "(":
            take()
            args.append(take())
            while peek() == ",":
                take()
                args.append(take())
            take()
        return ("lit", True, name, tuple(args))

    return imp()


# ---------------- Conversion to clauses ----------------

def to_nnf(f, negate=False):
    op = f[0]
    if op == "lit":
        return ("lit", f[1] != negate, f[2], f[3])
    if op == "not":
        return to_nnf(f[1], not negate)
    if op == "imp":                                   # P -> Q  =  ~P | Q
        return to_nnf(("or", ("not", f[1]), f[2]), negate)
    if negate:                                        # De Morgan
        op = "or" if op == "and" else "and"
    return (op, to_nnf(f[1], negate), to_nnf(f[2], negate))


def to_clauses(f):
    if f[0] == "lit":
        return [frozenset([f[1:]])]
    left, right = to_clauses(f[1]), to_clauses(f[2])
    if f[0] == "and":
        return left + right
    return [a | b for a in left for b in right]       # distribute OR over AND


def is_variable(t):
    return t[0].islower()


def literal_str(lit):
    positive, name, args = lit
    return ("" if positive else "~") + name + "(" + ", ".join(args) + ")"


def clause_str(clause):
    if not clause:
        return "{}  (empty clause)"
    return " | ".join(literal_str(l) for l in sorted(clause, key=lambda l: (l[1], not l[0])))


# ---------------- Unification ----------------

def resolve_term(t, theta):
    while is_variable(t) and t in theta:
        t = theta[t]
    return t


def unify_args(args1, args2, theta):
    theta = dict(theta)
    for a, b in zip(args1, args2):
        a, b = resolve_term(a, theta), resolve_term(b, theta)
        if a == b:
            continue
        if is_variable(a):
            theta[a] = b
        elif is_variable(b):
            theta[b] = a
        else:
            return None
    return theta


def apply(clause, theta):
    return frozenset((p, n, tuple(resolve_term(a, theta) for a in args))
                     for p, n, args in clause)


def rename(clause, suffix):
    return frozenset((p, n, tuple(a + suffix if is_variable(a) else a for a in args))
                     for p, n, args in clause)


# ---------------- Resolution ----------------

def resolve(c1, c2):
    c2 = rename(c2, "'")                          # standardize apart
    results = []
    for l1 in c1:
        for l2 in c2:
            if l1[0] != l2[0] and l1[1] == l2[1] and len(l1[2]) == len(l2[2]):
                theta = unify_args(l1[2], l2[2], {})
                if theta is not None:
                    resolvent = apply((c1 - {l1}) | (c2 - {l2}), theta)
                    results.append((resolvent, theta))
    return results


def fol_resolution(clauses, limit=300):
    info = {i: None for i in range(len(clauses))}     # parents of each clause
    tried = set()

    while True:
        new_found = False
        n = len(clauses)
        for i in range(n):
            for j in range(i + 1, n):
                if (i, j) in tried:
                    continue
                tried.add((i, j))
                for resolvent, theta in resolve(clauses[i], clauses[j]):
                    if resolvent in clauses:
                        continue
                    clauses.append(resolvent)
                    info[len(clauses) - 1] = (i, j, theta)
                    new_found = True
                    if not resolvent:
                        return True, clauses, info
                    if len(clauses) > limit:
                        return False, clauses, info
        if not new_found:
            return False, clauses, info


def proof_steps(k, info, steps):
    if info[k] is None or k in steps:
        return
    i, j, _ = info[k]
    proof_steps(i, info, steps)
    proof_steps(j, info, steps)
    steps.append(k)


# Main Program
print("FOL RESOLUTION")
n = int(input("Enter number of premises: "))
premises = [input(f"Enter premise {i + 1}: ") for i in range(n)]
query = input("Enter query: ")

clauses = []
for p in premises:
    clauses += to_clauses(to_nnf(parse(p)))
clauses += to_clauses(to_nnf(parse(query), negate=True))   # add NOT(query)

print("\nInitial clauses (premises + negated query):")
for i, c in enumerate(clauses, 1):
    print(f"  C{i}: {clause_str(c)}")

initial = len(clauses)
proved, clauses, info = fol_resolution(clauses)

if proved:
    steps = []
    proof_steps(len(clauses) - 1, info, steps)
    # Number the clauses used in the proof one after another
    label = {k: f"C{k + 1}" for k in range(initial)}
    for n, k in enumerate(steps, initial + 1):
        label[k] = f"C{n}"

    print("\nResolution steps:")
    for k in steps:
        i, j, theta = info[k]
        subs = {v.rstrip("'"): t for v, t in theta.items()}
        if subs:
            subs_text = "{" + ", ".join(f"{v} = {t}" for v, t in subs.items()) + "}"
        else:
            subs_text = "none"
        print(f"  {label[i]} & {label[j]}  | Substitution: {subs_text}")
        print(f"     Resolvent {label[k]}: {clause_str(clauses[k])}")
    print("\nEmpty clause obtained -> contradiction found.")
    print("Query", query, "is PROVED: True")
else:
    print("\nNo contradiction found.")
    print("Query", query, "cannot be proved: False")
