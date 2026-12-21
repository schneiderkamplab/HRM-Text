# Blind dialogue review
Before opening rows 601–1000, freeze the review rule using rows 1–600.
A means usable intact. Lowercase means edit or borderline. Uppercase
means hold for substantive review, including definite errors.
Tags mark language/idiom (l), user wording (p), request fit (m),
continuity or logic (c), ending (e), style (s), follow-up title (t)
and potentially imitable danger (u). A short cue follows each concern.
Read every turn using view.py. Brackets reproduce the exact quotation
answer and braces the literal user hint. Minus brackets remove that
sentence and reproduce the rest. Display uncompressed when uncertain.
Permit open continuations, magic and quiet scenes. Require a payoff
for explicit finish requests. Count optional improvements separately
from serious defects. A single assistant editor made these judgments.

Primary test compares baseline (all 400 already approved) with the
subset having zero rules.py flags AND explicit 31B acceptance using
editor.py on turns one and two. A missing vote always defers.
Report clean fraction, clean retention and major misses per language.
Compare individual checks as secondary diagnostics. No automatic
promotion. Keep manually reviewed families out of the remaining queue.
