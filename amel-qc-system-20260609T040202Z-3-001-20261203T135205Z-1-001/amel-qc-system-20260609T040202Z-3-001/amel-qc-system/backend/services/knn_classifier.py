import os
import glob
import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from typing import Dict, Tuple, List, Optional
import logging

from core.config import settings
from services.image_processor import extract_features, features_to_vector

logger = logging.getLogger(__name__)


class KNNClassifier:
    """
    KNN-based defect classifier for frozen food products.
    The model is built dynamically from images in the dataset folder.
    No pre-training required — it re-scans the dataset on each classification call
    (or when explicitly refreshed), enabling a true "growing dataset" approach.
    """

    def __init__(self, k: int = 5):
        self.k = k
        self.pipeline: Optional[Pipeline] = None
        self.labels: List[str] = []
        self.training_data: List[Dict] = []
        self._dataset_path = settings.dataset_path

    def _load_dataset(self) -> Tuple[np.ndarray, np.ndarray]:
        """Scans the dataset directory and extracts features from all images."""
        X = []
        y = []
        self.training_data = []

        for label in ["normal", "defect"]:
            label_dir = os.path.join(self._dataset_path, label)
            if not os.path.exists(label_dir):
                continue

            patterns = ["*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp"]
            image_files = []
            for pat in patterns:
                image_files.extend(glob.glob(os.path.join(label_dir, pat)))

            for image_path in image_files:
                try:
                    with open(image_path, "rb") as f:
                        image_bytes = f.read()
                    features = extract_features(image_bytes)
                    vector = features_to_vector(features)
                    X.append(vector)
                    y.append(label)
                    self.training_data.append({
                        "path": image_path,
                        "label": label,
                        "features": features
                    })
                except Exception as e:
                    logger.warning(f"Skipping {image_path}: {e}")

        return np.array(X), np.array(y)

    def train(self) -> Dict:
        """Trains/updates the KNN model from the current dataset directory."""
        X, y = self._load_dataset()

        total = len(y)
        if total == 0:
            logger.warning("Dataset is empty. Upload images first via /api/dataset/upload.")
            self.pipeline = None
            return {"status": "empty_dataset", "total_samples": 0}

        if len(np.unique(y)) < 2:
            logger.warning("Dataset needs at least one image per class (normal & defect).")

        # Build pipeline: StandardScaler + KNN
        k_value = min(self.k, max(1, total - 1))
        self.pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("knn", KNeighborsClassifier(
                n_neighbors=k_value,
                metric="euclidean",
                weights="distance"
            ))
        ])
        self.pipeline.fit(X, y)
        self.labels = list(np.unique(y))

        logger.info(f"KNN model trained: {total} samples, k={k_value}, classes={self.labels}")
        return {
            "status": "trained",
            "total_samples": total,
            "classes": self.labels,
            "k": k_value,
            "normal_count": int(np.sum(y == "normal")),
            "defect_count": int(np.sum(y == "defect")),
        }

    def predict(self, image_bytes: bytes) -> Dict:
        """Classifies an image. Returns prediction, confidence, and neighbor info."""
        # Re-train each time to reflect any newly added dataset images
        train_result = self.train()

        if self.pipeline is None or train_result["status"] == "empty_dataset":
            return {
                "prediction": "Unknown",
                "confidence": 0.0,
                "message": "Dataset kosong. Tambahkan gambar ke dataset terlebih dahulu.",
                "train_info": train_result,
                "features": {},
            }

        features = extract_features(image_bytes)
        vector = features_to_vector(features).reshape(1, -1)

        prediction = self.pipeline.predict(vector)[0]
        proba = self.pipeline.predict_proba(vector)[0]

        label_map = {"normal": "Normal", "defect": "Defect"}
        prediction_label = label_map.get(prediction, prediction.capitalize())

        # Confidence = probability of the predicted class
        classes = self.pipeline.classes_
        class_idx = list(classes).index(prediction)
        confidence = float(proba[class_idx]) * 100

        return {
            "prediction": prediction_label,
            "confidence": round(confidence, 2),
            "features": features,
            "train_info": train_result,
            "all_probabilities": {
                label_map.get(cls, cls): round(float(prob) * 100, 2)
                for cls, prob in zip(classes, proba)
            }
        }


# Singleton instance
knn_classifier = KNNClassifier(k=5)
