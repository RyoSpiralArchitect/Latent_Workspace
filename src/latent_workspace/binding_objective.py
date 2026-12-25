"""V27: one immutable, route-bound gold-CE trailer per old distillation window."""

from __future__ import annotations

import copy
from dataclasses import dataclass

import torch

from .distillation_objective import validate_objective
from .execution import plan_hash, require

SCHEMA = "ltws-native-ce-preservation-distillation-binding-v1"
POLICY = "one_word_eos_per_row_divide_by_old_ce_only"
ROUTES = ("inline", "workspace")


def _ids(value, *, empty=False):
    require(
        type(value) in (list, tuple)
        and (empty or value)
        and all(type(i) is int and 0 <= i < 32768 for i in value),
        "Binding token IDs",
    )
    return tuple(value)


def _freeze(row):
    key = row["key"]
    require(
        type(key) is str
        and key.startswith("x/")
        and row["split"] == "train"
        and row["role"] == "binding"
        and row["language"] == "en",
        "Training-only binding key",
    )
    target = _ids(row["target_ids"])
    require(len(target) == 2 and target[1] == 2 and target[0] > 4, "Single word and EOS only")
    require(set(row["views"]) == set(ROUTES), "Both training views required")

    def view(route):
        v = row["views"][route]
        require(set(v) == {"query_ids", "memory_ids"}, "Only literal binding inputs")
        q = _ids(v["query_ids"])
        m = _ids(v["memory_ids"], empty=True)
        require(
            q[:2] == (1, 3)
            and q[-1:] == (4,)
            and bool(m) == (route == "workspace")
            and len(m) <= 128
            and len(q) + len(m) + 2 <= 256
            and not any(i == 2 for i in q + m),
            "Chat boundary, route and unpadded binding limits",
        )
        return (q, m)

    return key, target, view("inline"), view("workspace")


@dataclass(frozen=True, slots=True, init=False)
class BindingBank:
    """No tensors or mutable source dictionaries are retained. Both views are bound."""

    route: str
    _old: tuple
    _groups: tuple

    def __init__(self, route, legacy, groups):
        require(route in ROUTES, "Fixed binding route")
        old = tuple(tuple((k, n) for k, n in w) for w in legacy)
        groups = tuple(tuple(map(_freeze, g)) for g in groups)
        require(
            old and len(old) == len(groups) and all(len(g) == 8 for g in groups),
            "One eight-row binding group per window",
        )
        require(
            all(
                w
                and len({k for k, _ in w}) == len(w)
                and all(
                    type(k) is str and k and not k.startswith("x/") and type(n) is int and n > 0
                    for k, n in w
                )
                for w in old
            ),
            "Nonempty ordered legacy prefix",
        )
        require(len({x[0] for g in groups for x in g}) == 8 * len(groups), "Distinct binding rows")
        object.__setattr__(self, "route", route)
        object.__setattr__(self, "_old", old)
        object.__setattr__(self, "_groups", groups)

    def manifest(self):
        return dict(
            route=self.route,
            windows=len(self._groups),
            digest=plan_hash((self._old, self._groups)),
            policy=POLICY,
        )

    def trailer(self, step):
        require(type(step) is int and 0 <= step < len(self._groups), "No binding window at cursor")
        return tuple((x[0], 2) for x in self._groups[step])

    def window(self, step):
        tail = self.trailer(step)
        return self._old[step] + tail

    def row(self, step, key):
        self.trailer(step)
        values = next((x for x in self._groups[step] if x[0] == key), None)
        require(values is not None, "Unknown binding row")
        _, target, i, w = values
        q, m = i if self.route == "inline" else w
        return dict(
            key=key,
            input_ids=list(q + target),
            labels=[-100] * len(q) + list(target),
            memory_ids=list(m),
            supervised_tokens=2,
        )

    def require_batch(self, step, key, batch):
        expected = self.row(step, key)
        fields = {"input_ids", "attention_mask", "labels"}
        if expected["memory_ids"]:
            fields.update(("memory_ids", "memory_mask"))
        require(
            type(batch) is dict and set(batch) == fields, "Only assigned binding route and masks"
        )
        for name in fields:
            want = expected.get(name)
            if want is None:
                like = "memory_ids" if name == "memory_mask" else "input_ids"
                want = [1] * len(expected[like])
            value = batch[name]
            require(
                type(value) is torch.Tensor
                and value.dtype == torch.long
                and value.shape == (1, len(want))
                and value.detach().cpu().tolist() == [want],
                "Binding batch differs from assigned " + name,
            )


def objective(legacy, bank):
    validate_objective(legacy)
    require(type(bank) is BindingBank, "Owned binding bank required")
    return dict(schema=SCHEMA, legacy=copy.deepcopy(legacy), binding=bank.manifest())


def validate(value):
    require(
        type(value) is dict
        and set(value) == {"schema", "legacy", "binding"}
        and value["schema"] == SCHEMA,
        "Binding objective schema",
    )
    validate_objective(value["legacy"])
    b = value["binding"]
    require(
        type(b) is dict
        and set(b) == {"route", "windows", "digest", "policy"}
        and b["route"] in ROUTES
        and b["policy"] == POLICY
        and type(b["windows"]) is int
        and b["windows"] > 0
        and type(b["digest"]) is str
        and len(b["digest"]) == 64
        and all(c in "0123456789abcdef" for c in b["digest"]),
        "Binding manifest",
    )
