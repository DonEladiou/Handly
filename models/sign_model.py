from typing import List, Optional

import numpy as np

from models.hand_model import HandModel
from models.pose_model import PoseModel


class SignModel(object):
    def __init__(
        self,
        left_hand_list: List[List[float]],
        right_hand_list: List[List[float]],
        pose_list: Optional[List[List[float]]] = None,
    ):
        """
        Params
            x_hand_list: List of all hand landmarks for each frame of a video
            pose_list: List of all pose landmarks for each frame of a video
                       (used to track where the hand is and how it moves)
        Args
            has_x_hand: bool; True if x hand is detected in the video, otherwise False
            xh_embedding: ndarray; Array of shape (n_frame, nb_connections * nb_connections)
                          describing the *shape* of the hand at each frame
            xh_trajectory: ndarray; Array of shape (n_frame, 3) describing *where* the
                          wrist is (relative to the shoulder) at each frame, i.e. the
                          spatial path the hand follows
        """
        self.has_left_hand = np.sum(left_hand_list) != 0
        self.has_right_hand = np.sum(right_hand_list) != 0

        self.lh_embedding = self._get_hand_shape_embedding(left_hand_list)
        self.rh_embedding = self._get_hand_shape_embedding(right_hand_list)

        pose_list = pose_list if pose_list is not None else np.zeros((len(left_hand_list), 99))
        self.lh_trajectory = self._get_trajectory_embedding(left_hand_list, pose_list, "left")
        self.rh_trajectory = self._get_trajectory_embedding(right_hand_list, pose_list, "right")

    @staticmethod
    def _get_hand_shape_embedding(hand_list: List[List[float]]) -> List[List[float]]:
        """
        Params
            hand_list: List of all hand landmarks for each frame of a video
        Return
            List of length nb_frames_with_hand containing the hand shape
            feature_vector for each frame where the hand is visible
        """
        embedding = []
        for frame_idx in range(len(hand_list)):
            if np.sum(hand_list[frame_idx]) == 0:
                continue

            hand_gesture = HandModel(hand_list[frame_idx])
            embedding.append(hand_gesture.feature_vector)
        return embedding

    @staticmethod
    def _get_trajectory_embedding(
        hand_list: List[List[float]], pose_list: List[List[float]], side: str
    ) -> List[List[float]]:
        """
        Params
            hand_list: List of all hand landmarks for each frame of a video
            pose_list: List of all pose landmarks for each frame of a video
            side: "left" or "right", which hand/arm to track
        Return
            List of length nb_frames_with_hand containing the normalized wrist
            position for each frame where the hand is visible. Comparing two of
            these sequences with DTW is what lets two signs that share the same
            handshape be told apart by *where* and *how* they move
            (e.g. a horizontal wave near the face vs. a vertical wave near the head).
        """
        embedding = []
        for frame_idx in range(len(hand_list)):
            if np.sum(hand_list[frame_idx]) == 0 or np.sum(pose_list[frame_idx]) == 0:
                continue

            embedding.append(PoseModel(pose_list[frame_idx]).get_wrist_position(side))
        return embedding
