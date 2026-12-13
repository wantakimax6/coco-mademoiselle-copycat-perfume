#!/usr/bin/env python3
"""Orange Peel Over Silk: a DIY perfume inspired by Coco Mademoiselle.

Built only from the fragrance's public notes. The idea that makes this
blend its own is the order of work: the base goes into the bottle first
so it anchors, the floral heart is rolled in second, and the citrus top
goes in last so it stays bright. One overnight rest, no long maceration.

Writes the recipe to $MAKEFUN_OUTPUT_DIR/entry.txt when the grader sets
that variable, otherwise to /output/entry.txt. Standard library only;
run from any working directory:

    python3 main.py
"""

import os
import re
import sys
from pathlib import Path

ENTRY = """Orange Peel Over Silk — inspired-by, not the original (10 ml spray)
You need: 10 ml spray bottle, dropper, 8 ml perfumer's alcohol (or 95% vodka).
1. Base first, so it lasts: 4 drops white musk fragrance oil, 3 vanilla, 2 patchouli, 1 vetiver. Roll the bottle between your palms.
2. Heart: 5 drops May rose, 4 jasmine, 3 lychee fragrance oil. Roll again for the soft floral middle.
3. Top last, so it sparkles: 6 drops Sicilian orange and 5 bergamot essential oil.
4. Fill with the alcohol, cap, shake 20 seconds. Rest overnight in a dark cupboard; shake before the first spray.
Spray once on the wrist, not clothes. Patch-test first; keep away from flame. First sniff: bright orange-bergamot; then rose, jasmine and lychee; by evening, warm vanilla-musk over earthy patchouli and vetiver."""

# Drops per material, grouped the way the recipe builds them. The text
# and this table are two copies of one formula, so they are cross-checked
# against each other before anything is written.
BASE_DROPS = {"white musk": 4, "vanilla": 3, "patchouli": 2, "vetiver": 1}
HEART_DROPS = {"may rose": 5, "jasmine": 4, "lychee": 3}
TOP_DROPS = {"sicilian orange": 6, "bergamot": 5}
ALCOHOL_ML = 8
BOTTLE_ML = 10

