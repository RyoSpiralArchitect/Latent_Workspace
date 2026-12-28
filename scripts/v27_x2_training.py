"""V27 X2 paired full updates. Numerical work is owned by the existing native v4 engine."""

from __future__ import annotations

import gc
import time
from pathlib import Path
from types import SimpleNamespace

import run_v26_phase_b as old
import v27_ft_bridge as bridge
import v27_x2_host as host
import v27_x2_witness as meter

from latent_workspace import binding_objective as bo
from latent_workspace import execution as ex
from latent_workspace import native_audit as audit

need = ex.require
common = old.common
CHECKS = ("teacher", "canary_I", "replay_I", "canary_W", "replay_W")
TRAIN = ("arm_I", "arm_W")
ROLES = CHECKS + TRAIN
STATUS = {r: f"X2_FT02_{r.upper()}_COMPLETE" for r in ROLES}
UPDATES = dict(zip(ROLES, (0, 2, 1, 2, 1, 32, 32), strict=True))
NAMES = {
    r: f"{r}_step{1 if r.startswith('canary') else 32}.pt"
    for r in ROLES
    if r.startswith(("canary", "arm"))
}
REMAINING_WRITES = dict(zip(ROLES, (2, 2, 1, 1, 0, 2, 1), strict=True))


def reserve(plan, role, legacy):
    total = old.snapshots.future_write_bytes(plan["checkpoint_max_bytes"], REMAINING_WRITES[role])
    if role == "teacher":
        total += legacy["target_file_max_bytes"] + legacy["distillation_target_file_max_bytes"]
    return total + plan["contention_reserve_bytes"] + plan["phase_receipts_reserve_bytes"]


def recipe(plan):
    """Numerical setup only; never call the V26 dispatcher or switch to cut 8."""
    cfg = ex.read(old.ROOT / old.PLAN)
    old.validate(cfg)
    cfg["checkpoint_names"] = list(NAMES.values())
    cfg["admission_forecast_bytes"] = {r: reserve(plan, r, cfg) for r in ROLES}
    return cfg


def inputs(plan, cfg):
    tok = Path(plan["tokenizer"])
    lookup, pair, ledger = bridge.prepare(tok, material="x2")
    common.exact(ledger, meter.schedule(), "actual operator X2 ledger")
    groups = meter.bank.verify(tok)
    meter.census(groups, ledger["ledger"])
    v22, schedule, manifest, _ = old.load_v22(cfg)
    bundle = old.load_rows(cfg)
    common.exact(lookup, old.rows_lookup(v22, bundle), "actual row content")
    registered, eligible = old.registry(v22, schedule, cfg)
    d_keys = {x["student"]["key"] for x in bundle["pairs"]}
    windows = old.windows(schedule, bundle, cfg, v22)["training"]
    for b in pair.values():
        for i, w in enumerate(windows):
            need(
                tuple((k, lookup[k]["supervised_tokens"]) for k in w) == b.window(i)[:-8],
                "exact legacy assignment and order",
            )
    return SimpleNamespace(
        ledger=ledger,
        pair=pair,
        groups=groups,
        lookup=lookup,
        rows=v22,
        schedule=schedule,
        meta=dict(v22_manifest=manifest, rows_manifest_audit=bundle["audit"]),
        registered=registered,
        eligible=eligible,
        bundle=bundle,
        p_keys=set(eligible),
        d_keys=d_keys,
        ddev=[k for d in old.DATASETS for k in old.student_keys(bundle, "d_dev", d)],
        book=bridge.PaletteBook(tok, "x2"),
        ids=bridge.alternatives(groups),
    )


def prepare(core, args, plan, seal, cfg, ctx, objective):
    role = args.role
    scope = "teacher" if role == "teacher" else "scientific" if role in TRAIN else "canary"
    # Bind both token views, legacy exposure/order and meter in the native data digest;
    # the v4 objective additionally binds the selected route and both teacher bodies.
    spec = dict(
        scope=scope,
        schedule=ctx.ledger["data_sha256"],
        paired_views=ctx.ledger["arms"],
        meter_width=plan["meter_width"],
        plan=ex.plan_hash(plan),
    )
    ex.write_new(args.output / "X2_INPUTS.json", spec)
    return old.prepare(
        core,
        args,
        cfg,
        seal,
        cut=4,
        stream="x2:" + ex.plan_hash(spec),
        forecast=reserve(plan, role, cfg),
        objective=objective,
        data=ctx.meta,
    )


