"""Shared test helpers.  Puts SourceCode/ on sys.path so tests run from anywhere."""
import itertools
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))

import pytest  # noqa: E402

from automata.quiz import random_machine  # noqa: E402
from automata.simulate import simulate  # noqa: E402


def all_words(alphabet, max_len):
    """Every word over *alphabet* up to *max_len* (including ε)."""
    for n in range(max_len + 1):
        for w in itertools.product(alphabet, repeat=n):
            yield list(w)


def mealy_view(machine, word, policy="trap"):
    """Output sequence in 'Mealy view' (Moore's initial output dropped) for comparisons."""
    r = simulate(machine, word, policy)
    return r.outputs[1:] if machine.is_moore else r.outputs


@pytest.fixture
def rng():
    return random.Random(20261123)


@pytest.fixture
def random_machines(rng):
    """A reproducible pool of random complete machines (both kinds, 2–5 states)."""
    pool = []
    for i in range(40):
        kind = "mealy" if i % 2 == 0 else "moore"
        pool.append(random_machine(rng, kind, n_states=rng.randint(2, 5)))
    return pool
