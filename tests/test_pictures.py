"""Colours of the slices."""
from turncount.pictures import colours_in_order, turn_colours


def test_colours_in_order_never_repeat():
    colours = colours_in_order(130)
    assert len(set(colours)) == 130
    assert colours[0][0] == max(colours[0])         # red inside
    assert colours[-1][2] == max(colours[-1])       # violet outside


def test_one_turn_has_a_colour():
    assert len(colours_in_order(1)) == 1
    assert len(turn_colours()) == 7