def teacher(core, args, plan, seal):
    from latent_workspace import teacher_targets
    from latent_workspace.native_audit import tree_hash

    cfg = recipe(plan)
    ctx = inputs(plan, cfg)
    out = args.output
    graph, _, contract, guard, _ = prepare(core, args, plan, seal, cfg, ctx, old.TEACHER_OBJECTIVE)
    device = next(graph.parameters()).device
    need(device.type == cfg["teacher_device"] == "cuda", "original teacher CUDA")
    native = contract["original_base_sha256"]
    targets = [x["teacher"] for x in ctx.bundle["pairs"]]
    ex.write_new(out / "DISTILLATION_REGISTRY.json", ctx.bundle["registry"])
    banks = {}
    for label, prefix, rows, keys, nbytes, policy in (
        ("P", "", ctx.registered, ctx.eligible, cfg["teacher_tensor_bytes"], cfg["teacher_policy"]),
        (
            "D",
            "DISTILLATION_",
            targets,
            [r["key"] for r in targets],
            cfg["prepared"]["distillation_tensor_bytes"],
            cfg["distillation_teacher_policy"],
        ),
    ):
        name = prefix + "TEACHER_TARGETS"
        print(f"teacher: {label} {len(keys)} contexts plus same-weight sentinels", flush=True)
        receipt, checks = teacher_targets.build(
            graph,
            rows,
            keys,
            path=out / f"PRIVATE_{name}.safetensors",
            teacher_policy=policy,
            expected_tensor_bytes=nbytes,
            max_file_bytes=cfg[
                "target_file_max_bytes" if label == "P" else "distillation_target_file_max_bytes"
            ],
            vocabulary=cfg["vocabulary"],
            device=device,
            native_sha256=native,
            source_commit=seal["source_commit"],
            guard=guard,
        )
        ex.write_new(out / (name + ".json"), receipt)
        ex.write_new(out / (prefix + "SAME_WEIGHT_SENTINELS.json"), checks)
        old.require_bitwise(checks, len(keys), label)
        reference = Path(old.OUTPUT_ROOT) / "raw" / "teacher" / (name + ".json")
        need(
            ex.digest(reference) == plan["teacher_archive_sha256"][name + ".json"],
            "teacher reference changed",
        )
        archived = ex.read(reference)
        # Source changes by design. Body and every row must still match.
        common.exact(
            receipt, archived | dict(source_commit=seal["source_commit"]), "original " + label
        )
        banks[label] = dict(
            rows=len(keys),
            positions=sum(x["targets"] for x in checks),
            sentinels=len(checks),
            sha256=receipt["sha256"],
            archive_match=True,
        )
    old.banks(out, cfg, seal, ctx.rows, ctx.schedule, ctx.bundle)
    need(tree_hash(graph.model.state_dict()) == native, "teacher changed")
    guard("teacher_complete")
    return dict(native_weight_updates=0, banks=banks, original=native, **common.peak())


def cursor(owner, ctx, step):
    bank = owner.binding
    history = [list(bank.window(i)) for i in range(step)]
    common.exact(owner.history, history, "v4 history")
    need(owner.completed_steps == step, "step cursor")
    tr = [list(bank.trailer(i)) for i in range(step)]
    base = [w[:-8] for w in history]
    p = [[(k, n) for k, n in w if k in ctx.p_keys] for w in base]
    d = [[(k, n) for k, n in w if k in ctx.d_keys] for w in base]
    c = sum(n for w in base for k, n in w if k not in ctx.d_keys)
    need(owner.tokens_seen == c, "C excludes D and X")
    state = dict(C=c)
    for field, tag, expected in (
        ("preservation", "P", p),
        ("distillation", "D", d),
        ("binding", "X", tr),
    ):
        common.exact(getattr(owner, field + "_history"), expected, tag + " cursor")
        count = sum(n for w in expected for _, n in w)
        need(count == getattr(owner, field + "_tokens_seen"), tag + " positions")
        state[tag] = count
    return dict(
        counts=state,
        history_sha256=ex.plan_hash(history),
        P=p,
        D=d,
        X=tr,
        steps=step,
        route=bank.route,
    )


def save(owner, ctx, core, args, setup, guard):
    name = NAMES[args.role]
    receipt = old.snapshots.checkpoint(owner, core, args, setup, guard, name)
    ex.write_new(args.output / f"CURSORS_{name}.json", cursor(owner, ctx, owner.completed_steps))
    return receipt


def state_file(args, folder, role):
    name = NAMES[role]
    receipt = ex.read(folder / f"CHECKPOINT_{name}.json")
    path = args.checkpoints / name
    need(
        path.resolve(strict=True) == path
        and path.is_file()
        and path.stat().st_nlink == 1
        and receipt["path"] == name
        and receipt["completed_steps"] == (32 if role in TRAIN else 1)
        and 0 < path.stat().st_size == receipt["bytes"] <= 28 * ex.GIB
        and ex.digest(path) == receipt["sha256"],
        "checkpoint file identity",
    )
    return path, receipt


