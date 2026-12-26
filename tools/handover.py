#!/usr/bin/env python3
"""HANDOVER — the handover discipline, as a tool. NEW.

Implements the pack discipline of the Handover edition, generically,
for any work stream where mistakes happen and the work must survive
the one who made them:

  init     start a stream: a diary, an append-only generation
           ledger (generation 1), and a state folder.
  note     append a diary entry in the protocol's form. A MISTAKE
           note is written FIRST, before work continues — the tool
           stamps it with the generation that made it and chains it
           by hash to the entry before it, so the record cannot be
           quietly rewritten.
  pack     gather the diary, the ledger, and the state into one
           pack folder with a manifest: every file's sha256, the
           generation, the floor statement, and the targets. A pack
           whose manifest carries no floor or no targets reads
           INCOMPLETE — the tool refuses to seal it.
  verify   re-check a pack against its manifest, file by file,
           from the pack itself — never from anyone's claims about
           it. VERIFIED only when every hash stands.
  inherit  take a pack as your floor: verify first (a failed pack
           is refused), then open the next generation — the ledger
           count rises by one, the diary carries over whole, and
           the inheritance entry records the floor you stand on and
           the standing question: what did the one before me miss?
           Its answer defaults to NOTHING-FOUND, logged, and stays
           open — it retries next cycle, it never closes the door.
  ledger   read the generation count. Append-only; never reset.

THE TWO TALLIES (a ledger law): mistakes and non-mistakes are
separate tallies, always side by side, NEVER netted into one
score. The mistake tally counts every miss as it lands. The
non-mistake tally counts the clean work: verified deliveries,
checks passed, handovers that held their floor. Neither cancels
the other — a hundred clean runs do not erase one mistake from
its tally, and one mistake does not stain the clean tally. A
netted score hides both signals: you cannot see whether the
misses are clustering or the clean work is real. Every note of
kind "mistake" moves the mistake tally; every note of kind
"clean", and every inheritance that verifies its pack, moves the
non-mistake tally. Each tally entry is append-only and classed
as it lands.

The tool is the wearer's own. It knows nothing about any other
system: a stream is a folder, a diary is a file, a generation is a
count. Standard library only.

Usage:
  handover.py init    <stream-dir> --wearer NAME
  handover.py note    <stream-dir> --kind work|mistake|finding --text TEXT
  handover.py pack    <stream-dir> --out <pack-dir> --floor TEXT --targets TEXT
  handover.py verify  <pack-dir>
  handover.py inherit <pack-dir> --into <stream-dir> --wearer NAME [--missed TEXT]
  handover.py ledger  <stream-dir>
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

DIARY = "diary.md"
LEDGER = "ledger.jsonl"
STATE = "state"
MANIFEST = "manifest.json"
KINDS = ("work", "mistake", "finding", "clean")
STANDING_QUESTION = "What did the one before me miss?"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _ledger_rows(stream):
    path = os.path.join(stream, LEDGER)
    if not os.path.exists(path):
        return []
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _generation(stream):
    rows = [r for r in _ledger_rows(stream) if "generation" in r]
    return rows[-1]["generation"] if rows else 0


def _tallies(stream):
    """The two tallies, read separately. Never netted — there is
    no code path in this tool that subtracts one from the other."""
    mistakes = non_mistakes = 0
    for r in _ledger_rows(stream):
        if r.get("event") == "tally":
            if r.get("tally") == "mistake":
                mistakes += 1
            elif r.get("tally") == "clean":
                non_mistakes += 1
    return mistakes, non_mistakes


def _append_tally(stream, which, why):
    _append_ledger(stream, {"event": "tally", "tally": which,
                            "why": why, "at": _now()})


def _append_ledger(stream, row):
    with open(os.path.join(stream, LEDGER), "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")


def _diary_entries(stream):
    """Entry hashes chain over the diary's NOTE blocks."""
    path = os.path.join(stream, DIARY)
    if not os.path.exists(path):
        return []
    text = open(path).read()
    return [b for b in text.split("\n<!-- NOTE ") if b.strip()]