# Every public note named in the brief, top to base.
REQUIRED_NOTES = (
    "sicilian orange",
    "bergamot",
    "may rose",
    "jasmine",
    "lychee",
    "patchouli",
    "vetiver",
    "vanilla",
    "white musk",
)


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_recipe(text: str) -> None:
    """Gate checks (1-800 chars, not blank) plus formula consistency."""
    if not text.strip():
        fail("entry must not be blank")
    if not 1 <= len(text) <= 800:
        fail(f"entry must be 1 to 800 characters, got {len(text)}")
    # The grader reads the file as-is, so stray padding is a real defect:
    # no leading/trailing whitespace (hence no trailing newline), no tabs,
    # and no doubled spaces that would betray a careless text edit.
    if text != text.strip():
        fail("entry must not start or end with whitespace")
    if "\t" in text or "  " in text:
        fail("entry must not contain tabs or double spaces")
    lowered = text.lower()
    for note in REQUIRED_NOTES:
        if note not in lowered:
            fail(f"recipe is missing the public note {note!r}")

    # The three layer tables must partition the required notes exactly:
    # no note in two layers, none dropped, none invented.
    layered = [name for table in (BASE_DROPS, HEART_DROPS, TOP_DROPS) for name in table]
    if len(layered) != len(set(layered)):
        fail("a note appears in more than one layer table")
    if set(layered) != set(REQUIRED_NOTES):
        fail(f"layer tables do not cover exactly the required notes: {sorted(layered)}")
    for table in (BASE_DROPS, HEART_DROPS, TOP_DROPS):
        for name, drops in table.items():
            if isinstance(drops, bool) or not isinstance(drops, int) or not 1 <= drops <= 10:
                fail(f"drop count for {name!r} must be a whole number from 1 to 10, got {drops!r}")

    # The recipe's own idea is its build order, so the first mention of
    # each note in the prose must run base, then heart, then top; if an
    # edit ever reorders the steps, this catches the contradiction.
    build_order = (
        list(BASE_DROPS) + list(HEART_DROPS) + list(TOP_DROPS)
    )
    first_mentions = [lowered.index(name) for name in build_order]
    if first_mentions != sorted(first_mentions):
        fail("notes are not introduced in base, heart, top build order")

    # Layer sizes: the heart is the largest layer, then the sparkling
    # top, then the anchoring base -- that balance is the whole design.
    base, heart, top = sum(BASE_DROPS.values()), sum(HEART_DROPS.values()), sum(TOP_DROPS.values())
    if (base, heart, top) != (10, 12, 11):
        fail(f"layer drops changed: base={base} heart={heart} top={top}")
    total_drops = base + heart + top
    if total_drops != 33:
        fail(f"total drops must be 33, got {total_drops}")
    # Roughly 20 drops per ml, so 33 drops is about 1.65 ml of oils;
    # with 8 ml of alcohol the 10 ml bottle is sensibly, not over, full.
    oil_ml = total_drops / 20
    if not (oil_ml + ALCOHOL_ML <= BOTTLE_ML):
        fail("oils plus alcohol would overflow the bottle")
    # Strength sanity: oils as a share of the finished spray should sit
    # in the usual eau de parfum band, neither a whisper nor neat oil.
    concentration = oil_ml / (oil_ml + ALCOHOL_ML)
    if not 0.10 <= concentration <= 0.25:
        fail(f"oil concentration {concentration:.1%} is outside the 10-25% spray band")
    if not 0 < ALCOHOL_ML < BOTTLE_ML:
        fail("alcohol volume must be positive and smaller than the bottle")

    # Each count in the prose must match the table exactly once, written
    # either as "<n> drops <name>" or "<n> <name>" for the shorthand
    # items. A second, different count for the same note would make the
    # recipe ambiguous even if the right one were also present.
    for table in (BASE_DROPS, HEART_DROPS, TOP_DROPS):
        for name, drops in table.items():
            pattern = rf"\b{drops}\s+(?:drops?\s+)?{re.escape(name)}\b"
            if len(re.findall(pattern, lowered)) != 1:
                fail(f"text must state {drops} drops for {name!r} exactly once")
            any_count = rf"\b\d+\s+(?:drops?\s+)?{re.escape(name)}\b"
            if len(re.findall(any_count, lowered)) != 1:
                fail(f"text states more than one drop count for {name!r}")
    if f"{ALCOHOL_ML} ml perfumer's alcohol" not in lowered:
        fail("text does not state the alcohol volume")
    if f"{BOTTLE_ML} ml spray bottle" not in lowered:
        fail("text does not state the spray bottle size")
    if "rest overnight" not in lowered:
        fail("text lost its overnight rest (no long maceration)")

    # Structure: title, supplies, four numbered steps in order, then the
    # wearing notes. A dropped or renumbered step breaks the method.
    lines = text.splitlines()
    if len(lines) != 7:
        fail(f"entry must have 7 lines (title, supplies, 4 steps, notes), got {len(lines)}")
    for step, line in enumerate(lines[2:6], start=1):
        if not line.startswith(f"{step}. "):
            fail(f"step line {step} does not start with '{step}. '")

    # Honesty and safety wording is part of the recipe, not decoration:
    # it must stay clearly inspired-by, and keep its patch-test and
    # flammability warnings whatever else gets edited.
    for phrase in (
        "inspired-by, not the original",
        "patch-test first",
        "keep away from flame",
        "shake 20 seconds",
    ):
        if phrase not in lowered:
            fail(f"text lost required wording {phrase!r}")


def main() -> None:
    validate_recipe(ENTRY)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip() or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.txt"
    out_path.write_text(ENTRY, encoding="utf-8")

    # Read back raw bytes: a truncated write, stray trailing newline or
    # non-UTF-8 byte must fail here, not at grading time.
    raw = out_path.read_bytes()
    if raw != ENTRY.encode("utf-8"):
        fail(f"entry.txt on disk differs from the validated recipe ({len(raw)} bytes)")
    if raw.decode("utf-8") != ENTRY:
        fail("entry.txt on disk does not decode back to the recipe")
    print(f"wrote {out_path} ({len(ENTRY)} characters)")


if __name__ == "__main__":
    main()
