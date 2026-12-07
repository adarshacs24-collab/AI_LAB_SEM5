# Convert a First-Order Logic statement into Conjunctive Normal Form (CNF)
#
# Input syntax:
#   forall x P     exists x P     ~P     P & Q     P | Q     P -> Q     P <-> Q
#   Predicates: Name(arg1, arg2)   Grouping: ( ... ) or [ ... ]
# A quantifier's scope extends as far to the right as possible.

import re

# ---------------- Tokenizer and Parser ----------------

TOKEN = re.compile(r"\s*(<->|->|[A-Za-z_][A-Za-z0-9_]*|[()\[\],~&|])")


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


class Parser:
    def __init__(self, text):
        self.tokens = tokenize(text)
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self, expected=None):
        tok = self.peek()
        if expected and tok != expected:
            raise SyntaxError(f"Expected {expected} but found {tok}")
        self.i += 1
        return tok

    def parse(self):
        f = self.iff()
        if self.peek() is not None:
            raise SyntaxError("Unexpected token: " + self.peek())
        return f

    def iff(self):
        left = self.imp()
        if self.peek() == "<->":
            self.take()
            return ("iff", left, self.iff())
        return left

    def imp(self):
        left = self.disj()
        if self.peek() == "->":
            self.take()
            return ("imp", left, self.imp())
        return left

    def disj(self):
        left = self.conj()
        while self.peek() == "|":
            self.take()
            left = ("or", left, self.conj())
        return left

    def conj(self):
        left = self.unary()
        while self.peek() == "&":
            self.take()
            left = ("and", left, self.unary())
        return left

    def unary(self):
        tok = self.peek()
        if tok == "~":
            self.take()
            return ("not", self.unary())
        if tok in ("forall", "exists"):
            self.take()
            var = self.take()
            return (tok, var, self.iff())
        if tok in ("(", "["):
            close = ")" if tok == "(" else "]"
            self.take()
            f = self.iff()
            self.take(close)
            return f
        name = self.take()
        return ("pred", name, self.arguments())

    def arguments(self):
        args = []
        if self.peek() == "(":
            self.take()
            args.append(self.term())
            while self.peek() == ",":
                self.take()
                args.append(self.term())
            self.take(")")
        return args

    def term(self):
        name = self.take()
        if self.peek() == "(":
            return ("fn", name, self.arguments())
        return name


# ---------------- Printing ----------------

def term_str(t):
    if isinstance(t, tuple):
        return t[1] + "(" + ", ".join(term_str(a) for a in t[2]) + ")"
    return t


def show(f):
    op = f[0]
    if op == "pred":
        return f[1] + ("(" + ", ".join(term_str(a) for a in f[2]) + ")" if f[2] else "")
    if op == "not":
        return "~" + show(f[1])
    if op in ("forall", "exists"):
        return f"{op} {f[1]} [{show(f[2])}]"
    symbol = {"and": " & ", "or": " | ", "imp": " -> ", "iff": " <-> "}[op]
    return "(" + show(f[1]) + symbol + show(f[2]) + ")"


# ---------------- CNF Steps ----------------

# Step 1: Eliminate <-> and ->
def eliminate_implications(f):
    op = f[0]
    if op == "pred":
        return f
    if op == "not":
        return ("not", eliminate_implications(f[1]))
    if op in ("forall", "exists"):
        return (op, f[1], eliminate_implications(f[2]))
    a, b = eliminate_implications(f[1]), eliminate_implications(f[2])
    if op == "imp":
        return ("or", ("not", a), b)
    if op == "iff":
        return ("and", ("or", ("not", a), b), ("or", ("not", b), a))
    return (op, a, b)


# Step 2: Move negation inwards (De Morgan and quantifier rules)
def move_negation_inwards(f):
    op = f[0]
    if op == "pred":
        return f
    if op in ("and", "or"):
        return (op, move_negation_inwards(f[1]), move_negation_inwards(f[2]))
    if op in ("forall", "exists"):
        return (op, f[1], move_negation_inwards(f[2]))

    # op == "not"
    g = f[1]
    if g[0] == "pred":
        return f
    if g[0] == "not":                                   # ~~P = P
        return move_negation_inwards(g[1])
    if g[0] == "and":                                   # ~(P & Q) = ~P | ~Q
        return ("or", move_negation_inwards(("not", g[1])), move_negation_inwards(("not", g[2])))
    if g[0] == "or":                                    # ~(P | Q) = ~P & ~Q
        return ("and", move_negation_inwards(("not", g[1])), move_negation_inwards(("not", g[2])))
    if g[0] == "forall":                                # ~forall x P = exists x ~P
        return ("exists", g[1], move_negation_inwards(("not", g[2])))
    if g[0] == "exists":                                # ~exists x P = forall x ~P
        return ("forall", g[1], move_negation_inwards(("not", g[2])))


