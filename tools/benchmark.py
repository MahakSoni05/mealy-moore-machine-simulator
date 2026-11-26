"""Small timing benchmark used in the report (Results & discussion).  Prints JSON."""
import json, os, random, statistics, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))
from automata.convert import mealy_to_moore  # noqa: E402
from automata.equivalence import check_equivalence  # noqa: E402
from automata.fa import pipeline  # noqa: E402
from automata.logic import synthesize  # noqa: E402
from automata.minimize import minimize  # noqa: E402
from automata.quiz import random_machine  # noqa: E402
from automata.simulate import simulate  # noqa: E402


def timeit(fn, reps):
    ts = []
    for _ in range(reps):
        t = time.perf_counter(); fn(); ts.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(ts), 2)


def main():
    rng = random.Random(1)
    m60 = random_machine(rng, "mealy", 60)
    word = [rng.choice("01") for _ in range(2000)]
    m16 = random_machine(rng, "mealy", 16)
    mn = minimize(m60)["machine"]
    out = {
        "simulate_2000_symbols_60_states_ms": timeit(lambda: simulate(m60, word, "trap"), 20),
        "mealy_to_moore_60_states_ms": timeit(lambda: mealy_to_moore(m60), 10),
        "minimize_60_states_ms": timeit(lambda: minimize(m60), 10),
        "equivalence_60_vs_minimal_ms": timeit(lambda: check_equivalence(m60, mn), 10),
        "logic_synthesis_16_states_ms": timeit(lambda: synthesize(m16), 3),
        "regex_pipeline_ms": timeit(lambda: pipeline("(a|b)*abb(a|b)*"), 10),
        "minimal_states_of_random_60": len(mn.states),
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
