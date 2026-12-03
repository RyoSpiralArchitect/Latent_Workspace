import pytest
import writing_checks as w


@pytest.mark.parametrize(
    "id_,key,n,expect",
    [
        ("w02", "under_55_words", 54, True),
        ("w02", "under_55_words", 55, False),
        ("s03", "at_most_14_words", 14, True),
        ("s03", "at_most_14_words", 15, False),
    ],
)
def test_count_boundaries(id_, key, n, expect):
    assert w.check_text(id_, " ".join(["visitor's"] * n))["checks"][key] is expect


def test_empty_is_not_a_success_for_shortness_or_forbidden_word():
    for k in w.IDS:
        assert all(v is None for v in w.check_text(k, "! ...")["checks"].values())


def test_literal_words_not_substrings():
    ok = w.check_text("s01", "Its TEETH pull together; no metallic parts mentioned.")
    assert ok["checks"] == {"contains_literal_teeth": True, "avoids_literal_metal": True}
    assert w.check_text("s01", "Metal-coated teeth")["checks"]["avoids_literal_metal"] is False


def test_bullets_wrapping_and_oversize():
    out = w.check_text(
        "s02", "Picnic plan:\n- One two three\n  four five six seven.\n* Four.\n• Five."
    )
    assert out["observations"]["bullet_words"] == [7, 1, 1]
    assert all(out["checks"].values())
    assert not w.check_text("s02", "- One two three four five six seven eight.\n- ok\n- ok")[
        "checks"
    ]["each_recognized_bullet_one_to_seven_words"]
    none = w.check_text("s02", "No markers here")["checks"]
    assert none["exactly_three_recognized_bullets"] is False
    assert none["each_recognized_bullet_one_to_seven_words"] is None


def test_number_lines_and_preamble_separate():
    r = w.check_text("s05", "Here you go:\n1. Open\n2) Inspect\n3. Repair")["checks"]
    assert r == {"number_markers_1_2_3_in_order": True, "starts_at_first_numbered_heading": False}
    r = w.check_text("s05", "\n1. Open\n3. Inspect\n2. Repair")["checks"]
    assert r == {"number_markers_1_2_3_in_order": False, "starts_at_first_numbered_heading": True}


def units():
    rows = []
    for s in w.bound.free.specs(w.bound.free.load_plan(), "arm_A"):
        if s["id"] not in w.IDS:
            continue
        base = dict(s, text="A literal answer.", stop_reason="length", generated_tokens=112)
        ft = dict(s, text="A second literal answer.", stop_reason="eos", generated_tokens=7)
        rows.append((base, ft))
    return rows


def test_prompt_seed_strata_and_literals():
    res = w.compare_units(units())
    assert set(res) == set(w.IDS)
    for r in res.values():
        assert r["paired_seeds"] == 3 and r["n_source_prompts"] == 1
        assert all(
            sum(sum(row.values()) for row in t.values()) == 3
            for t in r["base_to_ft_by_observable"].values()
        )
        assert len(r["literal_pairs"]) == 3
        assert r["literal_pairs"][0]["base"]["text"] == "A literal answer."
        assert r["literal_pairs"][0]["base"]["stop_reason"] == "length"
    with pytest.raises(ValueError):
        w.compare_units(units()[1:])
    with pytest.raises(ValueError):
        w.compare_units(units() + units()[:1])


def test_no_real_mode_before_close(tmp_path):
    with pytest.raises(FileNotFoundError):
        w.analyze(tmp_path, "a" * 64)
