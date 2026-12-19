"""Protocol oracle from legal prefixes of traces, independent of the ez state array."""
from itertools import product


def case(kind, budget, steps):
    legal = {(1, 2)*pairs: 0 for pairs in range(budget+1)}
    legal.update({(1, 2)*pairs+(1,): 1 for pairs in range(budget)})
    legal.update({(1, 2)*pairs+(4,): 2 for pairs in range(budget+1)})
    want = [0, budget]
    prefix = ()
    for action in steps:
        trial = prefix+(action,)
        ok = trial in legal
        if ok or legal.get(prefix) != 2:
            prefix = trial
        used = prefix.count(1) if ok else budget-want[-1]
        want.extend([int(ok), legal.get(prefix, -1), budget-used])
    return kind, " ".join(map(str, (budget, len(steps), *steps))), want


def cases(rng):
    yield case("boundary", 0, ())
    yield case("boundary", 0, (4, 1, 2, 4))
    yield case("boundary", 4, (1, 2)*4+(4,))
    yield case("boundary", 5, (1, 2)*4+(1, 3, 4))
    for budget in range(3):
        for actions in product(range(1, 5), repeat=5):
            yield case("exhaustive", budget, actions)
    for _ in range(160):
        budget = rng.randint(1, 20)
        prefix = (1, 2)*rng.randint(0, budget)
        tail = tuple(rng.choices(range(1, 5), k=rng.randint(1, 20)))
        yield case("random", budget, prefix+tail)
