from typing import Optional

import pandas as pd
import numpy as np
from fastdtw import fastdtw

from models.sign_model import SignModel


# Relative weight of each component in the combined distance.
# Hand shape tells us *what* gesture is being made; trajectory tells us
# *where* and *how* it moves (what lets us tell apart e.g. a horizontal wave
# near the face from a vertical wave near the head, even if the handshape
# - an open palm - is identical in both).
HAND_SHAPE_WEIGHT = 1.0
TRAJECTORY_WEIGHT = 1.0

# A correct repetition of a sign is, on average, this many times closer to the
# other correct repetitions than to the boundary of "not the sign anymore".
# Used to turn a raw DTW distance into a 0-100% grade (see distance_to_score).
DEFAULT_TOLERANCE = 2.5


def dtw_distances(recorded_sign: SignModel, reference_signs: pd.DataFrame) -> pd.DataFrame:
    """
    Use DTW to compute similarity between the recorded sign & the reference signs

    :param recorded_sign: a SignModel object containing the data gathered during record
    :param reference_signs: pd.DataFrame
                            columns : name, dtype: str
                                      sign_model, dtype: SignModel
                                      distance, dtype: float64
    :return: Return a sign dictionary sorted by the distances from the recorded sign
    """
    for idx, row in reference_signs.iterrows():
        _, ref_sign_model, _ = row

        # If the reference sign has the same number of hands compute the distance
        if (recorded_sign.has_left_hand == ref_sign_model.has_left_hand) and (
            recorded_sign.has_right_hand == ref_sign_model.has_right_hand
        ):
            distance = sign_distance(recorded_sign, ref_sign_model)
        # If not, distance equals infinity
        else:
            distance = np.inf

        # NB: row["distance"] = ... would silently do nothing here, since
        # iterrows() yields copies of each row rather than views into the
        # DataFrame. .at[] is required to persist the value.
        reference_signs.at[idx, "distance"] = distance

    return reference_signs.sort_values(by=["distance"])


def sign_distance(sign_a: SignModel, sign_b: SignModel) -> float:
    """
    Combined DTW distance between two signs: for every hand present in both,
    adds up how different their *shape* sequences are and how different their
    *trajectory* sequences are.

    Each sub-distance is normalized into an "average per-frame, per-dimension"
    distance — divided by both the sequence length AND sqrt(nb_dimensions).
    Without the dimensionality term, the 441-dimensional hand-shape distance
    would always dwarf the 3-dimensional trajectory distance and the latter
    would have no real influence on the sum, no matter its weight.

    :param sign_a, sign_b: SignModel objects with the same hands present
    :return: a single non-negative float; lower means more similar
    """
    distance = 0.0
    for hand, has_hand in (("lh", sign_a.has_left_hand), ("rh", sign_a.has_right_hand)):
        if not has_hand:
            continue
        shape_a, shape_b = getattr(sign_a, f"{hand}_embedding"), getattr(sign_b, f"{hand}_embedding")
        traj_a, traj_b = getattr(sign_a, f"{hand}_trajectory"), getattr(sign_b, f"{hand}_trajectory")

        shape_distance = _normalized_dtw_distance(shape_a, shape_b)
        trajectory_distance = _normalized_dtw_distance(traj_a, traj_b)

        distance += HAND_SHAPE_WEIGHT * shape_distance + TRAJECTORY_WEIGHT * trajectory_distance

    return distance


def _normalized_dtw_distance(sequence_a, sequence_b) -> float:
    """Average per-frame, per-dimension DTW distance between two sequences."""
    raw_distance = fastdtw(sequence_a, sequence_b)[0]
    nb_frames = max(len(sequence_a), 1)
    nb_dimensions = len(sequence_a[0]) if sequence_a else 1
    return raw_distance / (nb_frames * np.sqrt(nb_dimensions))


def calibrate_reference_baselines(reference_signs: pd.DataFrame) -> dict:
    """
    Estimates, for every sign in the dataset, the DTW distance you'd expect
    between two *correct* executions of it — by comparing each of its
    reference videos against the others. This baseline is the "perfect score"
    reference point used by distance_to_score: a recording whose distance to
    the sign is close to this baseline looks about as different as two correct
    attempts naturally are, while one far beyond it doesn't look like the sign
    at all.

    Signs with fewer than two reference videos can't be calibrated this way
    (there is nothing to compare them with) and are mapped to None — record
    more reference repetitions of those signs to enable scoring for them.

    :param reference_signs: pd.DataFrame as returned by load_reference_signs
    :return: dict mapping sign name -> baseline distance (float) or None
    """
    baselines = {}
    for sign_name, group in reference_signs.groupby("name"):
        models = group["sign_model"].tolist()
        pairwise_distances = [
            sign_distance(models[i], models[j])
            for i in range(len(models))
            for j in range(i + 1, len(models))
            if models[i].has_left_hand == models[j].has_left_hand
            and models[i].has_right_hand == models[j].has_right_hand
        ]
        baselines[sign_name] = float(np.mean(pairwise_distances)) if pairwise_distances else None
    return baselines


def distance_to_score(
    distance: float, baseline_distance: Optional[float], tolerance: float = DEFAULT_TOLERANCE
) -> Optional[float]:
    """
    Maps a raw DTW distance to a 0-100% grade using the sign's baseline
    distance (see calibrate_reference_baselines) as the "perfect" reference:

        distance == baseline                  -> 100%
        distance == tolerance * baseline       ->   0%
        distance somewhere in between          -> linear interpolation

    :param distance: DTW distance between the recorded sign and the reference
    :param baseline_distance: typical distance between two correct repetitions
                              of that sign, or None if it couldn't be calibrated
    :param tolerance: how many times the baseline distance is still considered
                      a (badly executed) attempt rather than a different sign
    :return: a float in [0, 100], or None if no baseline is available
    """
    if not baseline_distance or distance == np.inf:
        return None

    ratio = distance / baseline_distance
    score = 100 * (1 - (ratio - 1) / (tolerance - 1))
    return float(np.clip(score, 0, 100))
