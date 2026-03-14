# Backend/classification.py

import cv2
import numpy as np

T1 = 0.05   # 5%
T2 = 0.25   # 25%


def estimate_color_ratio(image_path: str) -> float:
    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Image could not be loaded")

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Compute absolute difference
    diff = cv2.absdiff(image[:, :, 0], gray)

    colored_pixels = np.sum(diff > 10)
    total_pixels = image.shape[0] * image.shape[1]

    return colored_pixels / total_pixels


def classify_page(image_path: str) -> str:
    ratio = estimate_color_ratio(image_path)

    if ratio < T1:
        return "CLASS_1"  # Mostly B/W
    elif ratio < T2:
        return "CLASS_2"  # Light Color
    else:
        return "CLASS_3"  # Heavy Color