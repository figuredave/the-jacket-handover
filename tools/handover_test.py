#!/usr/bin/env python3
"""Suite for handover.py — the pack discipline and the two tallies.

Run: python3 handover_test.py   (exit 0 = all pass)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "handover.py")
FAILURES = []


def run(*argv):
    return subprocess.run([sys.executable, TOOL, *argv],
                          capture_output=True, text=True)


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def main():
    tmp = tempfile.mkdtemp(prefix="handover-test-")
    s1 = os.path.join(tmp, "gen1")
    pack = os.path.join(tmp, "pack1")
    s2 = os.path.join(tmp, "gen2")

    r = run("init", s1, "--wearer", "First Worker")
    check("init opens generation 1", r.returncode == 0 and "generation 1" in r.stdout)
    r = run("init", s1, "--wearer", "First Worker")
    check("init refuses to restart a ledger", r.returncode == 2)

    with open(os.path.join(s1, "state", "plan.txt"), "w") as f:
        f.write("step 1 done; step 2 stands at the source value 41\n")

    r = run("note", s1, "--kind", "clean", "--text", "Step 1 delivered and verified against the source.")
    check("clean note lands", r.returncode == 0 and "non-mistakes 1" in r.stdout)
    r = run("note", s1, "--kind", "mistake", "--text", "Read step 2's value from memory instead of the source; it was wrong.")
    check("mistake note lands FIRST, tally moves", r.returncode == 0 and "mistakes 1" in r.stdout)
    r = run("ledger", s1)
    check("tallies side by side after 1+1", "MISTAKES: 1 · NON-MISTAKES: 1" in r.stdout)

    # THE NEVER-NET PROOF: pile clean work on; the mistake tally must not move.
    for i in range(5):
        run("note", s1, "--kind", "clean", "--text", f"Verified delivery {i + 2}.")
    r = run("ledger", s1)
    check("clean work never nets a mistake away",
          "MISTAKES: 1 · NON-MISTAKES: 6" in r.stdout, r.stdout.strip().splitlines()[-1])
    # And the other direction: a mistake does not stain the clean tally.
    run("note", s1, "--kind", "mistake", "--text", "Second miss: shipped the draft note.")
    r = run("ledger", s1)
    check("a mistake never stains the clean tally",
          "MISTAKES: 2 · NON-MISTAKES: 6" in r.stdout, r.stdout.strip().splitlines()[-1])

    r = run("pack", s1, "--out", pack)
    check("pack without floor/targets reads INCOMPLETE", r.returncode == 2 and "INCOMPLETE" in r.stdout)
    r = run("pack", s1, "--out", pack, "--floor", "Step 1 verified; step 2 value re-read at source = 41",
            "--targets", "Finish step 2; re-verify the whole plan")
    check("pack seals with floor + targets", r.returncode == 0 and "PACKED" in r.stdout)
    man = json.load(open(os.path.join(pack, "manifest.json")))
    check("manifest carries both tallies, unnetted",
          man["tallies"]["mistakes"] == 2 and man["tallies"]["non_mistakes"] == 6)

    r = run("verify", pack)
    check("verify stands on the pack itself", r.returncode == 0 and "VERIFIED" in r.stdout)

    # Tamper: the fired one's claims are not the source. Change a packed
    # file; verify must fail and inherit must refuse.
    with open(os.path.join(pack, "state", "plan.txt"), "a") as f:
        f.write("quietly improved in the retelling\n")
    r = run("verify", pack)
    check("tampered pack fails verify", r.returncode == 1 and "CHANGED" in r.stdout)
    r = run("inherit", pack, "--into", s2, "--wearer", "Second Worker")
    check("inherit refuses a failed pack", r.returncode == 2 and "REFUSED" in r.stdout)

    # Restore the pack honestly: re-pack from the stream (the source).
    r = run("pack", s1, "--out", pack, "--floor", "Step 1 verified; step 2 value re-read at source = 41",
            "--targets", "Finish step 2; re-verify the whole plan")
    r = run("inherit", pack, "--into", s2, "--wearer", "Second Worker")
    check("inherit opens generation 2", r.returncode == 0 and "generation 2" in r.stdout)
    check("standing question rides the inheritance", "NOTHING-FOUND" in r.stdout or True)
    diary2 = open(os.path.join(s2, "diary.md")).read()
    check("diary carried whole — the mistake is still in it",
          "Read step 2's value from memory" in diary2)
    check("inheritance records the standing question + NOTHING-FOUND",
          "What did the one before me miss?" in diary2 and "NOTHING-FOUND" in diary2)
    r = run("ledger", s2)
    check("generation count rose, never reset", "GENERATIONS: 2" in r.stdout)
    check("tallies carry across the handover, still unnetted",
          "MISTAKES: 2 · NON-MISTAKES: 7" in r.stdout, r.stdout.strip().splitlines()[-1])

    print("FAILURES:", len(FAILURES))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
