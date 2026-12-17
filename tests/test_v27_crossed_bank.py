"""Check visible collisions, anti-shortcuts and immutable X1/X2 separation."""

import json
import os
import runpy
from collections import Counter
from pathlib import Path

import pytest
import v27_crossed_bank as x2
import v27_ft_bridge as bridge


def test_crossed_seal_includes_both_generators_and_banks():
    scope = runpy.run_path(str(x2.HERE / "source_seal.py"))["scope"]
    assert callable(scope["seal"])
    paths = scope["SCOPE"]
    for root in (x2.HERE, x2.x1.HERE):
        assert root.relative_to(x2.ROOT).as_posix() in paths
    assert {"scripts", "tests", "src", "configs/v26"}.issubset(paths)


def rows(bank):
    return [json.loads(x) for x in (bank.HERE / "X.jsonl").read_bytes().splitlines()]


def test_visible_collisions_and_honest_ceiling():
    old, new = rows(x2.x1), rows(x2)
    raw = json.loads((x2.HERE / "X_MANIFEST.json").read_bytes())
    assert json.loads(json.dumps(x2.validate(new))) == raw["summary"]
    assert x2.ceilings(old) == raw["parent_ceiling"]
    small = raw["summary"]["ceiling"]
    for view in ("q_inline_bag", "q_memory_bag", "q_no_links", "q_no_fact_labels"):
        assert raw["parent_ceiling"][view]["achievable"] == 256
        assert small[view]["achievable"] == 128
    assert (small["no_ordinal"]["achievable"], small["no_ordinal"]["rows_at_ambiguous_keys"]) == (
        192,
        128,
    )
    assert Counter(x["cluster"] for x in new) == dict.fromkeys(range(4), 64)
    for a in range(0, 256, 32):
        assert {x["cluster"] for x in new[a : a + 32]} == set(range(4))
    if "V27_TOKENIZER" in os.environ:
        assert [x for g in x2.verify(Path(os.environ["V27_TOKENIZER"])) for x in g] == new


@pytest.mark.parametrize(
    "attack",
    ["role", "stale_query", "stale_memory", "name", "ordinal", "reorder", "binding", "overlap"],
)
def test_fail_on_counterfeit_twin(attack):
    data = rows(x2)
    first = data[0]
    if attack == "role":
        first["split"] = "test"
    elif attack == "stale_query":
        first["views"]["inline"]["query_ids"][-4] = 999
    elif attack == "stale_memory":
        first["views"]["workspace"]["memory_ids"][9] = 999
    elif attack == "name":
        first["question"] = data[1]["question"]
    elif attack == "ordinal":
        first["slot"] = 1
    elif attack == "reorder":
        data[:2] = reversed(data[:2])
    elif attack == "binding":
        first["target"] = data[1]["target"]
    else:
        first["repeated_on_other"] = not first["repeated_on_other"]
    with pytest.raises(ValueError):
        x2.validate(data)


def test_distinguish_material_and_route():
    assert bridge.training_bank("x2") is x2 and bridge.training_bank("x1") is x2.x1
    with pytest.raises(ValueError):
        bridge.training_bank("auto")
    manifests = []
    for bank in (x2.x1, x2):
        data = rows(bank)
        groups = [data[i : i + 8] for i in range(0, 256, 8)]
        arms = bridge.bind([[("legacy", 1)]] * 32, groups)
        a, b = (arms[r].manifest() for r in ("inline", "workspace"))
        assert a["digest"] == b["digest"] and a["route"] != b["route"]
        manifests.append(a["digest"])
        ids = bridge.alternatives(groups)
        assert len(ids) == 256 and all(len(set(v)) == 4 for v in ids.values())
    assert manifests[0] != manifests[1]


@pytest.mark.parametrize("route", ["inline", "workspace"])
def test_foreign_literal_bank_is_not_a_resume(tmp_path, route):
    import test_v27_binding_owner as fixture

    from latent_workspace.binding_objective import BindingBank, objective
    from latent_workspace.native_owner import NativeFullUpdateOwner
    from latent_workspace.optimizer_state import rng_state, tree_hash

    def build(module):
        base = fixture.base
        s = base.setup(tmp_path, layers=6, cut=4)
        data = rows(module)
        bank = BindingBank(
            route, [base.declared(base.WINDOW), base.declared(base.OTHER)], [data[:8], data[8:16]]
        )
        contract = s.contract | dict(objective=objective(s.contract["objective"], bank))
        return NativeFullUpdateOwner(
            s.owner.graph,
            config=s.owner.config,
            run_contract=contract,
            preservation=s.P,
            distillation=s.D,
            binding=bank,
        )

    first = build(x2.x1)
    # No forward with the literal IDs on this deliberately tiny vocabulary.
    saved = first.payload()
    same = fixture.restore(build(x2.x1), saved)
    assert tree_hash(same.payload()) == tree_hash(saved)
    other = build(x2)
    before = tree_hash((other.model.state_dict(), rng_state()))
    with pytest.raises(ValueError):
        fixture.restore(other, saved)
    assert tree_hash((other.model.state_dict(), rng_state())) == before
