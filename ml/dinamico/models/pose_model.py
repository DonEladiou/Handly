from typing import List

import numpy as np


class PoseModel(object):
    """
    Provides the wrist position relative to the shoulder, scaled by the
    upper-arm length. This makes the position invariant to where the signer
    stands and how close they are to the camera, while still preserving
    *where* the hand is (e.g. face height vs. waist height) and, frame after
    frame, *how it moves* (e.g. sideways vs. up-and-down) — exactly the
    information a hand-shape-only embedding throws away.

    Params
        landmarks: flat list of the 33 pose landmarks (x, y, z each)
    """

    LEFT_ARM_INDICES = (11, 13, 15)  # shoulder, elbow, wrist
    RIGHT_ARM_INDICES = (12, 14, 16)

    def __init__(self, landmarks: List[float]):
        landmarks = np.array(landmarks).reshape((33, 3))
        self._wrist_position = {
            "left": self._normalized_wrist_position(landmarks, self.LEFT_ARM_INDICES),
            "right": self._normalized_wrist_position(landmarks, self.RIGHT_ARM_INDICES),
        }

    def get_wrist_position(self, side: str) -> List[float]:
        """:param side: "left" or "right" """
        return self._wrist_position[side]

    @staticmethod
    def _normalized_wrist_position(
        landmarks: np.ndarray, arm_indices: tuple
    ) -> List[float]:
        shoulder_idx, elbow_idx, wrist_idx = arm_indices
        shoulder = landmarks[shoulder_idx]
        elbow = landmarks[elbow_idx]
        wrist = landmarks[wrist_idx]

        arm_length = np.linalg.norm(elbow - shoulder)
        if arm_length == 0:
            return [0.0, 0.0, 0.0]

        return ((wrist - shoulder) / arm_length).tolist()
