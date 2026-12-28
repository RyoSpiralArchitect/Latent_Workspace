"""Cross-check file streaming against the in-process tensor identity schemes."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "src"), str(HERE.parents[2] / "scripts")]
import check_storage as cold  # noqa: E402
from run_v14_precision_bridge import state_hash  # noqa: E402

from latent_workspace.optimizer_state import tree_hash  # noqa: E402


@pytest.mark.parametrize("tree", [False, True])
def test_digest_order_and_shape(tmp_path, monkeypatch, tree):
    original = {
        "z.weight": torch.arange(24, dtype=torch.bfloat16).reshape(4, 6),
        "a.weight": torch.arange(9, dtype=torch.bfloat16),
    }
    monkeypatch.setattr(cold, "names", lambda: iter(original))
    source = tmp_path / "fake"
    items = {}
    with source.open("xb") as f:
        f.write(b"ignore")
        for key, tensor in original.items():
            body = tensor.view(torch.uint8).numpy().tobytes()
            items[key] = (source, f.tell(), len(body), list(tensor.shape))
            f.write(body)
    expected = (
        tree_hash(original) if tree else state_hash(SimpleNamespace(state_dict=lambda: original))
    )
    assert cold.digest(items, tree=tree) == expected
    assert cold.digest(items, tree=not tree) != expected
    path, offset, size, shape = items["z.weight"]
    items["z.weight"] = (path, offset, size, shape[::-1])
    assert cold.digest(items, tree=tree) != expected
    source.write_bytes(b"short")
    with pytest.raises(ValueError):
        cold.digest(items, tree=tree)