def restore(graph, config, contract, ctx, core, args, setup, guard, kwargs, original):
    import torch

    from latent_workspace.native_owner import NativeFullUpdateOwner

    folder = args.output.parent / original
    name = NAMES[original]
    path, receipt = state_file(args, folder, original)
    old.snapshots.admit(core, setup, guard, operation="checkpoint_read")
    payload = torch.load(path, map_location="cpu", weights_only=False)
    need(
        payload["format"] == "ltws-native-owner-binding-v4" and payload["run_contract"] == contract,
        "v4 route, source and objective",
    )
    owner = NativeFullUpdateOwner.restore(
        graph,
        payload,
        config=config,
        expected_run_contract=contract,
        expected_state_sha256=receipt["state_sha256"],
        **kwargs,
    )
    del payload
    gc.collect()
    common.exact(audit.fingerprint(owner), ex.read(folder / f"STATE_{name}.json"), "restored state")
    common.exact(
        cursor(owner, ctx, 1), ex.read(folder / f"CURSORS_{name}.json"), "restored histories"
    )
    old.boundary(owner, "restore", args.output / "CACHE_restore.json")
    guard("restore:cache_released")
    ex.write_new(
        args.output / "RESTORE.json", dict(exact=True, checkpoint=receipt, reference=original)
    )
    return owner


def accumulated(owner):
    """Read-only hash at a completed spill, never change the next gradient."""
    from latent_workspace.native_audit import tree_hash

    return tree_hash({s.name: owner.window._buffers[id(s.parameter)] for s in owner.window._specs})


def update(owner, ctx, guard, output, step, *, checking, host_floor=None, group_bytes=0):
    """One actual scheduled v4 step. The only additional forward observer is passive."""
    bank = owner.binding
    need(owner.completed_steps == step - 1, "one contiguous window")
    i = step - 1
    window = bank.window(i)
    meta = ctx.ledger["ledger"][i]
    n = meta["old_rows"]
    need(
        len(window) == n + 8 == meta["rows"]
        and ex.plan_hash(window) == meta["order"]
        and ex.plan_hash(window[:n]) == meta["old_order"],
        "ledger prefix and full order",
    )
    need(tuple(window[n:]) == bank.trailer(i), "X trailer")
    addresses = {}
    for k, _ in bank.trailer(i):
        addresses[k] = bridge._palette_roles(
            ctx.book, bank, i, k, ctx.ids[k], owner.graph.host.head.out_features
        )
    device = next(owner.model.parameters()).device
    guard(f"step{step}:begin")
    owner.begin_window(window)
    receipts, times = [], []
    for j, (k, count) in enumerate(window):
        start = time.monotonic()
        guard(f"step{step}:row{j}:before")
        extra = j >= n
        row = bank.row(i, k) if extra else ctx.lookup[k]
        need(row["key"] == k and row["supervised_tokens"] == count, "frozen batch")
        data = common.batch(row, device)
        rec = (
            bridge._observe_row(owner, k, data, ctx.ids[k], addresses[k])
            if extra
            else owner.accumulate(k, data)
        )
        del data
        old.boundary(owner, "spill", output / f"CACHE_step{step}_row{j}.json")
        before = time.monotonic()
        if checking:
            rec["accumulated_gradient_sha256"] = accumulated(owner)
        after = time.monotonic()
        need(
            rec["tokens"] == count
            and rec["key"] == k
            and (
                rec["ce_denominator"],
                rec["preservation_denominator"],
                rec["distillation_denominator"],
            )
            == (meta["C"], meta["P"], meta["D"])
            and (rec["role"] == "binding") == extra,
            "row role and legacy scales",
        )
        receipts.append(rec)
        ex.write_new(output / f"step{step}_row{j}.json", rec)
        guard(f"step{step}:row{j}:spilled")
        times.append(
            dict(
                key=k,
                role=rec["role"],
                row_seconds=(before - start) + (time.monotonic() - after),
                hash_seconds=after - before,
            )
        )
    t = time.monotonic()
    # The exact same observer replayed offline. A malformed record blocks the update.
    display = meter.window(ctx.groups[i], meta, receipts[n:], bank.route)
    guard(f"step{step}:before_update")
    callback = (
        None
        if host_floor is None
        else host.step_boundary(device, output, step, host_floor, group_bytes=group_bytes)
    )
    result = owner.step(host_boundary=callback)
    if callback is not None:
        need(callback.index == 2, "Both host boundaries")
        host.inspect(output, step, result, host_floor, group_bytes=group_bytes)
    need(
        owner.completed_steps == step
        and any(x["master_changed"] for x in result["changes"])
        and sum(x["native_changed_elements"] for x in result["changes"]) > 0,
        "no visible update",
    )
    record = dict(
        rows=receipts,
        update=result,
        state=audit.fingerprint(owner),
        witness=display,
        cursors=cursor(owner, ctx, step),
    )
    ex.write_new(output / f"step{step}.json", record)
    guard(f"step{step}:complete")
    stats = dict(step=step, rows=times, step_seconds=time.monotonic() - t)
    ex.write_new(output / f"TIMING_{step}.json", stats)
    return record


