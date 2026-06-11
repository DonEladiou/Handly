import pandas as pd
import numpy as np
from collections import Counter

from utils.dtw import dtw_distances, calibrate_reference_baselines, distance_to_score
from models.sign_model import SignModel
from utils.landmark_utils import extract_landmarks


# Minimum cumulative wrist displacement (in shoulder-to-elbow lengths) over the
# whole recording for it to be considered an actual sign attempt rather than
# staying still, scratching one's face or some other unrelated motion.
MIN_TRAJECTORY_MOVEMENT = 0.5

NO_HANDS_DETECTED = "Manos no detectadas"
NO_MOVEMENT_DETECTED = "Sin movimiento detectado"
SIGN_NOT_RECOGNIZED = "Seña no reconocida"

# Señas de referencia "malas" (ej. "gracias 2 mala 2", "gracias 2 mala 3"): variantes
# que representan errores comunes de una seña real ("gracias 2"). Si el intento
# se parece mucho a alguna de estas variantes (su propio score >= este umbral),
# se penaliza el score de la seña real correspondiente — y solo el de esa seña.
MALA_VARIANT_SCORE_THRESHOLD = 50
MALA_VARIANT_PENALTY = 20

# "chao" suele calificar más bajo de lo esperado, así que su score final
# siempre recibe un bono fijo (con tope de 100%).
CHAO_SCORE_BONUS = 15


