"""The native owner's third objective: CE + preservation KL + KL-only distillation.

V26 Phase B (docs/v26/PHASE_B.md, "Objective"). For one window ``w``::

    J_w = sum_C CE / N_w + lambda_P * sum_P KL_P / Np_w + lambda_D * sum_D KL_D / Nd_w

- ``N_w`` counts the supervised tokens of every row that is NOT a distillation row
  (V22's rows; V23's definition). A D row's gold NLL is computed, because the graph
  needs labels, and recorded, but it is never added and never counts in ``N_w``.
- ``Np_w`` is V23's preservation denominator over those same non-D rows, and the P term
  is V23's, unchanged (``preservation_objective``).
- ``Nd_w`` counts the D rows' answer positions; ``KL_D`` is
  ``DistillationTargets.kl_sum``, KL(inline teacher || latent student).

The objective is a pure descriptor: it binds both banks' manifests and the two
coefficients. ``lambda_P`` must be positive (a v3 owner always owns preservation);
``lambda_D`` may be zero, which keeps the D rows' forwards and receipts but adds no
gradient. Which keys are D rows, and every denominator, are the owner's window rule.
"""

from __future__ import annotations

import math

from .distillation_targets import BANK_SCHEMA as DISTILLATION_BANK_SCHEMA
from .distillation_targets import DistillationTargets
from .execution import require
from .preservation_objective import BANK_SCHEMA as PRESERVATION_BANK_SCHEMA
from .preservation_objective import PreservationTargets

SCHEMA = "ltws-native-ce-preservation-distillation-kl-v1"
CE_NORMALIZATION = "whole_window_ce_tokens_excluding_distillation_rows"
PRESERVATION_NORMALIZATION = "whole_window_preservation_tokens"
DISTILLATION_NORMALIZATION = "whole_window_distillation_positions"
DIRECTION = "teacher_to_student"
GOLD_NLL = "recorded_not_added"

_KEYS = {"schema", "ce", "preservation", "distillation"}
_CE_KEYS = {"normalization"}
_PRESERVATION_KEYS = {"coefficient", "normalization", "direction", "bank"}
_DISTILLATION_KEYS = {"coefficient", "normalization", "direction", "gold_nll", "bank"}


def _coefficient(value, *, positive, name):
    require(
        type(value) in (int, float)
        and math.isfinite(value)
        and (value > 0 if positive else value >= 0),
        f"{'Positive' if positive else 'Nonnegative'} finite {name} coefficient",
    )


def objective(
    preservation_coefficient,
    preservation_targets,
    distillation_coefficient,
    distillation_targets,
):
    """The v3 descriptor over two owned banks; both are always required."""
    _coefficient(preservation_coefficient, positive=True, name="preservation")
    _coefficient(distillation_coefficient, positive=False, name="distillation")
    require(
        type(preservation_targets) is PreservationTargets, "Owned preservation targets required"
    )
    require(
        type(distillation_targets) is DistillationTargets, "Owned distillation targets required"
    )
    value = dict(
        schema=SCHEMA,
        ce=dict(normalization=CE_NORMALIZATION),
        preservation=dict(
            coefficient=float(preservation_coefficient),
            normalization=PRESERVATION_NORMALIZATION,
            direction=DIRECTION,
            bank=preservation_targets.manifest(),
        ),
        distillation=dict(
            coefficient=float(distillation_coefficient),
            normalization=DISTILLATION_NORMALIZATION,
            direction=DIRECTION,
            gold_nll=GOLD_NLL,
            bank=distillation_targets.manifest(),
        ),
    )
    validate_objective(value)
    return value


def validate_objective(value):
    """Refuse anything but a complete v3 descriptor; returns True for one."""
    require(
        type(value) is dict and set(value) == _KEYS and value["schema"] == SCHEMA,
        "Unknown objective",
    )
    ce, preservation, distillation = value["ce"], value["preservation"], value["distillation"]
    require(
        type(ce) is dict and set(ce) == _CE_KEYS and ce["normalization"] == CE_NORMALIZATION,
        "CE normalization excludes distillation rows",
    )
    require(
        type(preservation) is dict and set(preservation) == _PRESERVATION_KEYS,
        "Preservation term schema",
    )
    _coefficient(preservation["coefficient"], positive=True, name="preservation")
    require(
        preservation["normalization"] == PRESERVATION_NORMALIZATION
        and preservation["direction"] == DIRECTION
        and type(preservation["bank"]) is dict
        and preservation["bank"].get("schema") == PRESERVATION_BANK_SCHEMA,
        "Preservation normalization/target policy",
    )
    require(
        type(distillation) is dict and set(distillation) == _DISTILLATION_KEYS,
        "Distillation term schema",
    )
    _coefficient(distillation["coefficient"], positive=False, name="distillation")
    require(
        distillation["normalization"] == DISTILLATION_NORMALIZATION
        and distillation["direction"] == DIRECTION
        and distillation["gold_nll"] == GOLD_NLL
        and type(distillation["bank"]) is dict
        and distillation["bank"].get("schema") == DISTILLATION_BANK_SCHEMA,
        "Distillation normalization/target policy",
    )
    p, d = preservation["bank"], distillation["bank"]
    require(
        all(
            p.get(field) is not None and p.get(field) == d.get(field)
            for field in ("source_commit", "original_base_sha256")
        ),
        "Preservation and distillation banks share one source and original host",
    )
    return True
