
def is_variable(x):
    return x.islower()


# Match a premise with a fact
def match(premise, fact, subst):
    if premise[0] != fact[0] or len(premise) != len(fact):
        return None

    subst = subst.copy()

    for p, f in zip(premise[1:], fact[1:]):
        if is_variable(p):
            if p in subst and subst[p] != f:
                return None
            subst[p] = f

        elif p != f:
            return None

    return subst


# Find substitutions satisfying all premises
def find_matches(premises, facts, subst):
    if not premises:
        yield subst
        return

    for fact in facts:
        result = match(premises[0], fact, subst)

        if result is not None:
            yield from find_matches(
                premises[1:], facts, result
            )


def display(fact):
    return fact[0] + "(" + ", ".join(fact[1:]) + ")"


def forward_chaining(facts, rules, query):
    iteration = 1

    while True:
        if query in facts:
            return True

        new_facts = set()

        print("\nIteration", iteration)

        for i, (premises, conclusion) in enumerate(rules, 1):

            for subst in find_matches(premises, facts, {}):

                new_fact = tuple(
                    subst.get(x, x) for x in conclusion
                )

                if new_fact not in facts and new_fact not in new_facts:
                    new_facts.add(new_fact)

                    print("Rule", i, ":", display(new_fact))

        if not new_facts:
