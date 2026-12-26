"""One native full-update owner: ordered token-weighted windows and CPU masters.

Transport and checkpoint primitives are promoted, not imported from history.
The FP32 Adafactor settings, native-dtype ordered gradient merges, clipping and
native casts match the historical native family. Query-token weighting and the
bridge-free parameter partition are explicit new policies, tested separately.

Exclusive model/RNG ownership is required. Preflighted restore rejects an
invalid payload before writing target tensors or global RNG; device/process
failure during publication is not an atomic transaction. A failed update
poisons the owner: recovery requires a fresh model and a recorded checkpoint.

Four objective modes, chosen by the run contract's objective: legacy CE (v1),
V23's CE + preservation KL (v2), and V26 Phase B's CE + preservation KL +
KL-only distillation (v3, ``distillation_objective``). In v3 a distillation (D)
row is a key of the distillation bank; its gold NLL is recorded, never added,
and its tokens never count in the CE denominator. Every other row is a CE row
of the preservation bank's registry, with exactly V23's arithmetic. V27 (v4)
appends an independent route-bound X trailer without changing v3 denominators.
"""

from __future__ import annotations

import copy
import hashlib
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from torch import nn
from transformers.optimization import Adafactor

from . import binding_objective as bo
from .distillation_objective import SCHEMA as DISTILLATION_SCHEMA
from .distillation_objective import validate_objective as validate_distillation_objective
from .distillation_targets import DistillationTargets
from .native_audit import finite_tree, master_hashes, tree_hash
from .native_memory import NativeMemoryCausalLM
from .offload import CompleteCPUWindow
from .optimizer_state import (
    checkpoint_policy,
    require,
    restore_rng,
    rng_state,
    snapshot,
    tensor_schema,
    validate_optimizer,
    validate_rng,
)
from .preservation_objective import PreservationTargets, validate_objective

FORMAT = "ltws-native-owner-v1"
PRESERVATION_FORMAT = "ltws-native-owner-preservation-v2"
DISTILLATION_FORMAT = "ltws-native-owner-distillation-v3"
BINDING_FORMAT = "ltws-native-owner-binding-v4"
_FORMATS = {
    "ce": FORMAT,
    "preservation": PRESERVATION_FORMAT,
    "distillation": DISTILLATION_FORMAT,
    "binding": BINDING_FORMAT,
}


@dataclass(frozen=True)
class NativeOptimizerConfig:
    learning_rate: float = 2e-7
    weight_decay: float = 0.0
    max_grad_norm: float = 1.0

    def validate(self):
        for name, value in asdict(self).items():
            require(type(value) in (float, int) and math.isfinite(value), f"Finite {name}")
            require(value >= 0 if name == "weight_decay" else value > 0, f"Invalid {name}")


def native_optimizer(masters, config):
    """The exact historical native-family optimizer; no GPU optimizer state."""
    return Adafactor(
        list(masters),
        lr=config.learning_rate,
        eps=(1e-30, 1e-3),
        clip_threshold=1.0,
        decay_rate=-0.8,
        beta1=None,
        weight_decay=config.weight_decay,
        scale_parameter=False,
        relative_step=False,
        warmup_init=False,
    )


def _parameters(model):
    named = list(model.named_parameters())
    require(named and all(p.requires_grad for _, p in named), "Every native parameter trainable")
    require(all(p.dtype in (torch.float32, torch.bfloat16) for _, p in named), "FP32/BF16 host")
    require(len({p.device for _, p in named}) == 1, "One native device per owner")
    require(next(iter(p.device.type for _, p in named)) in ("cpu", "cuda"), "CPU/CUDA owner")
    # A tied parameter is one physical object, never two optimizations. Distinct
    # Parameter objects sharing storage are not a supported alias representation.
    storage = [(p.device, p.untyped_storage().data_ptr()) for _, p in named]
    require(len(set(storage)) == len(storage), "Distinct parameters share storage")
    canonical = {id(p): n for n, p in named}
    aliases = {n: canonical[id(p)] for n, p in model.named_parameters(remove_duplicate=False)}
    return named, aliases


def _schema(named):
    return {
        n: dict(shape=list(p.shape), dtype=str(p.dtype), stride=list(p.stride())) for n, p in named
    }


def _execution(graph):
    model = graph.model
    config = getattr(model, "config", None)
    return dict(
        graph=graph.contract(),
        config=config.to_dict() if config is not None else None,
        modules=[
            (n, type(m).__module__, type(m).__qualname__, m.extra_repr(), m.training)
            for n, m in graph.named_modules()
        ],
        checkpointing=checkpoint_policy(model),
        runtime=dict(torch=str(torch.__version__), cuda=torch.version.cuda),
        backends=dict(
            mkldnn=torch.backends.mkldnn.enabled,
            math_sdpa=torch.backends.cuda.math_sdp_enabled(),
            flash_sdpa=torch.backends.cuda.flash_sdp_enabled(),
            efficient_sdpa=torch.backends.cuda.mem_efficient_sdp_enabled(),
            cudnn_sdpa=torch.backends.cuda.cudnn_sdp_enabled(),
            bf16_reduced_precision=torch.backends.cuda.matmul.allow_bf16_reduced_precision_reduction,
            matmul_tf32=torch.backends.cuda.matmul.allow_tf32,
            cudnn_tf32=torch.backends.cudnn.allow_tf32,
        ),
        deterministic=torch.are_deterministic_algorithms_enabled(),
        deterministic_warn_only=torch.is_deterministic_algorithms_warn_only_enabled(),
        matmul_precision=torch.get_float32_matmul_precision(),
        threads=torch.get_num_threads(),
        device=str(next(model.parameters()).device),
    )


def _validate_contract(contract):
    require(
        isinstance(contract, dict)
        and set(contract)
        == {
            "source_commit",
            "original_base_sha256",
            "data_sha256",
            "objective",
        },
        "Explicit source/base/data/objective contract",
    )
    for key, length in (("source_commit", 40), ("original_base_sha256", 64), ("data_sha256", 64)):
        require(
            isinstance(contract[key], str) and re.fullmatch(f"[0-9a-f]{{{length}}}", contract[key]),
            f"Invalid {key}",
        )
    _objective_mode(contract["objective"])


def _objective_mode(objective):
    """The validated objective selects the checkpoint schema."""
    if type(objective) is dict and objective.get("schema") == bo.SCHEMA:
        bo.validate(objective)
        return "binding"
    if type(objective) is dict and objective.get("schema") == DISTILLATION_SCHEMA:
        validate_distillation_objective(objective)
        return "distillation"
    return "preservation" if validate_objective(objective) else "ce"


def _bind_bank(contract, targets, kind, bank, *, full, owned, mismatch):
    require(type(targets) is kind, owned)
    targets.validate(full=full)
    manifest = targets.manifest()
    require(manifest == bank, mismatch)
    require(
        manifest["source_commit"] == contract["source_commit"]
        and manifest["original_base_sha256"] == contract["original_base_sha256"],
        "Teacher source/original host mismatch",
    )


def _validate_targets(contract, targets, distillation=None, *, binding=None, full=False):
    """The objective mode, after binding exactly the banks that mode owns."""
    mode = _objective_mode(contract["objective"])
    if mode == "binding":
        require(
            type(binding) is bo.BindingBank
            and binding.manifest() == contract["objective"]["binding"],
            "Binding bank identity or route changed",
        )
        _validate_targets(
            contract | {"objective": contract["objective"]["legacy"]},
            targets,
            distillation,
            full=full,
        )
        return mode
    require(binding is None, "Only v4 owns a binding bank")
    if mode == "ce":
        require(targets is None, "Legacy CE must not own preservation targets")
        require(distillation is None, "Only the v3 objective owns distillation targets")
        return mode
    require(distillation is None or mode == "distillation", "V2 must not own distillation targets")
    objective = contract["objective"]
    _bind_bank(
        contract,
        targets,
        PreservationTargets,
        objective["bank"] if mode == "preservation" else objective["preservation"]["bank"],
        full=full,
        owned="Owned preservation targets required",
        mismatch="Preservation bank identity mismatch",
    )
    if mode == "distillation":
        _bind_bank(
            contract,
            distillation,
            DistillationTargets,
            objective["distillation"]["bank"],
            full=full,
            owned="Owned distillation targets required",
            mismatch="Distillation bank identity mismatch",
        )
    return mode


def _registered(preservation, key):
    """Registry membership through the bank's public check (which revalidates it)."""
    return preservation.registered(key)


def _split_window(preservation, distillation, rows, binding=None, step=None):
    """One v3 window's ``(CE rows, P rows, D rows)``, each ordered as declared.

    A D row is a key of the distillation bank and declares exactly its answer
    positions (``DistillationTargets.window``, which also refuses teacher keys and
    a window without D rows). Every other row is a CE row: registered in the
    preservation bank's registry, with its registered count, and never a D key
    (``PreservationTargets.window``, which also refuses a window without P rows).
    """
    rows = tuple((k, n) for k, n in rows)
    d_plan = tuple(distillation.window(rows))
    if binding is not None:
        require(rows == binding.window(step), "Binding schedule/route prefix mismatch")
        extra = binding.trailer(step)
        require(
            all(k not in distillation and not preservation.registered(k) for k, _ in extra),
            "Binding row overlaps a teacher bank",
        )
        rows = rows[: -len(extra)]
    d_keys = {k for k, _ in d_plan}
    preservation.validate()
    require(
        not any(_registered(preservation, k) for k in d_keys),
        "A distillation row is never a registered CE row",
    )
    ce_plan = tuple(r for r in rows if r[0] not in d_keys)
    p_plan = tuple(preservation.window(ce_plan))
    return ce_plan, p_plan, d_plan


def _gradient_l2(grads):
    """FP32 L2 norm over every native gradient (one device per owner)."""
    norms = [torch.linalg.vector_norm(g.detach(), dtype=torch.float32) for g in grads]
    return float(torch.linalg.vector_norm(torch.stack(norms)))


@torch.no_grad()
def convert_gradients(masters, gradients, *, host_boundary=None):
    """Take ownership of a validated window; no reordering, clipping or update."""
    if host_boundary is not None:
        # Staging is no longer live. The BF16 sums are still owned by
        # gradients; reserve an entire FP32 gradient set before copying.
        expansion = sum(m.nbytes for m in masters.values())
        host_boundary("after_take", expansion)
    converted = getattr(host_boundary, "converted", None)
    for name, master in masters.items():
        source_bytes = gradients[name].nbytes
        master.grad = gradients.pop(name).float()
        if converted is not None:
            converted(source_bytes)
    require(not gradients, "Unexpected gradients")
    if host_boundary is not None:
        host_boundary("after_conversion", 0)


class _ProjectedState(dict):
    """Hash one native cast at a time instead of materializing a second 7B model."""

    def __init__(self, model, masters, aliases):
        super().__init__(model.state_dict())
        self.masters, self.aliases = masters, aliases

    def __getitem__(self, name):
        value = super().__getitem__(name)
        if name in self.aliases:
            return self.masters[self.aliases[name]].detach().to(value.dtype)
        return value


