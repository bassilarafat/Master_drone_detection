"""Scene-group leakage-injection plan for the 2026-12-15 follow-up study (pure, no model, no Test).

Builds, from Clean_v2 manifest rows, a deterministic plan that:

* splits every Validation scene group with >=2 images into a fixed evaluation part E
  (first ceil(n/2) after a seeded shuffle) and a donor part D (remaining floor(n/2));
  single-image groups go entirely to E;
* orders the donor-capable groups once (seeded) and, for each level p, exposes groups in
  that order until the cumulative donor images reach >= p% of |D| (levels are nested);
* removes the same number of Train images, using one seeded order stratified by
  "contains >=1 Tiny object", so the training set size is constant (removals are nested).

Rows whose ``new_split`` is ``test`` are rejected outright, and every output is checked for
Test hashes. This module never reads images, labels or predictions.
"""
from __future__ import annotations

from collections import defaultdict
import math
import random

LEVELS = (0, 20, 40, 60, 80)
MAX_LEVEL = 80
ROLES = ("train", "E", "D")


def _tiny(row) -> int:
    return int(row["tiny"])


def _check_rows(rows, test_hashes):
    names = [r["new_relative_image"] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate image path in manifest rows")
    for r in rows:
        if r["new_split"] not in ("train", "val"):
            raise ValueError("Only Train/Validation rows may enter the injection plan; Test is locked")
        if r["image_sha256"] in test_hashes:
            raise ValueError("A Train/Validation row shares an image hash with Test")


def build_plan(rows, *, test_hashes, partition_seed, levels=LEVELS):
    """Return (per-image records, per-level summary). ``rows`` must exclude Test."""
    levels = tuple(levels)
    if levels[0] != 0 or list(levels) != sorted(set(levels)) or levels[-1] > MAX_LEVEL:
        raise ValueError(f"Levels must start at 0, increase, and not exceed {MAX_LEVEL}%")
    test_hashes = frozenset(test_hashes)
    _check_rows(rows, test_hashes)
    rng = random.Random(partition_seed)

    train = sorted((r for r in rows if r["new_split"] == "train"), key=lambda r: r["new_relative_image"])
    val = sorted((r for r in rows if r["new_split"] == "val"), key=lambda r: r["new_relative_image"])
    groups = defaultdict(list)
    for r in val:
        groups[r["scene_group_id"]].append(r)

    role, group_rank = {}, {}
    for r in train:
        role[r["new_relative_image"]] = "train"
    donor_groups = []
    for gid in sorted(groups):
        members = list(groups[gid])
        rng.shuffle(members)
        keep = math.ceil(len(members) / 2) if len(members) >= 2 else 1
        for r in members[:keep]:
            role[r["new_relative_image"]] = "E"
        if members[keep:]:
            donor_groups.append(gid)
        for r in members[keep:]:
            role[r["new_relative_image"]] = "D"

    # Exact duplicates of an evaluation frame never enter training.
    e_hashes = {r["image_sha256"] for r in val if role[r["new_relative_image"]] == "E"}
    excluded = []
    for r in val:
        if role[r["new_relative_image"]] == "D" and r["image_sha256"] in e_hashes:
            role[r["new_relative_image"]] = "D_excluded_exact_duplicate"
            excluded.append(r["new_relative_image"])

    order = sorted(donor_groups)
    rng.shuffle(order)
    for i, gid in enumerate(order):
        group_rank[gid] = i
    donors_by_group = {gid: sorted(r["new_relative_image"] for r in groups[gid]
                                   if role[r["new_relative_image"]] == "D") for gid in order}
    total_donors = sum(len(v) for v in donors_by_group.values())

    # Nested, stratified Train removal order.
    tiny = [r["new_relative_image"] for r in train if _tiny(r) > 0]
    plain = [r["new_relative_image"] for r in train if _tiny(r) == 0]
    rng.shuffle(tiny)
    rng.shuffle(plain)
    tiny_share = len(tiny) / len(train) if train else 0.0

    donor_level, removed_level, summary = {}, {}, []
    for p in levels:
        exposed, cumulative = [], 0
        target = math.ceil(p / 100 * total_donors)
        for gid in order:
            if cumulative >= target:
                break
            exposed.append(gid)
            cumulative += len(donors_by_group[gid])
        k = cumulative
        n_tiny = round(k * tiny_share)
        removed = tiny[:n_tiny] + plain[:k - n_tiny]
        if n_tiny > len(tiny) or k - n_tiny > len(plain):
            raise ValueError("Not enough Train images to keep the training size constant")
        for gid in exposed:
            for name in donors_by_group[gid]:
                donor_level.setdefault(name, p)
        for name in removed:
            removed_level.setdefault(name, p)
        summary.append(dict(level=p, exposed_groups=len(exposed), donor_images=k,
                            removed_train_images=len(removed),
                            training_images=len(train) - len(removed) + k,
                            exposed_group_ids=sorted(exposed)))

    records = []
    for r in train + val:
        name = r["new_relative_image"]
        records.append(dict(new_relative_image=name, image_sha256=r["image_sha256"],
                            scene_group_id=r["scene_group_id"], new_split=r["new_split"],
                            role=role[name], objects=int(r["objects"]), tiny=_tiny(r),
                            donor_group_rank=group_rank.get(r["scene_group_id"], "") if r["new_split"] == "val" else "",
                            donor_from_level=donor_level.get(name, ""),
                            removed_from_level=removed_level.get(name, "")))
    meta = dict(partition_seed=partition_seed, levels=list(levels), train_images=len(train),
                validation_images=len(val), validation_groups=len(groups),
                donor_capable_groups=len(order), donor_pool_images=total_donors,
                evaluation_images=sum(1 for v in role.values() if v == "E"),
                excluded_exact_duplicate_donors=excluded, train_tiny_share=tiny_share,
                levels_summary=summary, test_rows_read=0)
    verify_plan(records, meta, test_hashes=test_hashes)
    return records, meta


def level_lists(records, level):
    """Relative Train list and evaluation (E) list for one level."""
    if level not in LEVELS:
        raise ValueError("Unknown injection level")
    train = [r["new_relative_image"] for r in records
             if (r["role"] == "train" and not (r["removed_from_level"] != "" and int(r["removed_from_level"]) <= level))
             or (r["role"] == "D" and r["donor_from_level"] != "" and int(r["donor_from_level"]) <= level)]
    evaluation = [r["new_relative_image"] for r in records if r["role"] == "E"]
    validation = [r["new_relative_image"] for r in records if r["new_split"] == "val"]
    return sorted(train), sorted(evaluation), sorted(validation)


def exposed_groups(records, level):
    return sorted({r["scene_group_id"] for r in records
                   if r["role"] == "D" and r["donor_from_level"] != "" and int(r["donor_from_level"]) <= level})


def verify_plan(records, meta, *, test_hashes):
    """Invariants fixed by the protocol; raises on any violation."""
    test_hashes = frozenset(test_hashes)
    if any(r["new_split"] not in ("train", "val") or r["image_sha256"] in test_hashes for r in records):
        raise ValueError("Test image present in the injection plan")
    if any(r["role"] == "E" and (r["donor_from_level"] != "" or r["removed_from_level"] != "") for r in records):
        raise ValueError("An evaluation image would enter training")
    n_train = meta["train_images"]
    previous_train, previous_exposed = set(), set()
    e_ref = None
    e_groups = {r["scene_group_id"] for r in records if r["role"] == "E"}
    val_groups = {r["scene_group_id"] for r in records if r["new_split"] == "val"}
    if e_groups != val_groups:
        raise ValueError("Every Validation scene group must keep at least one evaluation image")
    for p in meta["levels"]:
        train, evaluation, _ = level_lists(records, p)
        if len(train) != n_train:
            raise ValueError(f"Training size changes at level {p}")
        if set(train) & set(evaluation):
            raise ValueError("Evaluation image in training list")
        if e_ref is None:
            e_ref = evaluation
        elif evaluation != e_ref:
            raise ValueError("Evaluation set E must be identical at every level")
        donors = {x for x in train if x.startswith("images/val/")}
        exposed = set(exposed_groups(records, p))
        if p > 0 and not (previous_exposed <= exposed):
            raise ValueError("Exposed groups are not nested")
        kept_train = {x for x in train if not x.startswith("images/val/")}
        if p > 0 and not (kept_train <= previous_train):
            raise ValueError("Train removals are not nested")
        if p == 0 and donors:
            raise ValueError("Level 0 must contain no donor images")
        previous_train, previous_exposed = kept_train, exposed
    return True