def cmd_init(args):
    stream = args.stream
    if os.path.exists(os.path.join(stream, LEDGER)):
        print(f"REFUSED: {stream} already holds a stream — a ledger is never restarted")
        return 2
    os.makedirs(os.path.join(stream, STATE), exist_ok=True)
    with open(os.path.join(stream, DIARY), "w") as f:
        f.write(f"# DIARY — {args.wearer}\n\n"
                f"Kept as the work happens. The goods and the bads. "
                f"Never trimmed, never rewritten.\n")
    _append_ledger(stream, {"generation": 1, "event": "init",
                            "wearer": args.wearer, "at": _now()})
    print(f"STREAM OPEN: {stream} — generation 1, wearer {args.wearer}")
    return 0


def cmd_note(args):
    stream = args.stream
    if not os.path.exists(os.path.join(stream, LEDGER)):
        print(f"NOT-RUN: no stream at {stream} — init first")
        return 2
    if args.kind not in KINDS:
        print(f"REFUSED: kind must be one of {', '.join(KINDS)}")
        return 2
    gen = _generation(stream)
    prev = _diary_entries(stream)
    prev_hash = hashlib.sha256(prev[-1].encode()).hexdigest() if prev else "GENESIS"
    stamp = _now()
    block = (f"\n<!-- NOTE gen={gen} kind={args.kind} at={stamp} prev={prev_hash} -->\n"
             f"## {stamp} — generation {gen} — {args.kind}\n\n{args.text}\n")
    with open(os.path.join(stream, DIARY), "a") as f:
        f.write(block)
    if args.kind == "mistake":
        _append_tally(stream, "mistake", args.text[:80])
    elif args.kind == "clean":
        _append_tally(stream, "clean", args.text[:80])
    m, n = _tallies(stream)
    print(f"NOTED: generation {gen} — {args.kind} — chained at {stamp}")
    print(f"TALLIES: mistakes {m} · non-mistakes {n} — separate, never netted")
    if args.kind == "mistake":
        print("The note stands BEFORE the work continues. That is the protocol.")
    return 0


