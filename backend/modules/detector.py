import math
import os
import sys

import cv2
import numpy as np


def _median(values: list[float], fallback: float) -> float:
    if not values:
        return fallback
    sorted_values = sorted(values)
    return float(sorted_values[len(sorted_values) // 2])


def _percentile(values: list[float], percent: float, fallback: float) -> float:
    if not values:
        return fallback
    sorted_values = sorted(values)
    index = min(len(sorted_values) - 1, max(0, int(round((percent / 100) * (len(sorted_values) - 1)))))
    return float(sorted_values[index])


def _calibrate_candidates(dots: list[dict], image_shape: tuple[int, int]) -> dict:
    """
    Estimates dot size and spacing from the current ROI.
    Calibration is intentionally conservative: uncertain frames should produce fewer dots.
    """
    height, width = image_shape
    radii = [dot["radius"] for dot in dots]
    median_radius = _median(radii, max(2.0, min(width, height) * 0.008))
    q1 = _percentile(radii, 25, median_radius)
    q3 = _percentile(radii, 75, median_radius)
    iqr = max(1.0, q3 - q1)

    xs = sorted(dot["x"] for dot in dots)
    ys = sorted(dot["y"] for dot in dots)
    min_gap = max(median_radius * 2.2, min(width, height) * 0.012)
    max_gap = max(min_gap + 1, min(width, height) * 0.22)
    gaps = []
    for values in (xs, ys):
        gaps.extend(b - a for a, b in zip(values, values[1:]) if min_gap <= b - a <= max_gap)

    dot_gap = _median(gaps, median_radius * 4.2)
    tolerance = max(median_radius * 1.35, dot_gap * 0.26)

    return {
        "median_radius": median_radius,
        "min_radius": max(1.6, q1 - (1.1 * iqr), median_radius * 0.55),
        "max_radius": min(max(width, height) * 0.035, q3 + (1.1 * iqr), median_radius * 1.55),
        "dot_gap": dot_gap,
        "tolerance": tolerance,
        "min_gap": min_gap,
        "max_gap": max_gap,
        "sample_size": len(dots),
    }


def filter_noise(dots: list[dict], min_distance: float = 7.0) -> list[dict]:
    """
    Removes duplicate dots while keeping the higher-confidence candidate.
    """
    filtered: list[dict] = []
    for dot in sorted(dots, key=lambda item: item.get("confidence", 0), reverse=True):
        if all(math.hypot(dot["x"] - kept["x"], dot["y"] - kept["y"]) >= min_distance for kept in filtered):
            filtered.append(dot)
    return sorted(filtered, key=lambda item: (item["y"], item["x"]))


def _contour_candidates(binary_image: np.ndarray) -> tuple[list[dict], list[dict]]:
    contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    rejected = []
    image_area = binary_image.shape[0] * binary_image.shape[1]
    # Wider area range to handle different camera distances / resolutions
    min_area = max(6, image_area * 0.000008)
    max_area = max(600, image_area * 0.012)

    for contour in contours:
        area = cv2.contourArea(contour)
        if area <= 0:
            continue

        x, y, w, h = cv2.boundingRect(contour)
        perimeter = cv2.arcLength(contour, True)
        aspect_ratio = w / max(h, 1)
        circularity = (4 * math.pi * area) / (perimeter * perimeter) if perimeter else 0
        radius = math.sqrt(area / math.pi)
        fill_ratio = area / max(w * h, 1)

        candidate = {
            "x": int(x + (w / 2)),
            "y": int(y + (h / 2)),
            "size": float(radius * 2),
            "radius": float(radius),
            "area": float(area),
            "bbox": {"x": int(x), "y": int(y), "width": int(w), "height": int(h)},
            "aspect_ratio": float(aspect_ratio),
            "circularity": float(circularity),
            "confidence": float(min(0.98, max(0.0, circularity * fill_ratio))),
            "source": "contour",
        }

        # Relaxed thresholds for real webcam images:
        # - circularity >= 0.45  (printed/embossed dots are not perfect circles under camera)
        # - aspect_ratio 0.55–1.8 (slight perspective skew is common)
        # - fill_ratio 0.30–0.92  (shadows around embossed dots reduce fill)
        valid = (
            min_area <= area <= max_area
            and 0.55 <= aspect_ratio <= 1.8
            and circularity >= 0.45
            and 0.30 <= fill_ratio <= 0.92
            and radius >= 1.2
        )

        (candidates if valid else rejected).append(candidate)

    return candidates, rejected


def _spacing_filter(dots: list[dict], calibration: dict) -> list[dict]:
    """
    Keeps dots that participate in repeated Braille-like spacing.
    Relaxed to work with real webcam images where dots may not be perfectly uniform.
    """
    if len(dots) < 2:
        return []

    size_filtered = [
        dot for dot in dots
        if calibration["min_radius"] <= dot["radius"] <= calibration["max_radius"]
    ]
    if len(size_filtered) < 2:
        return size_filtered  # Return what we have if very few dots

    # If we have very few candidates, skip the strict spacing check
    if len(size_filtered) <= 4:
        return size_filtered

    expected_gap = calibration["dot_gap"]
    tolerance = calibration["tolerance"]

    kept = []
    for dot in size_filtered:
        same_row = 0
        same_col = 0
        for other in size_filtered:
            if other is dot:
                continue
            dx = abs(dot["x"] - other["x"])
            dy = abs(dot["y"] - other["y"])
            # Relaxed: only need 1 neighbour in any direction
            if dy <= tolerance * 1.5 and expected_gap * 0.5 <= dx <= expected_gap * 3.5:
                same_row += 1
            if dx <= tolerance * 1.5 and expected_gap * 0.5 <= dy <= expected_gap * 3.5:
                same_col += 1

        # Relaxed: just needs 1 row or column neighbour (not both)
        if same_row >= 1 or same_col >= 1:
            dot["confidence"] = min(0.99, dot["confidence"] + 0.15)
            dot["calibrated_gap"] = expected_gap
            kept.append(dot)

    return kept


def _lattice_filter(dots: list[dict], calibration: dict) -> list[dict]:
    # Skip lattice filter if very few dots — it would eliminate everything
    if len(dots) < 6:
        return dots

    tolerance = calibration["tolerance"] * 1.4  # Wider tolerance for real images
    x_centers = _cluster_axis([dot["x"] for dot in dots], tolerance)
    y_centers = _cluster_axis([dot["y"] for dot in dots], tolerance)

    # Only need 1 axis to cluster (not both) — relaxed from requiring 2+2
    if len(x_centers) < 1 or len(y_centers) < 1:
        return dots

    # If we don't have enough clusters in BOTH axes, skip this filter
    if len(x_centers) < 2 and len(y_centers) < 2:
        return dots

    kept = []
    for dot in dots:
        x_matches = [center for center in x_centers if abs(dot["x"] - center) <= tolerance]
        y_matches = [center for center in y_centers if abs(dot["y"] - center) <= tolerance]
        if x_matches and y_matches:
            kept.append(dot)

    # If the lattice filter eliminated everything, return original dots
    return kept if len(kept) >= 2 else dots


def _cluster_axis(values: list[float], tolerance: float) -> list[float]:
    clusters: list[list[float]] = []
    for value in sorted(values):
        if not clusters or abs(value - (sum(clusters[-1]) / len(clusters[-1]))) > tolerance:
            clusters.append([value])
        else:
            clusters[-1].append(value)
    return [sum(cluster) / len(cluster) for cluster in clusters]


def detect_braille_dots(binary_image: np.ndarray, roi_offset: dict | None = None) -> dict:
    """
    Detects Braille dots with strict contour, size, circularity, and spacing filters.
    Coordinates are returned in original image space when roi_offset is provided.
    """
    candidates, rejected = _contour_candidates(binary_image)
    deduped = filter_noise(candidates, min_distance=6)
    calibration = _calibrate_candidates(deduped, binary_image.shape[:2])
    filtered = _lattice_filter(_spacing_filter(deduped, calibration), calibration)

    offset_x = roi_offset.get("x", 0) if roi_offset else 0
    offset_y = roi_offset.get("y", 0) if roi_offset else 0
    shifted = []
    for dot in filtered:
        shifted_dot = {**dot, "x": dot["x"] + offset_x, "y": dot["y"] + offset_y}
        bbox = dot.get("bbox")
        if bbox:
            shifted_dot["bbox"] = {
                "x": bbox["x"] + offset_x,
                "y": bbox["y"] + offset_y,
                "width": bbox["width"],
                "height": bbox["height"],
            }
        shifted.append(shifted_dot)

    false_positive_rate = 0.0
    total_candidates = len(candidates) + len(rejected)
    if total_candidates:
        false_positive_rate = (total_candidates - len(filtered)) / total_candidates

    return {
        "dots": shifted,
        "candidate_count": len(candidates),
        "rejected_count": len(rejected) + max(0, len(candidates) - len(filtered)),
        "false_positive_rate": false_positive_rate,
        "calibration": calibration,
        "debug": {
            "candidates": candidates,
            "rejected": rejected,
        },
    }


def draw_detections(original_image: np.ndarray, dots: list[dict], cells: list[dict] | None = None, roi_box: dict | None = None) -> np.ndarray:
    annotated = original_image.copy()
    if len(annotated.shape) == 2:
        annotated = cv2.cvtColor(annotated, cv2.COLOR_GRAY2BGR)

    if roi_box:
        x, y, w, h = roi_box["x"], roi_box["y"], roi_box["width"], roi_box["height"]
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (255, 180, 0), 2)

    for dot in dots:
        center = (int(dot["x"]), int(dot["y"]))
        radius = max(3, int(dot.get("radius", dot.get("size", 8) / 2)))
        cv2.circle(annotated, center, radius, (0, 210, 90), 2)
        cv2.circle(annotated, center, 1, (0, 0, 255), -1)

    for cell in cells or []:
        bbox = cell.get("bbox")
        if not bbox:
            continue
        x, y, w, h = bbox["x"], bbox["y"], bbox["width"], bbox["height"]
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (240, 213, 108), 2)
        cv2.putText(annotated, cell["char"], (x, max(0, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (40, 102, 110), 1, cv2.LINE_AA)

    return annotated


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python detector.py <path_to_binary_image>")
        sys.exit(1)

    image_path = sys.argv[1]
    try:
        binary_img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if binary_img is None:
            raise ValueError("Could not read image file.")

        result = detect_braille_dots(binary_img)
        print(f"Kept {len(result['dots'])} dots from {result['candidate_count']} candidates.")

        debug_dir = "/tmp/debug"
        os.makedirs(debug_dir, exist_ok=True)
        output_path = os.path.join(debug_dir, f"detected_{os.path.basename(image_path)}")
        cv2.imwrite(output_path, draw_detections(binary_img, result["dots"]))
        print(f"Annotated image saved to {output_path}")
    except Exception as e:
        print(f"Error during detection: {e}")
