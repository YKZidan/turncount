"""The solver against exhaustive search, and the numbering of an invented spiral."""
import itertools

import numpy as np
import pytest

from invented import mirror, spiral_window
from turncount import _core
from turncount.solver import merge_parallel, solve


def cost(turn, pairs, difference, too_few, too_many):
    error = turn[pairs[:, 1]] - turn[pairs[:, 0]] - difference
    return float(np.where(error > 0, too_many * error, -too_few * error).sum())


def random_links(rng, nodes, links):
    pairs = np.array([rng.choice(nodes, 2, replace=False) for _ in range(links)], np.int32)
    difference = rng.integers(-2, 3, links).astype(np.int32)
    too_few = rng.integers(1, 6, links).astype(np.float32)
    too_many = rng.integers(1, 6, links).astype(np.float32)
    return pairs, difference, too_few, too_many


def test_settle_finds_the_optimum():
    rng = np.random.default_rng(1)
    for _ in range(300):
        nodes = int(rng.integers(2, 5))
        links = random_links(rng, nodes, int(rng.integers(nodes, 12)))
        start = np.zeros(nodes, np.int32)
        turn, costs = _core.settle(start, *links, rounds=60, enough=0.0)
        assert cost(turn, *links) == pytest.approx(costs[-1], abs=1e-3)
        others = itertools.product(range(-6, 7), repeat=nodes - 1)      # the first node can stay
        assert costs[-1] <= min(cost(np.array((0, *o)), *links) for o in others) + 1e-3


def test_held_nodes_stay_and_the_rest_is_still_optimal():
    rng = np.random.default_rng(2)
    held = np.array([1, 0, 0, 1], np.uint8)
    for _ in range(200):
        links = random_links(rng, 4, int(rng.integers(4, 11)))
        start = rng.integers(-2, 3, 4).astype(np.int32)
        turn, costs = _core.settle(start, *links, rounds=100, enough=0.0, held=held)
        assert (turn[held == 1] == start[held == 1]).all()
        free = itertools.product(range(-9, 10), repeat=2)
        best = min(cost(np.array([start[0], a, b, start[3]]), *links) for a, b in free)
        assert costs[-1] <= best + 1e-3


def test_merge_adds_links_and_keeps_direction():
    pairs, difference, too_few, too_many = merge_parallel(
        np.array([[0, 1], [1, 0], [0, 1], [2, 2]]),
        np.array([1, -1, 2, 0]),
        np.array([1.0, 2.0, 4.0, 9.0]),
        np.array([5.0, 6.0, 7.0, 9.0]),
    )
    assert pairs.tolist() == [[0, 1], [0, 1]]
    assert difference.tolist() == [1, 2]
    assert too_few.tolist() == [7.0, 4.0]       # a reversed link swaps its two costs
    assert too_many.tolist() == [7.0, 7.0]


def test_merge_keeps_large_differences():
    """Windows are numbered on their own, so the turns of two windows can start far apart."""
    pairs, difference, _, _ = merge_parallel(
        np.array([[0, 1], [1, 0], [2, 1], [0, 1]]),
        np.array([107, -107, 250, -30000]),
        np.ones(4),
        np.ones(4),
    )
    assert pairs.tolist() == [[0, 1], [0, 1], [1, 2]]
    assert difference.tolist() == [-30000, 107, -250]
    with pytest.raises(ValueError, match="32767"):
        merge_parallel(np.array([[0, 1]]), np.array([40000]), np.ones(1), np.ones(1))


@pytest.mark.parametrize("sense", [1, -1])
def test_numbers_an_invented_spiral(sense):
    """A tenth of the links to the next sheet is wrong: every turn must still come out right."""
    evidence, winding = spiral_window(0, turns=8, wrong_steps=0.1)
    if sense < 0:
        mirror(evidence)
    solution = solve(evidence, sense)
    found = solution.turn + sense * solution.angle
    off = found - winding
    assert np.abs(off - np.median(off)).max() < 0.01
