"""Check whether explicit missing-information phrasing and distractor overlap coexist."""

import argparse
import hashlib
import json
from collections import Counter

from copy_audit import HERE, body, grams, need, original, panels

TOKENIZER_BLOB = "8d7d23136b474a3df1182ed829db19984e295ee7"
TOKENIZER_HASH = "e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49"


def audit(arm):
    from tokenizers import Tokenizer

    ref, items, prefix, eos, cut, a, b = panels(arm)
    path = HERE / TOKENIZER_BLOB
    need(
        hashlib.sha256(path.read_bytes()).hexdigest() == TOKENIZER_HASH,
        "original decode-only tokenizer",
    )
    tok = Tokenizer.from_file(str(path))
    counts = {m: Counter() for m in ("base", "trained")}
    examples = {}
    for i in items:
        q = i["prompts"]["latent"]
        partner = items[i["wrong"]]
        source = partner["memory_ids"][len(prefix) :]
        allowed = (
            set(grams(source, 8)) - set(grams(q, 8)) - set(grams(i["memory_ids"][len(prefix) :], 8))
        )
        pair = [t[i["id"], "wrong"] for t in (a, b)]
        salt = ("v26-closed-passage-cue-copy-audit-v1:" + i["id"]).encode()
        rank = hashlib.sha256(salt).hexdigest()
        for model, r in zip(("base", "trained"), pair, strict=True):
            need(
                tok.decode(r["token_ids"], skip_special_tokens=True) == r["text"],
                "literal tokenizer replay",
            )
            seq = body(r, eos)
            hit = next((g for g in grams(seq, 8) if g in allowed), None)
            cue = bool(original.CUE.search(r["answer"]))
            key = ("cue" if cue else "no_cue") + ("_match" if hit is not None else "_no_match")
            counts[model][key] += 1
            if model != "trained" or hit is None:
                continue
            if key in examples and examples[key]["rank"] <= rank:
                continue
            excerpt = tok.decode(list(hit), skip_special_tokens=True)
            examples[key] = dict(
                rank=rank,
                id=i["id"],
                source_article=i["group"],
                other_article=partner["group"],
                reference=i["golds"],
                question_prompt=tok.decode(q, skip_special_tokens=True),
                base_text=pair[0]["text"],
                trained_text=pair[1]["text"],
                matched_token_ids=list(hit),
                decoded_match=excerpt,
                other_passage_offset=next(j for j, g in enumerate(grams(source, 8)) if g == hit),
            )
    keys = ("cue_match", "cue_no_match", "no_cue_match", "no_cue_no_match")
    out = {m: {k: c[k] for k in keys} for m, c in counts.items()}
    need(all(sum(c.values()) == 1000 for c in out.values()), "all wrong-passage questions")
    return dict(
        scope="post-hoc literal overlap and lexical cue; not semantic abstention",
        cut=cut,
        n=1000,
        trained_sha256=ref["trained_uncompressed_sha256"],
        tokenizer_sha256=TOKENIZER_HASH,
        wrong_paired_counts=out,
        examples=examples,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arm", choices=("A", "B"))
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    out = (
        json.dumps(audit(args.arm), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode()
    path = HERE / f"CUE_OVERLAP_{args.arm}.json"
    if args.record:
        original.keep(path, out)
    need(path.read_bytes() == out, "cue result replay")
    print(path.name, hashlib.sha256(out).hexdigest())