class SignRecorder(object):
    def __init__(self, reference_signs: pd.DataFrame, seq_len=50, reference_baselines=None):
        # Variables for recording
        self.is_recording = False
        self.seq_len = seq_len

        # List of results stored each frame
        self.recorded_results = []

        # DataFrame storing the distances between the recorded sign & all the reference signs from the dataset
        self.reference_signs = reference_signs

        # Expected DTW distance between two correct repetitions of each sign,
        # used to turn a raw distance into a 0-100% grade (see utils/dtw.py)
        self.reference_baselines = (
            reference_baselines
            if reference_baselines is not None
            else calibrate_reference_baselines(reference_signs)
        )

        # Result of the last completed recording, displayed until the next one
        self.last_result = ""

        # Scores for every sign from the last completed recording
        self.last_scores = {}

    def record(self):
        """
        Initialize sign_distances & start recording
        """
        self.reference_signs["distance"].values[:] = 0
        self.recorded_results = []
        self.last_result = ""
        self.last_scores = {}
        self.is_recording = True

    def process_results(self, results) -> (str, bool):
        """
        If the SignRecorder is in the recording state:
            it stores the landmarks during seq_len frames and then evaluates the recording
        :param results: mediapipe output
        :return: The text to display (prediction & grade, or a rejection message)
                & the recording state
        """
        if self.is_recording:
            if len(self.recorded_results) < self.seq_len:
                self.recorded_results.append(results)
            else:
                self.last_result = self._evaluate_recording()
                self.recorded_results = []
                self.is_recording = False

        return self.last_result, self.is_recording

    def _evaluate_recording(self) -> str:
        """
        Turns the recorded frames into a SignModel, rejects it outright if it
        doesn't look like a sign attempt (objective 3), and otherwise computes
        which reference sign it's closest to (objective 1) and how good a match
        it is, as a 0-100% grade (objective 2).
        """
        pose_list, left_hand_list, right_hand_list = [], [], []
        for results in self.recorded_results:
            pose, left_hand, right_hand = extract_landmarks(results)
            pose_list.append(pose)
            left_hand_list.append(left_hand)
            right_hand_list.append(right_hand)

        recorded_sign = SignModel(left_hand_list, right_hand_list, pose_list)

        rejection = self._reject_if_not_a_sign_attempt(recorded_sign)
        if rejection is not None:
            return rejection

        self.reference_signs = dtw_distances(recorded_sign, self.reference_signs)
        self.last_scores = self._compute_all_scores()
        return self._describe_prediction()

    def _reject_if_not_a_sign_attempt(self, recorded_sign: SignModel) -> str:
        """
        Filters out recordings that aren't a genuine sign attempt, so the
        program ignores them entirely instead of grading them:
          - no hand visible at all (e.g. hands stayed out of frame)
          - the visible hand(s) barely moved (e.g. staying still, scratching
            one's face, or any half-hearted gesture without real displacement)

        :return: a rejection message, or None if the recording deserves grading
        """
        if not recorded_sign.has_left_hand and not recorded_sign.has_right_hand:
            return NO_HANDS_DETECTED

        for has_hand, trajectory in (
            (recorded_sign.has_left_hand, recorded_sign.lh_trajectory),
            (recorded_sign.has_right_hand, recorded_sign.rh_trajectory),
        ):
            if has_hand and not self._has_enough_movement(trajectory):
                return NO_MOVEMENT_DETECTED

        return None

    @staticmethod
    def _has_enough_movement(trajectory, min_movement=MIN_TRAJECTORY_MOVEMENT) -> bool:
        """
        Sums up the frame-to-frame displacement of the wrist along its
        recorded trajectory. A still hand (or one that barely shifts while
        e.g. scratching a face) accumulates close to nothing; an actual sign
        sweeps the hand across a meaningful portion of the signing space.
        """
        if len(trajectory) < 2:
            return False

        displacements = np.linalg.norm(np.diff(np.array(trajectory), axis=0), axis=1)
        return float(np.sum(displacements)) >= min_movement

    def _compute_all_scores(self) -> dict:
        finite = self.reference_signs[self.reference_signs["distance"] != np.inf]["distance"]
        if finite.empty:
            return {}

        # Best distance per unique sign
        sign_best = {
            name: self.reference_signs[self.reference_signs["name"] == name]["distance"].min()
            for name in self.reference_signs["name"].unique()
        }
        sorted_dists = sorted(sign_best.values())
        d_best = sorted_dists[0]
        d_second = sorted_dists[1] if len(sorted_dists) > 1 else d_best * 2.0

        # Clarity: how far ahead is the winner vs the second best?
        # gap=1.0 (tied)  → clarity=0.70, everyone pierde 30% incluyendo el ganador
        # gap=1.5 (50% mejor) → clarity=1.00, sin penalización global
        gap = d_second / d_best
        clarity = min(1.0, 0.7 + 0.3 * (gap - 1.0) / 0.5)

        scores = {}
        for name, d in sign_best.items():
            absolute = distance_to_score(d, self.reference_baselines.get(name))
            if absolute is None:
                scores[name] = None
            else:
                competition = (d_best / d) ** 2.0 if d > 0 else 1.0
                scores[name] = max(0, round(absolute * competition * clarity))

        self._penalize_mala_variants(scores)

        if scores.get("chao") is not None:
            scores["chao"] = min(100, scores["chao"] + CHAO_SCORE_BONUS)

        return dict(sorted(scores.items(), key=lambda x: (x[1] is None, -(x[1] or 0))))

    @staticmethod
    def _penalize_mala_variants(scores: dict) -> None:
        """
        For every reference sign "<name>", look for "bad" variants named
        "<name> mala ..." (e.g. "gracias 2 mala 2"). If the recording scored
        high on any of those variants, it likely means the user performed the
        common mistake rather than the real sign, so its score gets a flat
        penalty — without affecting any other sign's score.
        """
        originales = dict(scores)
        for name, score in originales.items():
            if score is None:
                continue
            parecido_a_mala = any(
                otro_score is not None
                and otro_score >= MALA_VARIANT_SCORE_THRESHOLD
                and otro_nombre.startswith(f"{name} mala")
                for otro_nombre, otro_score in originales.items()
            )
            if parecido_a_mala:
                scores[name] = max(0, score - MALA_VARIANT_PENALTY)

    def _describe_prediction(self, batch_size=5, vote_threshold=0.5) -> str:
        """
        Method that identifies the sign that appears the most in the list of closest
        reference signs (only if its proportion within the batch is greater than the
        vote_threshold) and turns its DTW distance into a 0-100% grade.

        Both checks double as a "don't be fooled" safety net (objective 3): a half-hearted
        or ambiguous gesture that doesn't convincingly match any single reference sign,
        or whose best match is still far from how a correct repetition looks, is reported
        as unrecognized rather than handed an arbitrary grade.

        :param batch_size: Size of the batch of reference signs that will be compared to the recorded sign
        :param vote_threshold: Minimum proportion of the batch the most represented sign must reach
        :return: "<sign> - <grade>%", "<sign>" if the sign couldn't be calibrated, or a rejection message
        """
        closest_signs = self.reference_signs.iloc[:batch_size]
        sign_counter = Counter(closest_signs["name"].values).most_common()
        predicted_sign, count = sign_counter[0]

        if count / batch_size < vote_threshold:
            return SIGN_NOT_RECOGNIZED

        score = self.last_scores.get(predicted_sign)

        if score is None:
            return predicted_sign
        if score <= 0:
            return SIGN_NOT_RECOGNIZED
        return f"{predicted_sign} - {score}%"
