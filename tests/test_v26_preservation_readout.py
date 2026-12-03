"""Conformance of the V26 preservation adapter without starting a model run."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v26_preservation_readout as v  # noqa: E402


@pytest.mark.parametrize("p", ["comparison", "mmlu_pro"])
def test_policy_and_roles(p):
    plan = v.policy(p)
    assert plan["resources"]["disk_free_gib"] == 50
    for key, cut in (("A", 4), ("B", 8)):
        assert v.CUT[v.arm_key(p + "_" + key, p)] == cut
        assert v.arm_key("arm_" + key, p) == key
    with pytest.raises(ValueError):
        v.arm_key("off", p)


def test_historical_vs_itself_negative_control():
    rows = [dict(key=str(i), kl_sum=0.0, positions=1 if i else 18727 - 88) for i in range(89)]
    panel = dict(rows=rows, positions=18727, p_bank_kl_per_position=0.0)
    d = v.preservation_numbers(v.BASE["comparison"], v.BASE["mmlu_pro"], panel)
    assert all(r["gained"] == r["lost"] == r["net_loss"] == 0 for r in d["pairs"].values())
    assert d["numbers"]["mmlu570_net_loss"] == d["numbers"]["mmlu_pro280_direct_net_loss"] == 0
    assert d["numbers"]["free_generation_eos"] == d["numbers"]["base_free_generation_eos"]
    with pytest.raises(ValueError):
        v.preservation_numbers(
            v.BASE["comparison"], v.BASE["mmlu_pro"], dict(panel, p_bank_kl_per_position=0.1)
        )


def test_pairs_reject_wrong_key_missing_duplicate_target():
    original = [dict(id="a", target=0, correct=True), dict(id="b", target=1, correct=False)]

    def compare(new):
        return v.paired_summary(original, new, ("id",), 2, score=lambda r: r["correct"])

    assert compare([dict(r, correct=not r["correct"]) for r in original]) == dict(
        items=2, base=1, trained=1, gained=1, lost=1, net_loss=0
    )
    for invalid in (
        original[:1],
        [original[0]] * 2,
        [dict(original[0], target=1), original[1]],
        [dict(original[0], id="c"), original[1]],
    ):
        with pytest.raises(ValueError):
            compare(invalid)


def test_pro_scoring_and_frozen_boundary():
    row = dict(id=7, category="law", input_ids=[2, 8], choice_ids=[4, 6], target=1)
    logits = torch.tensor([5.0, 5.0, 2.0, 1.0, 3.5, 0.0, 1.5, 2.0, 4.0])
    d = v.direct_record(row, logits)
    assert d["gold_margin"] == -2.0 and d["prediction"] == 0 and not d["correct"]
    assert d["full_vocabulary_argmax"] == 0 and d["option_count"] == 2
    graph = SimpleNamespace(
        cut=8,
        training=False,
        parameters=lambda: iter(()),
        model=SimpleNamespace(config=SimpleNamespace(use_cache=False)),
    )
    v.check_graph(graph, v.NATIVE["B"], "B")
    for bad_arm, state in (("A", v.NATIVE["B"]), ("B", v.ORIGINAL)):
        with pytest.raises(ValueError):
            v.check_graph(graph, state, bad_arm)


def test_native_layer_change_groups_and_values(monkeypatch):
    from latent_workspace.optimizer_state import tree_hash

    names = [f"model.layers.{i}.q.weight" for i in range(32)] + [
        "lm_head.weight",
        "model.norm.weight",
        "model.embed_tokens.weight",
    ]
    base = {name: torch.tensor([1.0, 2.0], dtype=torch.bfloat16) for name in names}
    trained = {name: z.clone() for name, z in base.items()}
    trained["model.layers.4.q.weight"][0] = 3.0
    monkeypatch.setattr(v, "ORIGINAL", tree_hash(base))
    monkeypatch.setitem(v.NATIVE, "A", tree_hash(trained))
    result = v.layer_changes(base, trained, lambda _: None, "A")
    assert result["groups"]["block_04"] == dict(
        elements=2, changed=1, base_squared_norm=5.0, delta_squared_norm=4.0
    )
    assert result["groups"]["block_08"]["changed"] == 0 and len(result["groups"]) == 35
    with pytest.raises(ValueError):
        v.layer_group("unbound_tensor")


def test_matched_p_bank_weights_positions_not_rows(monkeypatch):
    from latent_workspace.optimizer_state import tree_hash

    class Toy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model = torch.nn.Linear(1, 1).eval().requires_grad_(False)
            self.model.config = SimpleNamespace(use_cache=False)
            self.cut = 8

        def forward(self, **batch):
            return SimpleNamespace(logits=batch["input_ids"])

    class P:
        def validate(self, *, full):
            assert full is True

        def require_batch(self, key, batch):
            assert key in rows and "memory_ids" not in batch

        def kl_sum(self, key, logits):
            assert logits.shape[1] == len(rows[key]["input_ids"])
            return 2.0 * rows[key]["supervised_tokens"]

    g = Toy().eval()
    monkeypatch.setitem(v.NATIVE, "B", tree_hash(g.model.state_dict()))
    ns = [211] * 88 + [18727 - 211 * 88]
    rows = {
        str(i): dict(
            key=str(i),
            role="prose",
            split="train",
            memory_ids=[],
            input_ids=[1] * (n + 1),
            labels=[-100] + [1] * n,
            supervised_tokens=n,
        )
        for i, n in enumerate(ns)
    }
    ctx = SimpleNamespace(p_keys=set(rows), lookup=rows, P=P())
    out = v.matched_p_bank(g, ctx, lambda _: None, "B")
    assert out["positions"] == 18727 and out["p_bank_kl_per_position"] == 2.0
    next(iter(rows.values()))["split"] = "dev"
    with pytest.raises(ValueError):
        v.matched_p_bank(g, ctx, lambda _: None, "B")