def substitute_term(t, mapping):
    if isinstance(t, tuple):
        return ("fn", t[1], [substitute_term(a, mapping) for a in t[2]])
    return mapping.get(t, t)


def substitute(f, mapping):
    op = f[0]
    if op == "pred":
        return ("pred", f[1], [substitute_term(a, mapping) for a in f[2]])
    if op == "not":
        return ("not", substitute(f[1], mapping))
    if op in ("forall", "exists"):
        inner = {k: v for k, v in mapping.items() if k != f[1]}
        return (op, f[1], substitute(f[2], inner))
    return (op, substitute(f[1], mapping), substitute(f[2], mapping))


# Step 3: Standardize variables so every quantifier uses a different variable
def standardize_variables(f, used=None):
    if used is None:
        used = set()
    op = f[0]
    if op == "pred":
        return f
    if op == "not":
        return ("not", standardize_variables(f[1], used))
    if op in ("and", "or"):
        return (op, standardize_variables(f[1], used), standardize_variables(f[2], used))

    var, body = f[1], f[2]
    new_var = var
    if var in used:
        for candidate in "zwuvpqrst":
            if candidate not in used:
                new_var = candidate
                break
        body = substitute(body, {var: new_var})
    used.add(new_var)
    return (op, new_var, standardize_variables(body, used))


SKOLEM_NAMES = iter("FGHKLMN")


# Step 4: Skolemize - replace each existential variable by a Skolem function
#         of the universal variables in scope (or a Skolem constant)
def skolemize(f, universals=()):
    op = f[0]
    if op == "pred":
        return f
    if op == "not":
        return ("not", skolemize(f[1], universals))
    if op in ("and", "or"):
        return (op, skolemize(f[1], universals), skolemize(f[2], universals))
    if op == "forall":
        return ("forall", f[1], skolemize(f[2], universals + (f[1],)))
    # exists
    name = next(SKOLEM_NAMES)
    skolem = ("fn", name, list(universals)) if universals else name
    return skolemize(substitute(f[2], {f[1]: skolem}), universals)


# Step 5: Drop universal quantifiers
def drop_universals(f):
    op = f[0]
    if op == "pred":
        return f
    if op == "not":
        return ("not", drop_universals(f[1]))
    if op == "forall":
        return drop_universals(f[2])
    return (op, drop_universals(f[1]), drop_universals(f[2]))


# Step 6: Distribute OR over AND:  (A & B) | C = (A | C) & (B | C)
def distribute(f):
    op = f[0]
    if op in ("pred", "not"):
        return f
    a, b = distribute(f[1]), distribute(f[2])
    if op == "and":
        return ("and", a, b)
    if a[0] == "and":
        return ("and", distribute(("or", a[1], b)), distribute(("or", a[2], b)))
    if b[0] == "and":
        return ("and", distribute(("or", a, b[1])), distribute(("or", a, b[2])))
    return ("or", a, b)


def collect(f, op):
    if f[0] == op:
        return collect(f[1], op) + collect(f[2], op)
    return [f]


# Main Program
print("FOL TO CNF CONVERSION")
statement = input("Enter FOL statement: ")
formula = Parser(statement).parse()

print("\nParsed statement:")
print("  ", show(formula))

steps = [
    ("Step 1 - Eliminate implications", eliminate_implications),
    ("Step 2 - Move negation inwards", move_negation_inwards),
    ("Step 3 - Standardize variables", standardize_variables),
    ("Step 4 - Skolemize", skolemize),
    ("Step 5 - Drop universal quantifiers", drop_universals),
    ("Step 6 - Distribute OR over AND", distribute),
]

for title, step in steps:
    formula = step(formula)
    print("\n" + title + ":")
    print("  ", show(formula))

print("\nCNF clauses:")
for i, clause in enumerate(collect(formula, "and"), 1):
    literals = collect(clause, "or")
    print(f"  C{i}: " + " | ".join(show(l) for l in literals))
