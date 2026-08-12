import os
import pickle

from utils.dataset_utils import load_dataset, load_reference_signs
from utils.dtw import calibrate_reference_baselines

CACHE_PATH = os.path.join("data", "cache.pkl")


if __name__ == "__main__":
    print("Extrayendo landmarks de videos nuevos...")
    videos = load_dataset()

    print("\nConstruyendo modelos de referencia...")
    reference_signs = load_reference_signs(videos)

    print("\nCalibrando baselines...")
    reference_baselines = calibrate_reference_baselines(reference_signs)

    os.makedirs("data", exist_ok=True)
    with open(CACHE_PATH, "wb") as f:
        pickle.dump(
            {"reference_signs": reference_signs, "reference_baselines": reference_baselines},
            f,
        )

    print(f"\nCache guardado en '{CACHE_PATH}'")
    print("Ya puedes usar: python practicar.py")