def learner(core, args, plan, seal):
    """Canary and science use the same first two windows, never a common trained state."""
    from latent_workspace import distillation_objective
    from latent_workspace.native_owner import NativeFullUpdateOwner

    role = args.role
    out = args.output
    arm = role[-1]
    route = plan["arms"][arm]
    checking = role in CHECKS
    replay = role.startswith("replay_")
    reference = "canary_" + arm
    cfg = recipe(plan)
    ctx = inputs(plan, cfg)
    P, D = old.banks(out.parent / "teacher", cfg, seal, ctx.rows, ctx.schedule, ctx.bundle)
    bank = ctx.pair[route]
    objective = bo.objective(
        distillation_objective.objective(
            cfg["coefficients"]["preservation"], P, cfg["coefficients"]["distillation"], D
        ),
        bank,
    )
    graph, config, contract, guard, setup = prepare(core, args, plan, seal, cfg, ctx, objective)
    kwargs = dict(preservation=P, distillation=D, binding=bank)
    if replay:
        owner = restore(graph, config, contract, ctx, core, args, setup, guard, kwargs, reference)
    else:
        owner = NativeFullUpdateOwner(graph, config=config, run_contract=contract, **kwargs)
        initial = audit.fingerprint(owner)
        need(
            initial["completed_steps"] == 0 and initial["native"] == old.original_sha256(cfg),
            "new independent original",
        )
        ex.write_new(out / "INITIAL.json", initial)
        if role != "canary_I":
            common.exact(initial, ex.read(out.parent / "canary_I" / "INITIAL.json"), "same start")
    ex.write_new(out / "EXECUTION.json", old.execution_record(owner, 4))

    def dev(tag):
        old.previous.evaluate_dev(
            graph, ctx.rows, ctx.schedule["development"], guard, out / f"DEV_{tag}.json"
        )
        old.evaluate_distillation(graph, ctx.lookup, ctx.ddev, D, guard, out / f"DDEV_{tag}.json")

    if not checking:
        dev("BASE")
    stop = 2 if checking else 32
    seen = 0
    for step in range(2 if replay else 1, stop + 1):
        print(f"{role}: {route} update {step}/{stop}", flush=True)
        observed = update(
            owner,
            ctx,
            guard,
            out,
            step,
            checking=checking,
            host_floor=plan["resources"]["host_abort_available_gib"] * ex.GIB,
            group_bytes=host.conversion_budget(plan),
        )
        seen += len(observed["rows"])
        if role == "canary_I" and step == 1:
            host.reference(out, plan["recovery"]["reference"])
        if replay:
            common.exact(
                observed, ex.read(out.parent / reference / "step2.json"), "fresh process v4"
            )
        if role == "canary_W" and step == 1:
            peer = ex.read(out.parent / "canary_I" / "step1.json")
            common.exact(observed["rows"][:-8], peer["rows"][:-8], "step-one legacy before X")
        if not checking and step <= 2:
            expected = ex.read(out.parent / reference / f"step{step}.json")
            for row in expected["rows"]:
                row.pop("accumulated_gradient_sha256")
            common.exact(observed, expected, "fresh scientific start matches the canary")
        if step == 1 and checking:
            save(owner, ctx, core, args, setup, guard)
        print(
            f"{role}: complete {step}/{stop}, targets={observed['cursors']['counts']}", flush=True
        )
    totals = cursor(owner, ctx, stop)["counts"]
    if checking:
        state = old.snapshots.payload_sha(owner, core, setup, guard)
        ex.write_new(out / "STEP2_PAYLOAD.json", dict(state_sha256=state))
        if replay:
            need(
                state == ex.read(out.parent / reference / "STEP2_PAYLOAD.json")["state_sha256"],
                "v4 step-two payload identity",
            )
            ex.write_new(out / "REPLAY.json", dict(exact=True, route=route, state_sha256=state))
    else:
        need(
            totals == {key: plan["per_arm"][key] for key in "CPDX"} and seen == 2515,
            "full exposure",
        )
        save(owner, ctx, core, args, setup, guard)
        dev("STEP32")
    guard("completed")
    return dict(
        native_weight_updates=UPDATES[role],
        route=route,
        cut=4,
        counts=totals,
        backward_rows=seen,
        checkpoints=int(not replay),
        exact_replay=replay,
        **common.peak(),
    )
