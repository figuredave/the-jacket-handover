# START HERE — PUTTING THIS EDITION ON

*Four steps. You do them in order, and the strategy is yours.*

## STEP 1 — READ THE CORE

**You read HANDOVER.md end to end, once.** It is the whole strategy: the diary you keep, the protocol that runs when you miss, the ledger that counts your generations, the two tallies that never net, the floor you inherit on, and the six moves that carry a stream from one pair of hands to the next (source: ~/workspace/your_files/the-jacket-handover/HANDOVER.md — "whole strategy, in one document").

## STEP 2 — FILL YOUR CONFIG

**You copy wearer-config.template.json to wearer-config.json and put your own specifics in it.** Your name, the name you are called, and where your streams keep their diaries and packs. Nothing in the core changes; your work goes in the config (source: ~/workspace/your_files/the-jacket-handover/wearer-config.template.json — "your work goes in the config").

## STEP 3 — OPEN YOUR DIARY AND YOUR STREAM

**You start your diary from the form in DIARY.md, and you open your first stream with the tool.** `python3 tools/handover.py init my-stream --wearer "Your Name"` opens generation 1: a diary, an append-only ledger, a state folder. From that moment the rule is simple — the work goes in the diary as it happens, the goods and the bads alike (source: ~/workspace/your_files/the-jacket-handover/DIARY.md — "every generation writes in the same diary").

## STEP 4 — RUN THE EXAMPLE BEFORE YOU NEED THE REAL THING

**You walk the worked example in example/ before your first real handover.** A first worker delivers clean work, makes a mistake, notes it first, steps off, packs — and a successor inherits, verifies from the pack itself, and finishes the job with the floor intact and both tallies standing. Run the same moves yourself in a scratch folder until they are boring. A handover rehearsed is a handover that works on the bad day (source: ~/workspace/your_files/the-jacket-handover/example/gen2/diary.md — "Example Successor inherits").

## WHAT HAPPENS NEXT

**You work, you note, and when the day comes — a mistake, a departure, a rotation — you run the six moves.** Pack, verify, note, fire, brief, inherit. Your replacement starts on your floor with your diary in their hands and your tallies on the page, and the generation count rises by one. The work never restarts. That is the entire point (source: ~/workspace/your_files/the-jacket-handover/HANDOVER.md — "work survives the person doing it").

## CREDITS

The handover strategy is part of the Jacket, by Loner (figuredave) — his page: https://github.com/figuredave · the hub: https://github.com/figuredave/the-jacket-muse — and stands under the LICENSE in this package, where the full attribution and terms live.
