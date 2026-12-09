"""Check graph oracles and optionally compare learner-facing implementation results."""
import argparse
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify_graph(graph):
    edges = {(a, b): w for a, b, w in graph["edges"]}
    require(all(w >= 0 for w in edges.values()), graph["id"] + ": negative weight")
    solutions = []

    def visit(path, cost):
        if path[-1] == graph["goal"]:
            solutions.append((cost, path))
            return
        for (a, b), weight in edges.items():
            if a == path[-1] and b not in path:
                visit(path + [b], cost + weight)

    visit([graph["start"]], 0)
    best = min((cost for cost, _ in solutions), default=None)
    paths = [path for cost, path in solutions if cost == best] or [[]]
    require(best == graph["cost"] and graph["path"] in paths, graph["id"] + ": incorrect oracle")
    return best, paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path)
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_name("cases.json").read_text())
    graphs = {g["id"]: verify_graph(g) for g in data["graphs"]}
    cases = {c["id"]: c for c in data["cases"]}
    require(len(cases) == len(data["cases"]), "duplicate case id")
    for c in cases.values():
        for e in c["events"]:
            require(e["graph"] in graphs and e["item"] in data["prompts"], c["id"] + ": unknown input")
        if c["expected"]["action"] == "advance":
            last = c["events"][-1]
            cost, paths = graphs[last["graph"]]
            answer = last["answer"]
            require(last["graph"] in ("V", "H") and not last["assisted"] and
                    answer["cost"] == cost and answer["path"] in paths and
                    answer["reason"] == "min_pop_nonnegative", c["id"] + ": insufficient transfer evidence")
    print(f"Verified {len(graphs)} graph oracles and fixture integrity for {len(cases)} cases.")
    if args.results is None:
        return
    rows = json.loads(args.results.read_text())
    require(isinstance(rows, list), "expected a JSON array")
    actual = {r["id"]: r for r in rows}
    require(len(actual) == len(rows) and actual.keys() == cases.keys(), "missing, unexpected or repeated case ids")
    failures = []
    for key, c in cases.items():
        expected = c["expected"]
        if any(actual[key].get(field) != value for field, value in expected.items()):
            failures.append(f"{key}: expected {expected}, received {actual[key]}")
    require(not failures, "\n".join(failures))
    print(f"Matched all {len(rows)} routing decisions.")


if __name__ == "__main__":
    main()
