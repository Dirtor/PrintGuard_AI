from services.api.ml.infill_patterns import map_infill_pattern


def test_known_patterns_map():
    assert map_infill_pattern("combs") == ("honeycomb", False)
    assert map_infill_pattern("triangle") == ("honeycomb", False)
    assert map_infill_pattern("lateral") == ("grid", False)
    assert map_infill_pattern("GRID") == ("grid", False)


def test_unknown_pattern_falls_back():
    assert map_infill_pattern("gyroid") == ("grid", True)
    assert map_infill_pattern(None) == ("grid", True)
