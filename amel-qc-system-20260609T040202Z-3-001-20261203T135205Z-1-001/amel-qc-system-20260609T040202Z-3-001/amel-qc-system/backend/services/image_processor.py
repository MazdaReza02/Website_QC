import cv2
import numpy as np
from PIL import Image
import io
from typing import Tuple, Dict


def extract_features(image_bytes: bytes) -> Dict[str, float]:
    """
    Extracts a comprehensive feature vector from image bytes.
    Features: Color statistics (RGB mean/std), HSV mean/std, Texture (contrast/homogeneity via GLCM-like),
              Shape features (aspect ratio, solidity via contours).
    Returns a flat dictionary of named features.
    """
    # Decode image
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        raise ValueError("Could not decode image. Ensure it's a valid image file.")

    # --- Preprocessing ---
    img_resized = cv2.resize(img, (128, 128))
    img_blur = cv2.GaussianBlur(img_resized, (5, 5), 0)

    # --- 1. RGB Color Features ---
    r, g, b = cv2.split(img_blur)
    features = {
        "r_mean": float(np.mean(r)),
        "r_std": float(np.std(r)),
        "g_mean": float(np.mean(g)),
        "g_std": float(np.std(g)),
        "b_mean": float(np.mean(b)),
        "b_std": float(np.std(b)),
    }

    # --- 2. HSV Color Features ---
    hsv = cv2.cvtColor(img_blur, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    features.update({
        "h_mean": float(np.mean(h)),
        "h_std": float(np.std(h)),
        "s_mean": float(np.mean(s)),
        "s_std": float(np.std(s)),
        "v_mean": float(np.mean(v)),
        "v_std": float(np.std(v)),
    })

    # --- 3. Texture Features (Gray-level statistics) ---
    gray = cv2.cvtColor(img_blur, cv2.COLOR_BGR2GRAY)
    features.update({
        "gray_mean": float(np.mean(gray)),
        "gray_std": float(np.std(gray)),
        "gray_variance": float(np.var(gray)),
    })

    # Laplacian for sharpness/edge detection (useful for detecting surface damage)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    features["laplacian_var"] = float(np.var(laplacian))

    # --- 4. Shape Features via Contours ---
    _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if contours:
        largest_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest_contour)
        perimeter = cv2.arcLength(largest_contour, True)
        x, y, w, h = cv2.boundingRect(largest_contour)
        hull = cv2.convexHull(largest_contour)
        hull_area = cv2.contourArea(hull)

        features.update({
            "contour_area": float(area),
            "contour_perimeter": float(perimeter),
            "aspect_ratio": float(w / h) if h > 0 else 0.0,
            "solidity": float(area / hull_area) if hull_area > 0 else 0.0,
            "extent": float(area / (w * h)) if (w * h) > 0 else 0.0,
            "circularity": float((4 * np.pi * area) / (perimeter ** 2)) if perimeter > 0 else 0.0,
        })
    else:
        features.update({
            "contour_area": 0.0,
            "contour_perimeter": 0.0,
            "aspect_ratio": 1.0,
            "solidity": 1.0,
            "extent": 1.0,
            "circularity": 1.0,
        })

    return features


def features_to_vector(features: Dict[str, float]) -> np.ndarray:
    """Converts features dict to a consistent numpy array for KNN."""
    # Fixed key order ensures consistent vectors
    keys = [
        "r_mean", "r_std", "g_mean", "g_std", "b_mean", "b_std",
        "h_mean", "h_std", "s_mean", "s_std", "v_mean", "v_std",
        "gray_mean", "gray_std", "gray_variance", "laplacian_var",
        "contour_area", "contour_perimeter", "aspect_ratio",
        "solidity", "extent", "circularity",
    ]
    return np.array([features.get(k, 0.0) for k in keys], dtype=np.float64)
