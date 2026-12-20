from accdash_server.core.theme import DEFAULT_PATH, load_theme


def test_shipped_theme_is_valid_and_complete():
    t = load_theme(DEFAULT_PATH)
    assert t["flags"]["yellow_bg"] == "#FFEA5F"
    assert t["tyres"]["temp_ok_max"] == 95.0
    assert t["sectors"]["session_best"] == "#FF55FF"
    assert set(t) == {"flags", "tyres", "delta", "laptime", "sectors"}


def test_invalid_values_dropped_and_comments_ignored(tmp_path):
    f = tmp_path / "t.ini"
    f.write_text("[delta]\nahead = #00FF00 ; green\nbehind = red\nneutral = #12345\n; note\ntext = #FF000000\n")
    assert load_theme(f) == {"delta": {"ahead": "#00FF00", "text": "#FF000000"}}


def test_missing_file_gives_empty_theme(tmp_path):
    assert load_theme(tmp_path / "nope.ini") == {}
