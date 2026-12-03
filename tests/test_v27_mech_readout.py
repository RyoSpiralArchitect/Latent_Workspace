"""Development-mechanism qualification: actual tiny native forwards, no sealed 7B inference."""

import os
import sys
from pathlib import Path

import pytest
import torch
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.optimizer_state import tree_hash

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_mech_readout as m  # noqa: E402


class WordTok:
    """Distinct, length-preserving dummy IDs; native numerical tests use their own tensors."""

    def __init__(self):
        self.lex = {}

    def encode(self, text, add_special_tokens=False):
        return [self.lex.setdefault(w, len(self.lex) + 3) for w in text.split()]

    def apply_chat_template(self, messages, **kw):
        return [1, *self.encode(messages[0]["content"]), 2]


def test_all_fixed_dev_inputs_and_balanced_polarity():
    plan = m.ex.read(ROOT / m.PLAN)
    rendering = m.ex.read(ROOT / m.PHASE_A)["rendering"]
    items = [m.build_inputs(WordTok(), f, plan, rendering) for f in plan["families"]]
    assert len({i["id"] for i in items}) == 8
    for f, item in zip(plan["families"], items, strict=True):
        assert len({tuple(item["conditions"][k]["prompt"]) for k in m.LATENT}) == 1
        assert len({len(item["conditions"][k]["memory"]) for k in m.LATENT[:4]}) == 1
        fam = f["b"] if f["test_b"] else f["a"]
        for yes, pair in [
            (True, ("right_yes", "wrong_yeslike")),
            (False, ("right_no", "wrong_nolike")),
        ]:
            for k in pair:
                expected_num = f["record"] if k.startswith("right_") else f["other_record"]
                assert item["passages"][k].startswith("Record " + expected_num + ":")
                assert f"{fam} is assigned the {f['x'] if yes else f['y']}" in item["passages"][k]


def tiny(dtype):
    config = MistralConfig(
        vocab_size=47,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=5,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=64,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    torch.manual_seed(17)
    return (
        NativeMemoryCausalLM(
            MistralForCausalLM(config).to(os.environ.get("LTWS_TEST_DEVICE", "cpu"), dtype=dtype),
            cut=1,
        )
        .eval()
        .requires_grad_(False)
    )


def fixture_row():
    ctx = {k: dict(prompt=[1, 3, 4], memory=[8, 9, 10 + i]) for i, k in enumerate(m.LATENT[:5])}
    ctx["empty"] = dict(prompt=[1, 3, 4], memory=[])
    for i, k in enumerate(("inline_yes", "inline_no")):
        ctx[k] = dict(prompt=[1, 8, 9, 10 + i, 3, 4], memory=[])
    return dict(id="controlled", conditions=ctx)


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_true_native_interchange_and_lens(dtype):
    torch.set_num_threads(2)
    graph = tiny(dtype)
    row = fixture_row()
    before = tree_hash(graph.model.state_dict())
    with torch.inference_mode():
        out = m.measure(graph, row, {"no": 2, "yes": 3}, lambda _: None)
    assert (
        out["exact_self_patches"] == 16
        and out["exact_terminal_patches"] == 6
        and out["native_forwards"] == 54
    )
    assert abs(out["observed"]["right_yes"]["terminal_lens_minus_native_margin"]) < (
        3e-6 if dtype == torch.float32 else 0.02
    )
    for obs in out["patches"]:
        if obs["boundary"] == 5:
            assert obs["patched_logits_sha256"] == out["observed"][obs["donor"]]["logits_sha256"]
            assert obs["shift"] == obs["donor_minus_recipient"]
    assert any(p["donor_minus_recipient"] != 0 for p in out["patches"])
    assert all(not b._forward_hooks and not b._forward_pre_hooks for b in graph.model.model.layers)
    assert tree_hash(graph.model.state_dict()) == before
    s = m.summarize([out])
    assert (
        s["1"]["families"] == 1
        and s["1"]["patches"]["5"]["signed_fact_transfer_mean"]
        == s["1"]["factual_margin_separation"]
    )


def test_hooks_removed_when_forward_fails(monkeypatch):
    graph = tiny(torch.float32)

    def fail(*a, **kw):
        raise RuntimeError("injected")

    monkeypatch.setattr(graph, "forward", fail)
    with torch.inference_mode(), pytest.raises(RuntimeError, match="injected"):
        m.native(graph, fixture_row()["conditions"]["empty"], trace=True)
    assert all(not b._forward_hooks and not b._forward_pre_hooks for b in graph.model.model.layers)


def test_refuse_training_or_unequal_packed_positions():
    graph = tiny(torch.float32)
    r = fixture_row()
    with pytest.raises(ValueError, match="Read-only"):
        m.native(graph, r["conditions"]["empty"])
    r["conditions"]["right_yes"]["memory"].append(15)
    with torch.inference_mode(), pytest.raises(ValueError, match="Equal actual token prefix"):
        m.measure(graph, r, {"yes": 3, "no": 2}, lambda _: None)


def test_paired_replay_uses_same_cut_and_rejects_missing_or_unmatched_inputs(tmp_path):
    plan = m.ex.read(m.ROOT / m.PLAN)
    for role, cuts in plan["roles"].items():
        dest = tmp_path / role / "mech"
        dest.mkdir(parents=True)
        m.ex.write_new(dest / "INPUTS.json", {"fixed": True})
        rows = []
        for c in cuts:
            for f in plan["families"]:
                v = c + (role != "base")
                cells = {}
                for name in plan["conditions"]:
                    margin = v if name in ("right_yes", "inline_yes") else -1
                    cells[name] = dict(
                        margin=margin,
                        predicted_yes=(margin > 0),
                        lens={str(j): margin for j in range(c, 33)},
                    )
                patches = [
                    dict(boundary=j, donor=a, recipient=b, shift=0)
                    for j in m.patch_boundaries(c, 32)
                    for a, b in m.PAIRS
                ]
                r = dict(
                    cut=c,
                    id=f["id"],
                    observed=cells,
                    patches=patches,
                    exact_self_patches=16,
                    exact_terminal_patches=6,
                    exact_trace_identities=6,
                    prejoin_nonempty_query_exact=True,
                )
                rows.append(r)
                m.ex.write_new(dest / f"cut{c}_{f['id']}.json", r)
        m.ex.write_new(
            dest / "MECHANISM.json",
            dict(
                role=role,
                cuts=cuts,
                descriptive_by_cut=m.summarize(rows),
                input_sha256=m.ex.digest(dest / "INPUTS.json"),
            ),
        )
    paired = m.paired(tmp_path)
    assert all(
        x["mean_paired_FT_minus_base"]["fact_native"] == 1 and x["families"] == 8
        for x in paired["arms"].values()
    )
    (tmp_path / "arm_A/mech/INPUTS.json").write_text("{}")
    with pytest.raises(ValueError, match="identical complete input"):
        m.paired(tmp_path)
