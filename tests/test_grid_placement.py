from crossword.placement import GridState, PlacedWord


def test_valid_across_down_and_crossing() -> None:
    gs = GridState()
    w1 = PlacedWord("c1", "ALBUM", "across", 2, 0)
    assert gs.can_place(w1.answer, w1.direction, w1.row, w1.col, require_crossing=False)
    gs.place_word(w1)

    w2 = PlacedWord("c2", "TRAILER", "down", 0, 0)
    assert gs.can_place(w2.answer, w2.direction, w2.row, w2.col, require_crossing=True)
    gs.place_word(w2)

    assert gs.cells[2][0] == "A"
    assert gs.ref_counts[2][0] == 2

    gs.remove_word(w2)
    assert gs.cells[2][0] == "A"  # preserved from w1
    assert gs.cells[0][0] is None


def test_conflicting_letter_and_out_of_bounds_rejected() -> None:
    gs = GridState()
    gs.place_word(PlacedWord("c1", "ALBUM", "across", 2, 0))
    assert gs.can_place("ZZZZZ", "down", 0, 0, require_crossing=True) is False
    assert gs.can_place("TOOLONGWORD", "across", 0, 0, require_crossing=False) is False


def test_invalid_adjacency_rejected() -> None:
    gs = GridState()
    gs.place_word(PlacedWord("c1", "ALBUM", "across", 2, 0))
    # Parallel adjacent across word at row 3 col 0 without crossing
    assert gs.can_place("ACTOR", "across", 3, 0, require_crossing=False) is False
