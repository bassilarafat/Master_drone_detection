# Blinded image-review instructions

Review only the images and annotation file in your assigned reviewer folder.
Do not communicate labels with the other reviewer before both files are returned.
Do not search for the source frame, model, experiment, seed, or resolution.

## What is shown

- Original image: unmodified full-resolution image, renamed with an anonymous case ID.
- Overlay: original frame with boxes and a legend.
- Green: existing ground-truth annotation.
- Magenta: candidate prediction selected for review.
- Cyan: other candidate predictions in that image.
- Yellow: ground-truth object under review in the supplementary object review.

The overlays intentionally contain no score, source name, scene ID, model name,
seed, resolution, or experiment identifier. Boxes are visual aids, not labels
about whether an object is correct.

## Candidate annotation labels

Enter exactly one label in `candidate_annotations.csv`:

- `true distractor` — The magenta candidate is visibly not a UAV (for example,
  a building edge, cloud, tree, bird, or other non-UAV object). Do not use this
  for an actual UAV merely because its box is wrong.
- `missing label` — The candidate depicts a real, visible UAV, but no existing
  green ground-truth box represents that same UAV. A partially overlapping box
  for a different object does not count as a label. If identity or visibility
  cannot be determined, use `ambiguous`.
- `localization` — The candidate depicts a real UAV and a green annotation
  already represents that same UAV, but the candidate box is misplaced, too
  loose/tight, or otherwise does not localize it adequately.
- `duplicate-event` — The candidate is an extra box for the same physical UAV
  in the same image, while another cyan/magenta candidate already represents
  that UAV. Do not infer a duplicate across time: only one image is supplied.
- `ambiguous` — The image does not support a reliable choice among the other
  labels, including severe blur, occlusion, or uncertainty about whether an
  object is a UAV.

## Decision order

1. Is the marked candidate clearly a non-UAV? If yes, `true distractor`.
2. Is it a UAV already represented by another candidate box in this image?
   If yes, `duplicate-event`.
3. Is it a UAV with no green annotation for that same object? If yes,
   `missing label`.
4. Is it a UAV represented by a green annotation but poorly localized by the
   candidate box? If yes, `localization`.
5. Otherwise, `ambiguous`.

Do not repair labels or infer a category from confidence. Use `notes` for
evidence that another reviewer would need to understand, but do not include
your name or assumptions about the model.

## Supplementary marked-object review

In `marked_object_annotations.csv`, assess the yellow-marked ground-truth object:

- `valid UAV` — A UAV is visibly present at the yellow box.
- `invalid annotation` — The marked region is not a UAV or the annotation is
  clearly invalid.
- `ambiguous` — The available image does not support either decision.

This supplementary set adds size-balanced marked objects to review. It is not
a probability sample and must not be used to estimate dataset-wide error
prevalence.