class NativeFullUpdateOwner:
    """FP32 CPU masters for exactly one NativeMemoryCausalLM's native parameters.

    Before a window, declare ordered (row key, supervised token count) pairs.
    Each row's *summed* NLL is divided by the declared window token count before
    backward. No optimizer or native weight changes until the whole window
    completes. Only clean window boundaries can be checkpointed.

    In v3 (``distillation`` owned), the CE denominator counts only non-D rows.
    """

    def __init__(
        self,
        graph,
        *,
        config,
        run_contract,
        preservation=None,
        distillation=None,
        binding=None,
        _master_state=None,
    ):
        require(type(graph) is NativeMemoryCausalLM, "Native memory graph required")
        require(type(config) is NativeOptimizerConfig, "Explicit native optimizer config")
        config.validate()
        _validate_contract(run_contract)
        self._objective_mode = _validate_targets(
            run_contract, preservation, distillation, binding=binding, full=True
        )
        self._has_preservation = self._objective_mode != "ce"
        self._has_distillation = self._objective_mode in ("distillation", "binding")
        self._has_binding = self._objective_mode == "binding"
        self.binding, self._binding_id = binding, id(binding)
        self.binding_tokens_seen, self.binding_history = 0, []
        self.preservation = preservation
        self._preservation_id = id(preservation)
        self.distillation = distillation
        self._distillation_id = id(distillation)
        self.preservation_tokens_seen, self.preservation_history = 0, []
        self.distillation_tokens_seen, self.distillation_history = 0, []
        self._preservation_plan = ()
        self._ce_plan, self._distillation_plan = (), ()
        require(
            tree_hash(graph.model.state_dict()) == run_contract["original_base_sha256"],
            "Initialize/restore into the pinned original host",
        )
        self.graph, self.model = graph, graph.model
        self.named, self.aliases = _parameters(self.model)
        require(all(p.grad is None for _, p in self.named), "Target has live gradients")
        self.config, self.run_contract = config, copy.deepcopy(run_contract)
        self.execution = copy.deepcopy(_execution(graph))
        self.schema = _schema(self.named)
        self.buffers = snapshot(dict(self.model.named_buffers(remove_duplicate=False)))
        self._buffer_hash = tree_hash(self.buffers)
        self._policy_hash = tree_hash((asdict(config), self.run_contract, self.execution))
        self.masters = {}
        if _master_state is not None:
            require(set(_master_state) == set(dict(self.named)), "Master keys")
        for name, param in self.named:
            value = (
                param.detach().to(device="cpu", dtype=torch.float32, copy=True)
                if _master_state is None
                else _master_state[name].detach().clone()
            )
            tensor_schema(value, param.shape, torch.float32)
            require(finite_tree(value), "Nonfinite master")
            self.masters[name] = nn.Parameter(value)
        self.optimizer = native_optimizer(self.masters.values(), config)
        self._optimizer_policy = self._get_optimizer_policy()
        self.completed_steps, self.tokens_seen, self.history = 0, 0, []
        self.window, self.plan, self.cursor = None, (), 0
        self.failed = False
        self._record_versions()

    def _get_optimizer_policy(self):
        return [
            {k: v for k, v in group.items() if k != "params"}
            for group in self.optimizer.param_groups
        ]

    def _record_versions(self):
        self._versions = {n: p._version for n, p in self.named}
        self._master_versions = {n: p._version for n, p in self.masters.items()}
        self._cursor_hash = tree_hash(self._cursor_state())

    def _cursor_state(self):
        value = (self.completed_steps, self.tokens_seen, self.history)
        if self._has_preservation:
            value += (self.preservation_tokens_seen, self.preservation_history)
        if self._has_distillation:
            value += (self.distillation_tokens_seen, self.distillation_history)
        if self._has_binding:
            value += (self.binding_tokens_seen, self.binding_history)
        return value

    def _validate(self):
        require(not self.failed, "Failed owner requires fresh restore")
        require(
            tree_hash(self._cursor_state()) == self._cursor_hash,
            "Completed cursor/history changed",
        )
        require(self.execution == _execution(self.graph), "Recorded execution changed")
        require(id(self.preservation) == self._preservation_id, "Target ownership changed")
        require(id(self.distillation) == self._distillation_id, "Distillation ownership changed")
        require(
            id(self.binding) == self._binding_id
            and self._has_binding == (self.binding is not None),
            "Binding ownership changed",
        )
        require(
            _validate_targets(
                self.run_contract, self.preservation, self.distillation, binding=self.binding
            )
            == self._objective_mode,
            "Objective mode changed",
        )
        if self._has_distillation and self.window is not None:
            require(
                _split_window(
                    self.preservation,
                    self.distillation,
                    self.plan,
                    self.binding,
                    self.completed_steps,
                )
                == (self._ce_plan, self._preservation_plan, self._distillation_plan),
                "Distillation window plan/denominators changed",
            )
        elif self._has_preservation and self.window is not None:
            require(
                tuple(self.preservation.window(self.plan)) == self._preservation_plan,
                "Preservation window denominator changed",
            )
        require(tree_hash(self.buffers) == self._buffer_hash, "Recorded buffers changed")
        require(
            self.graph.model is self.model
            and self.graph.host.model is self.model
            and self.graph.host.cuts.base_model is self.model,
            "Host identity changed",
        )
        named, aliases = _parameters(self.model)
        require(
            [(n, id(p)) for n, p in named] == [(n, id(p)) for n, p in self.named],
            "Parameter ownership changed",
        )
        require(aliases == self.aliases and _schema(named) == self.schema, "Native schema changed")
        require(
            tree_hash((asdict(self.config), self.run_contract, _execution(self.graph)))
            == self._policy_hash,
            "Execution/config/contract changed",
        )
        require(
            tree_hash(dict(self.model.named_buffers(remove_duplicate=False))) == self._buffer_hash,
            "Host buffer changed",
        )
        require(all(p._version == self._versions[n] for n, p in named), "Out-of-band native update")
        require(list(self.masters) == [n for n, _ in named], "Master ownership changed")
        for name, param in named:
            master = self.masters[name]
            tensor_schema(master, param.shape, torch.float32)
            require(
                master.requires_grad and master._version == self._master_versions[name],
                "Master policy/content changed",
            )
        require(self._get_optimizer_policy() == self._optimizer_policy, "Optimizer policy changed")
        owned = [p for group in self.optimizer.param_groups for p in group["params"]]
        require(
            [id(p) for p in owned] == [id(p) for p in self.masters.values()],
            "Optimizer ownership changed",
        )

    def _clean_boundary(self):
        self._validate()
        require(self.window is None and not self.plan and self.cursor == 0, "Active window")
        require(
            all(p.grad is None for p in [*(p for _, p in self.named), *self.masters.values()]),
            "Stale gradients",
        )

    def begin_window(self, rows):
        self._clean_boundary()
        rows = tuple(rows)
        require(
            rows and all(isinstance(r, (tuple, list)) and len(r) == 2 for r in rows),
            "Declare ordered row keys and token counts",
        )
        require(
            all(isinstance(k, str) and k and type(n) is int and n > 0 for k, n in rows),
            "Nonempty keys and positive integer token counts",
        )
        require(len({k for k, _ in rows}) == len(rows), "Duplicate window key")
        if self._has_distillation:
            self._ce_plan, self._preservation_plan, self._distillation_plan = _split_window(
                self.preservation, self.distillation, rows, self.binding, self.completed_steps
            )
        elif self._has_preservation:
            self._preservation_plan = tuple(self.preservation.window(rows))
        self.plan, self.cursor = tuple((k, n) for k, n in rows), 0
        self.window = CompleteCPUWindow(self.named, merge_device="cpu")

    def _poison(self):
        if self.window is not None:
            self.window.discard()
        for p in self.masters.values():
            p.grad = None
        self.failed = True

    def accumulate(self, key, batch):
        self._validate()
        require(self.window is not None and self.cursor < len(self.plan), "No pending window row")
        require(key == self.plan[self.cursor][0], "Row ordering/duplication mismatch")
        require(all(p.grad is None for _, p in self.named), "Unspilled native gradient")
        try:
            if self._has_distillation:
                return self._accumulate_distillation(key, batch)
            if self._has_preservation:
                self.preservation.require_batch(key, batch)
            result = self.graph(**batch)
            require(result.supervised_tokens == self.plan[self.cursor][1], "Token count mismatch")
            require(
                result.loss_sum is not None
                and result.loss_sum.requires_grad
                and bool(torch.isfinite(result.loss_sum)),
                "Finite live summed NLL required",
            )
            loss = result.loss_sum / sum(n for _, n in self.plan)
            preservation_receipt = {}
            if self._has_preservation:
                kl = self.preservation.kl_sum(key, result.logits)
                np = sum(n for _, n in self._preservation_plan)
                scaled_kl = None
                if kl is not None:
                    scaled_kl = self.run_contract["objective"]["coefficient"] * kl / np
                    loss = loss + scaled_kl
                preservation_receipt = dict(
                    ce_denominator=sum(n for _, n in self.plan),
                    preservation_denominator=np,
                    preservation_tokens=result.supervised_tokens if kl is not None else 0,
                    kl_sum=float(kl.detach()) if kl is not None else None,
                    scaled_kl=float(scaled_kl.detach()) if scaled_kl is not None else None,
                    scaled_ce=float((result.loss_sum / sum(n for _, n in self.plan)).detach()),
                )
            loss.backward()
            require(
                all(
                    p.grad is not None and bool(torch.isfinite(p.grad).all()) for _, p in self.named
                ),
                "Missing/nonfinite physical gradient",
            )
            transfer = self.window.spill()
            self.cursor += 1
            return dict(
                key=key,
                tokens=result.supervised_tokens,
                loss_sum=float(result.loss_sum.detach()),
                scaled_loss=float(loss.detach()),
                transfer=transfer,
                **preservation_receipt,
            )
        except Exception:
            self._poison()
            raise

    def _accumulate_distillation(self, key, batch):
        """One v3 row. A CE row is exactly V23's arithmetic over the non-D denominator;
        a D row adds only ``lambda_D * KL_D / Nd``, its gold NLL recorded, never added."""
        declared = self.plan[self.cursor][1]
        distilled = key in dict(self._distillation_plan)
        extra = self._has_binding and key in dict(self.binding.trailer(self.completed_steps))
        if extra:
            self.binding.require_batch(self.completed_steps, key, batch)
        else:
            (self.distillation if distilled else self.preservation).require_batch(key, batch)
        result = self.graph(**batch)
        require(result.supervised_tokens == declared, "Token count mismatch")
        require(
            result.loss_sum is not None
            and result.loss_sum.requires_grad
            and bool(torch.isfinite(result.loss_sum)),
            "Finite live summed NLL required",
        )
        objective = self.run_contract["objective"]
        if self._has_binding:
            objective = objective["legacy"]
        n = sum(n for _, n in self._ce_plan)
        np = sum(n for _, n in self._preservation_plan)
        nd = sum(n for _, n in self._distillation_plan)
        kl = scaled_kl = distillation_kl = scaled_distillation_kl = scaled_ce = None
        receipt = {}
        if extra:
            loss = result.loss_sum / n
            with torch.no_grad():
                parts = torch.nn.functional.cross_entropy(
                    result.logits[0, -3:-1].float(), batch["labels"][0, -2:], reduction="none"
                )
                receipt = dict(
                    binding_route=self.binding.route,
                    scaled_binding_ce=float(loss.detach()),
                    word_nll=float(parts[0]),
                    eos_nll=float(parts[1]),
                    word_argmax=int(result.logits[0, -3].argmax()),
                    eos_argmax=int(result.logits[0, -2].argmax()),
                )
        elif distilled:
            distillation_kl = self.distillation.kl_sum(key, result.logits)
            scaled_distillation_kl = objective["distillation"]["coefficient"] * distillation_kl / nd
            loss = scaled_distillation_kl
        else:
            scaled_ce = result.loss_sum / n
            loss = scaled_ce
            kl = self.preservation.kl_sum(key, result.logits)
            if kl is not None:
                scaled_kl = objective["preservation"]["coefficient"] * kl / np
                loss = loss + scaled_kl
        loss.backward()
        require(
            all(p.grad is not None and bool(torch.isfinite(p.grad).all()) for _, p in self.named),
            "Missing/nonfinite physical gradient",
        )
        native_grad_l2 = _gradient_l2(p.grad for _, p in self.named)
        transfer = self.window.spill()
        self.cursor += 1

        def value(x):
            return None if x is None else float(x.detach())

        return dict(
            key=key,
            role="binding" if extra else "distillation" if distilled else "ce",
            tokens=result.supervised_tokens,
            loss_sum=float(result.loss_sum.detach()),
            scaled_ce=value(scaled_ce),
            kl_sum=value(kl),
            scaled_kl=value(scaled_kl),
            distillation_kl_sum=value(distillation_kl),
            scaled_distillation_kl=value(scaled_distillation_kl),
            ce_denominator=n,
            preservation_denominator=np,
            distillation_denominator=nd,
            scaled_loss=float(loss.detach()),
            native_grad_l2=native_grad_l2,
            transfer=transfer,
            **receipt,
        )

    @torch.no_grad()
    def step(self, *, host_boundary=None):
        """Consume one window, optionally observing two host ownership boundaries.

        The callback sees only phases and byte counts, never live tensors.
        Its optional converted(nbytes) hook runs after dropping the source,
        in the same parameter order. No call can precede a successful take.
        It must not mutate numerics or RNG. A failed boundary poisons the owner
        before the optimizer can run. Default execution is unchanged.
        """
        self._validate()
        require(self.window is not None and self.cursor == len(self.plan), "Incomplete window")
        try:
            gradients, transfer = self.window.take(len(self.plan))
            convert_gradients(self.masters, gradients, host_boundary=host_boundary)
            norm = torch.nn.utils.clip_grad_norm_(
                list(self.masters.values()), self.config.max_grad_norm, error_if_nonfinite=True
            )
            before = master_hashes(self.masters)
            self.optimizer.step()
            self.optimizer.zero_grad(set_to_none=True)
            require(
                finite_tree(self.masters) and finite_tree(self.optimizer.state_dict()),
                "Nonfinite optimizer result",
            )
            after = master_hashes(self.masters)
            changes = []
            for name, native in self.named:
                master = self.masters[name]
                cast = master.detach().to(native.dtype)
                require(finite_tree(cast), "Nonfinite native cast")
                changed = int((native.detach().cpu() != cast).count_nonzero())
                native.copy_(cast, non_blocking=False)
                require(torch.equal(native.detach().cpu(), cast), "Native cast/copy mismatch")
                changes.append(
                    dict(
                        name=name,
                        master_changed=after[name] != before[name],
                        native_changed_elements=changed,
                    )
                )
            self.completed_steps += 1
            ce_plan = self._ce_plan if self._has_distillation else self.plan
            self.tokens_seen += sum(n for _, n in ce_plan)
            self.history.append(list(self.plan))
            if self._has_preservation:
                self.preservation_tokens_seen += sum(n for _, n in self._preservation_plan)
                self.preservation_history.append(list(self._preservation_plan))
                self._preservation_plan = ()
            if self._has_distillation:
                self.distillation_tokens_seen += sum(n for _, n in self._distillation_plan)
                self.distillation_history.append(list(self._distillation_plan))
                self._ce_plan, self._distillation_plan = (), ()
            if self._has_binding:
                extra = self.binding.trailer(self.completed_steps - 1)
                self.binding_tokens_seen += sum(n for _, n in extra)
                self.binding_history.append(list(extra))
            self.window, self.plan, self.cursor = None, (), 0
            self._record_versions()
            result = dict(
                completed_steps=self.completed_steps,
                tokens_seen=self.tokens_seen,
                preclip_native_l2=float(norm),
                changes=changes,
                transfer=transfer,
            )
            if self._has_preservation:
                result["preservation_tokens_seen"] = self.preservation_tokens_seen
            if self._has_distillation:
                result["distillation_tokens_seen"] = self.distillation_tokens_seen
                # torch's clip_grad_norm_ coefficient for this window, as it applied it.
                coefficient = float(self.config.max_grad_norm) / (norm + 1e-6)
                result["clip_coefficient"] = float(torch.clamp(coefficient, max=1.0))
            if self._has_binding:
                result["binding_tokens_seen"] = self.binding_tokens_seen
            return result
        except Exception:
            self._poison()
            raise

    def payload(self):
        self._clean_boundary()
        if self._has_preservation:
            self.preservation.validate(full=True)
        if self._has_distillation:
            self.distillation.validate(full=True)
        require(
            all(
                torch.equal(p.detach().cpu(), self.masters[n].detach().to(p.dtype))
                for n, p in self.named
            ),
            "Native/master cast identity at checkpoint",
        )
        extra = (
            dict(
                preservation_tokens_seen=self.preservation_tokens_seen,
                preservation_history=self.preservation_history,
            )
            if self._has_preservation
            else {}
        )
        if self._has_distillation:
            extra.update(
                distillation_tokens_seen=self.distillation_tokens_seen,
                distillation_history=self.distillation_history,
            )
        if self._has_binding:
            extra.update(
                binding_tokens_seen=self.binding_tokens_seen, binding_history=self.binding_history
            )
        return snapshot(
            dict(
                format=_FORMATS[self._objective_mode],
                run_contract=self.run_contract,
                config=asdict(self.config),
                execution=self.execution,
                aliases=self.aliases,
                schema=self.schema,
                buffers=self.buffers,
                completed_steps=self.completed_steps,
                tokens_seen=self.tokens_seen,
                history=self.history,
                masters=self.masters,
                optimizer=self.optimizer.state_dict(),
                rng=rng_state(),
                native_sha256=tree_hash(self.model.state_dict()),
                **extra,
            )
        )

    def save(self, path):
        path = Path(path)
        require(not path.exists(), "Checkpoint path already exists")
        payload = self.payload()
        with path.open("xb") as stream:
            torch.save(payload, stream)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return dict(
            path=path.name,
            bytes=path.stat().st_size,
            sha256=digest,
            state_sha256=tree_hash(payload),
            completed_steps=self.completed_steps,
        )

    @classmethod
    def restore(
        cls,
        graph,
        payload,
        *,
        config,
        expected_run_contract,
        expected_state_sha256,
        preservation=None,
        distillation=None,
        binding=None,
    ):
        """Validate everything on private CPU state, then publish native casts and RNG."""
        require(tree_hash(payload) == expected_state_sha256, "Checkpoint content receipt mismatch")
        keys = {
            "format",
            "run_contract",
            "config",
            "execution",
            "aliases",
            "schema",
            "buffers",
            "completed_steps",
            "tokens_seen",
            "history",
            "masters",
            "optimizer",
            "rng",
            "native_sha256",
        }
        config.validate()
        _validate_contract(expected_run_contract)
        mode = _validate_targets(
            expected_run_contract, preservation, distillation, binding=binding, full=True
        )
        enabled, distilled = mode != "ce", mode in ("distillation", "binding")
        if mode == "binding":
            keys |= {"binding_tokens_seen", "binding_history"}
        if enabled:
            keys |= {"preservation_tokens_seen", "preservation_history"}
        if distilled:
            keys |= {"distillation_tokens_seen", "distillation_history"}
        require(
            set(payload) == keys and payload["format"] == _FORMATS[mode],
            "Checkpoint schema",
        )
        require(
            payload["run_contract"] == expected_run_contract
            and payload["config"] == asdict(config),
            "Resume provenance/config mismatch",
        )
        require(payload["execution"] == _execution(graph), "Resume execution mismatch")
        require(finite_tree(payload), "Nonfinite checkpoint")
        named, aliases = _parameters(graph.model)
        require(all(p.grad is None for _, p in named), "Restore target has live gradients")
        require(
            payload["schema"] == _schema(named) and payload["aliases"] == aliases,
            "Resume native schema/alias mismatch",
        )
        buffers = dict(graph.model.named_buffers(remove_duplicate=False))
        require(set(payload["buffers"]) == set(buffers), "Buffer keys")
        for name, value in buffers.items():
            saved = payload["buffers"][name]
            tensor_schema(saved, value.shape, value.dtype)
            require(torch.equal(saved, value.detach().cpu()), "Buffer mismatch")
        require(set(payload["masters"]) == set(dict(named)), "Master keys")
        for name, param in named:
            tensor_schema(payload["masters"][name], param.shape, torch.float32)
        steps, tokens, history = (
            payload["completed_steps"],
            payload["tokens_seen"],
            payload["history"],
        )
        require(
            type(steps) is int and steps >= 0 and type(tokens) is int and tokens >= 0,
            "Invalid completed cursor",
        )
        require(type(history) is list and len(history) == steps, "Window history length")
        for rows in history:
            require(
                type(rows) is list
                and rows
                and all(
                    isinstance(r, (tuple, list))
                    and len(r) == 2
                    and isinstance(r[0], str)
                    and r[0]
                    and type(r[1]) is int
                    and r[1] > 0
                    for r in rows
                ),
                "Window history schema",
            )
            require(len({k for k, _ in rows}) == len(rows), "Duplicate history key")
        if distilled:
            # Every window is reclassified by the banks: CE, P and D rows as at begin_window.
            split = [
                _split_window(preservation, distillation, rows, binding, step)
                for step, rows in enumerate(history)
            ]
            ce_history = [ce for ce, _, _ in split]
        else:
            ce_history = history
        require(tokens == sum(n for rows in ce_history for _, n in rows), "Token cursor mismatch")
        if enabled:
            ph = payload["preservation_history"]
            pn = payload["preservation_tokens_seen"]
            if distilled:
                expected = [list(p) for _, p, _ in split]
            else:
                expected = [preservation.window(rows) for rows in history]
            require(
                type(ph) is list and tree_hash(ph) == tree_hash(expected),
                "Preservation history/denominator mismatch",
            )
            require(
                type(pn) is int and pn == sum(n for rows in expected for _, n in rows),
                "Preservation token cursor mismatch",
            )
        if distilled:
            dh = payload["distillation_history"]
            dn = payload["distillation_tokens_seen"]
            expected_d = [list(d) for _, _, d in split]
            require(
                type(dh) is list and tree_hash(dh) == tree_hash(expected_d),
                "Distillation history/denominator mismatch",
            )
            require(
                type(dn) is int and dn == sum(n for rows in expected_d for _, n in rows),
                "Distillation token cursor mismatch",
            )
        if mode == "binding":
            bh, bn = payload["binding_history"], payload["binding_tokens_seen"]
            expected_x = [list(binding.trailer(i)) for i in range(steps)]
            require(
                type(bh) is list and tree_hash(bh) == tree_hash(expected_x),
                "Binding history mismatch",
            )
            require(
                type(bn) is int and bn == sum(n for w in expected_x for _, n in w),
                "Binding token cursor mismatch",
            )
        require(
            tree_hash(_ProjectedState(graph.model, payload["masters"], aliases))
            == payload["native_sha256"],
            "Projected native content mismatch",
        )
        validate_rng(payload["rng"])
        # Constructor verifies the original host hash, owns independent masters,
        # and does not write to the native model or process RNG.
        owner = cls(
            graph,
            config=config,
            run_contract=expected_run_contract,
            preservation=preservation,
            distillation=distillation,
            binding=binding,
            _master_state=payload["masters"],
        )
        validate_optimizer(payload["optimizer"], owner.optimizer, steps, base=True)
        owner.optimizer.load_state_dict(snapshot(payload["optimizer"]))
        with torch.no_grad():
            for name, param in owner.named:
                param.copy_(owner.masters[name].detach().to(param.dtype), non_blocking=False)
        restore_rng(payload["rng"])
        owner.completed_steps, owner.tokens_seen, owner.history = (
            steps,
            tokens,
            copy.deepcopy(history),
        )
        if enabled:
            owner.preservation_tokens_seen = pn
            owner.preservation_history = copy.deepcopy(ph)
        if distilled:
            owner.distillation_tokens_seen = dn
            owner.distillation_history = copy.deepcopy(dh)
        if mode == "binding":
            owner.binding_tokens_seen, owner.binding_history = bn, copy.deepcopy(bh)
        owner._record_versions()
        return owner