def cmd_pack(args):
    stream = args.stream
    if not os.path.exists(os.path.join(stream, LEDGER)):
        print(f"NOT-RUN: no stream at {stream} — init first")
        return 2
    if not args.floor or not args.targets:
        print("INCOMPLETE: a pack without floors and targets reads INCOMPLETE — "
              "state the floor (the verified state the inheritor stands on) "
              "and the targets before sealing.")
        return 2
    out = args.out
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    files = {}
    for name in (DIARY, LEDGER):
        src = os.path.join(stream, name)
        shutil.copy2(src, os.path.join(out, name))
        files[name] = _sha(src)
    state_src = os.path.join(stream, STATE)
    if os.path.isdir(state_src):
        for root, _dirs, names in os.walk(state_src):
            for n in sorted(names):
                rel = os.path.relpath(os.path.join(root, n), stream)
                dst = os.path.join(out, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(root, n), dst)
                files[rel.replace(os.sep, "/")] = _sha(os.path.join(root, n))
    m, n = _tallies(stream)
    manifest = {"format": "jacket-handover-pack/1",
                "generation": _generation(stream),
                "tallies": {"mistakes": m, "non_mistakes": n,
                            "note": "separate tallies, never netted"},
                "packed_at": _now(),
                "floor": args.floor, "targets": args.targets,
                "standing_question": STANDING_QUESTION,
                "files": files}
    with open(os.path.join(out, MANIFEST), "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
    print(f"PACKED: generation {manifest['generation']} — {len(files)} files "
          f"under manifest in {out}")
    return 0


def cmd_verify(args):
    pack = args.pack
    mpath = os.path.join(pack, MANIFEST)
    if not os.path.exists(mpath):
        print(f"NOT-RUN: no manifest at {pack} — not a pack")
        return 2
    manifest = json.load(open(mpath))
    bad = []
    for rel, want in sorted(manifest["files"].items()):
        p = os.path.join(pack, rel)
        if not os.path.exists(p):
            bad.append(f"MISSING: {rel}")
        elif _sha(p) != want:
            bad.append(f"CHANGED: {rel} — the pack does not match its manifest")
    for b in bad:
        print("FAIL:", b)
    if bad:
        print(f"VERIFY: FAILED — {len(bad)} of {len(manifest['files'])} files do not stand")
        return 1
    print(f"VERIFY: VERIFIED — all {len(manifest['files'])} files stand as packed "
          f"(generation {manifest['generation']})")
    return 0


def cmd_inherit(args):
    pack = args.pack
    rc = cmd_verify(args)
    if rc != 0:
        print("REFUSED: a pack that does not verify is not a floor. Nothing inherited.")
        return 2
    manifest = json.load(open(os.path.join(pack, MANIFEST)))
    stream = args.into
    if os.path.exists(os.path.join(stream, LEDGER)):
        print(f"REFUSED: {stream} already holds a stream — inherit into a fresh folder")
        return 2
    os.makedirs(os.path.join(stream, STATE), exist_ok=True)
    for name in (DIARY,):
        shutil.copy2(os.path.join(pack, name), os.path.join(stream, name))
    # The ledger itself carries over: the new stream's ledger opens
    # with the pack's rows, so the generation count and both tallies
    # stand continuous — inherited, never restarted.
    with open(os.path.join(pack, LEDGER)) as f:
        prior = f.read()
    with open(os.path.join(stream, LEDGER), "w") as f:
        f.write(prior)
    state_src = os.path.join(pack, STATE)
    if os.path.isdir(state_src):
        shutil.copytree(state_src, os.path.join(stream, STATE), dirs_exist_ok=True)
    gen = manifest["generation"] + 1
    _append_tally(stream, "clean",
                  "handover held its floor — pack verified at inherit")
    missed = args.missed if args.missed else "NOTHING-FOUND"
    _append_ledger(stream, {"generation": gen, "event": "inherit",
                            "wearer": args.wearer, "at": _now(),
                            "from_generation": manifest["generation"],
                            "floor": manifest["floor"],
                            "standing_question": STANDING_QUESTION,
                            "missed": missed})
    with open(os.path.join(stream, DIARY), "a") as f:
        f.write(f"\n<!-- INHERIT gen={gen} at={_now()} -->\n"
                f"## Generation {gen} — {args.wearer} inherits\n\n"
                f"Floor stood on: {manifest['floor']}\n\n"
                f"{STANDING_QUESTION} First read: {missed}"
                f"{' — logged, and it stays open: it retries next cycle.' if missed == 'NOTHING-FOUND' else ''}\n")
    print(f"INHERITED: generation {gen} — floor verified from the pack itself, "
          f"diary carried whole, ledger at {gen}")
    return 0


def cmd_ledger(args):
    rows = _ledger_rows(args.stream)
    if not rows:
        print(f"NOT-RUN: no ledger at {args.stream}")
        return 2
    for r in rows:
        if "generation" in r:
            print(f"generation {r['generation']} — {r['event']} — {r.get('wearer', '')} — {r['at']}")
    m, n = _tallies(args.stream)
    print(f"GENERATIONS: {_generation(args.stream)} — the count is never reset")
    print(f"MISTAKES: {m} · NON-MISTAKES: {n} — two tallies, side by side, never netted")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="handover.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("init"); q.add_argument("stream"); q.add_argument("--wearer", required=True); q.set_defaults(fn=cmd_init)
    q = sub.add_parser("note"); q.add_argument("stream"); q.add_argument("--kind", required=True); q.add_argument("--text", required=True); q.set_defaults(fn=cmd_note)
    q = sub.add_parser("pack"); q.add_argument("stream"); q.add_argument("--out", required=True); q.add_argument("--floor", default=""); q.add_argument("--targets", default=""); q.set_defaults(fn=cmd_pack)
    q = sub.add_parser("verify"); q.add_argument("pack"); q.set_defaults(fn=cmd_verify)
    q = sub.add_parser("inherit"); q.add_argument("pack"); q.add_argument("--into", required=True); q.add_argument("--wearer", required=True); q.add_argument("--missed", default=""); q.set_defaults(fn=cmd_inherit)
    q = sub.add_parser("ledger"); q.add_argument("stream"); q.set_defaults(fn=cmd_ledger)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
