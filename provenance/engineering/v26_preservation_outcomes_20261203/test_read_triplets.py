"""Offline stdlib tests. Temporary synthetic roles are not trained-model observations."""

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_triplets as t  # noqa: E402

r = t.r
PRIMARY = "1" * 64


def fixture(root, arm):
    """Wrap the real historical comparator in explicitly synthetic local role receipts."""
    role = f"comparison_{arm}"
    path = root / role
    path.mkdir()
    write = r.stage.ex.write_new
    base = r.stage.pre.BASE["comparison"]
    manifest = "INPUT_MANIFEST.json"
    (path / manifest).write_bytes((base / manifest).read_bytes())
    for name in r.PANELS["comparison"]:
        rows = r.bound.rows((base / name).read_bytes())
        if arm == "B" and name == "free.jsonl":
            rows[0]["text"] = "\n  invented reply\n```python\n\n````\n  \n"
        if arm == "B" and name == "worlds.jsonl":
            which = next(x for x in rows if x["route"] == "latent" and not x["exact_match"])
            which["exact_match"] = True
        with (path / name).open("x") as f:
            for row in reversed(rows):
                f.write(r.stage.ex.canonical(row) + "\n")
    state = r.stage.pre.NATIVE[arm]
    write(path / "WEIGHT_IDENTITY.json", dict(before=state, after=state, equal=True))
    write(
        path / "RESTORE.json",
        dict(
            exact=True,
            arm="arm_" + arm,
            cut=r.stage.pre.CUT[arm],
            checkpoint=dict(completed_steps=32, sha256=r.bound.WEIGHTS[arm]),
        ),
    )
    write(
        path / "PRIMARY_CHAIN.json",
        dict(
            primary_terminal_sha256=PRIMARY,
            primary_source_commit=r.stage.PRIMARY_SOURCE,
            primary_plan_sha256=r.stage.PRIMARY_PLAN,
            primary_seal_sha256=r.stage.PRIMARY_SEAL,
            training_terminal_sha256=r.bound.TRAIN,
            training_raw_terminal_sha256=r.stage.primary.HASHES["raw/FINISHED.json"],
        ),
    )
    write(
        path / "STARTED.json",
        dict(
            role=role,
            seal=dict(source_commit=r.SOURCE),
            plan=r.stage.ex.read(r.ROOT / r.stage.PLAN),
        ),
    )
    write(
        path / "FINISHED.json",
        dict(
            files=r.stage.ex.manifest(path),
            role=role,
            status=r.stage.STATUS[role],
            native_weight_updates=0,
            new_sequences=r.stage.COUNTS[role],
        ),
    )
    return path, r.stage.ex.digest(path / "FINISHED.json")


def extract_blocks(sheet):
    """Recover prompt and answer strings from the finished sheet, not the renderer internals."""
    blocks = []
    active = None
    body = []
    for line in sheet.splitlines(keepends=True):
        if active is not None:
            if line == active:
                blocks.append("".join(body).removesuffix("\n"))
                active, body = None, []
            else:
                body.append(line)
        elif len(line.rstrip("\n")) >= 3 and set(line.rstrip("\n")) == {"`"}:
            active = line
    if active is not None:
        raise AssertionError("Unclosed literal")
    return blocks


class TripletTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        p = Path(temp.name)
        self.a, self.pin_a = fixture(p, "A")
        self.b, self.pin_b = fixture(p, "B")
        self.out = p / "reading"

    def build(self, primary=PRIMARY):
        t.build(self.a, self.b, self.pin_a, self.pin_b, primary, self.out)

    def test_literal_roundtrip_strata_and_exclusive_output(self):
        self.build()
        key = json.loads((self.out / "READING_KEY.json").read_bytes())
        counts = Counter(tuple(x["slots"][s] for s in t.SLOTS) for x in key)
        self.assertEqual((len(counts), set(counts.values())), (6, {4}))
        blocks = extract_blocks((self.out / "READING_SHEET.md").read_text())
        self.assertEqual(len(blocks), 24 * 4)
        inputs = {"original": r.stage.pre.BASE["comparison"], "A": self.a, "B": self.b}
        expected = {
            arm: {(x["id"], x["seed"]): x for x in r.bound.rows((p / "free.jsonl").read_bytes())}
            for arm, p in inputs.items()
        }
        for index, mapping in enumerate(key):
            cell = mapping["id"], mapping["seed"]
            want = [expected["original"][cell]["prompt"]]
            want.extend(expected[mapping["slots"][slot]][cell]["text"] for slot in t.SLOTS)
            self.assertEqual(blocks[index * 4 : index * 4 + 4], want)
        data = json.loads((self.out / "DESCRIPTIVE.json").read_bytes())
        for cat in t.CATEGORIES:
            info = data["ordinary_by_category"][cat]
            self.assertEqual(info["prompt_seed_pairs"], 8)
            for trans in info["stop_transitions"].values():
                self.assertEqual((sum(trans.values()), len(trans)), (8, 4))
        self.assertEqual(data["panels"]["A"]["mmlu_direct"]["net_loss"], 0)
        self.assertEqual(data["panels"]["B"]["world_by_route"]["latent"]["gained"], 1)
        self.assertEqual(data["panels"]["B"]["world_by_route"]["inline"]["gained"], 0)
        with self.assertRaises(FileExistsError):
            self.build()

    def test_open_role_and_mismatched_primary_withhold_every_output(self):
        with self.assertRaisesRegex(ValueError, "same primary"):
            self.build("2" * 64)
        (self.b / "FINISHED.json").unlink()
        with self.assertRaises(FileNotFoundError):
            self.build()
        self.assertFalse(self.out.exists())

    def test_modified_literal_source_fails_closed(self):
        (self.a / "free.jsonl").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Hash mismatch"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_unpaired_and_different_original_are_rejected(self):
        reports = [
            r.report(folder, folder.name, pin, PRIMARY)[1]
            for folder, pin in ((self.a, self.pin_a), (self.b, self.pin_b))
        ]
        fa, fb = [[p for p in pairs if p["panel"] == "free.jsonl"] for pairs in reports]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            t.ordinary(fa, fb[:-1])
        fb[0]["base"]["text"] = "not the same comparator"
        with self.assertRaisesRegex(ValueError, "different original"):
            t.ordinary(fa, fb)


if __name__ == "__main__":
    unittest.main()
