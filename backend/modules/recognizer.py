BRAILLE_MAP = {
    (1, 0, 0, 0, 0, 0): "a",
    (1, 1, 0, 0, 0, 0): "b",
    (1, 0, 0, 1, 0, 0): "c",
    (1, 0, 0, 1, 1, 0): "d",
    (1, 0, 0, 0, 1, 0): "e",
    (1, 1, 0, 1, 0, 0): "f",
    (1, 1, 0, 1, 1, 0): "g",
    (1, 1, 0, 0, 1, 0): "h",
    (0, 1, 0, 1, 0, 0): "i",
    (0, 1, 0, 1, 1, 0): "j",
    (1, 0, 1, 0, 0, 0): "k",
    (1, 1, 1, 0, 0, 0): "l",
    (1, 0, 1, 1, 0, 0): "m",
    (1, 0, 1, 1, 1, 0): "n",
    (1, 0, 1, 0, 1, 0): "o",
    (1, 1, 1, 1, 0, 0): "p",
    (1, 1, 1, 1, 1, 0): "q",
    (1, 1, 1, 0, 1, 0): "r",
    (0, 1, 1, 1, 0, 0): "s",
    (0, 1, 1, 1, 1, 0): "t",
    (1, 0, 1, 0, 0, 1): "u",
    (1, 1, 1, 0, 0, 1): "v",
    (0, 1, 0, 1, 1, 1): "w",
    (1, 0, 1, 1, 0, 1): "x",
    (1, 0, 1, 1, 1, 1): "y",
    (1, 0, 1, 0, 1, 1): "z",
    (0, 0, 1, 1, 1, 1): "#",
    (0, 0, 0, 0, 0, 1): "^",
    (0, 1, 0, 0, 1, 0): ":",
    (0, 1, 0, 0, 0, 0): ",",
    (0, 1, 1, 0, 0, 0): ";",
    (0, 1, 1, 0, 1, 0): "!",
    (0, 1, 1, 0, 1, 1): "?",
    (0, 1, 0, 0, 1, 1): ".",
    (0, 0, 1, 0, 1, 1): "-",
    (0, 0, 0, 0, 0, 0): " ",
}

NUMBER_MAP = {
    "a": "1",
    "b": "2",
    "c": "3",
    "d": "4",
    "e": "5",
    "f": "6",
    "g": "7",
    "h": "8",
    "i": "9",
    "j": "0",
}


def _median(values: list[float], fallback: float) -> float:
    if not values:
        return fallback
    sorted_values = sorted(values)
    return float(sorted_values[len(sorted_values) // 2])


def _cluster_axis(values: list[float], tolerance: float) -> list[float]:
    clusters: list[list[float]] = []
    for value in sorted(values):
        if not clusters or abs(value - (sum(clusters[-1]) / len(clusters[-1]))) > tolerance:
            clusters.append([value])
        else:
            clusters[-1].append(value)
    return [sum(cluster) / len(cluster) for cluster in clusters]


def _nearest_index(value: float, centers: list[float]) -> int:
    return min(range(len(centers)), key=lambda index: abs(value - centers[index]))


def _estimate_dot_gap(dots: list[dict]) -> float:
    xs = sorted(dot["x"] for dot in dots)
    ys = sorted(dot["y"] for dot in dots)
    radii = [dot.get("radius", dot.get("size", 8) / 2) for dot in dots]
    radius = _median(radii, 4.0)
    gaps = []
    for values in (xs, ys):
        gaps.extend(b - a for a, b in zip(values, values[1:]) if radius * 1.5 <= b - a <= radius * 12)
    return _median(gaps, radius * 5)


def _cell_bbox(cell_dots: list[dict], fallback_size: float) -> dict | None:
    if not cell_dots:
        return None
    padding = max(6, int(fallback_size * 0.45))
    min_x = min(dot["x"] for dot in cell_dots) - padding
    min_y = min(dot["y"] for dot in cell_dots) - padding
    max_x = max(dot["x"] for dot in cell_dots) + padding
    max_y = max(dot["y"] for dot in cell_dots) + padding
    return {
        "x": int(min_x),
        "y": int(min_y),
        "width": int(max_x - min_x),
        "height": int(max_y - min_y),
    }


def segment_cells(dots: list[dict]) -> tuple[list[dict], dict]:
    """
    Groups dots into Braille cells using row clustering and two-column cell geometry.
    """
    if len(dots) < 2:
        return [], {"dot_gap": 0, "row_count": 0, "cell_pitch": 0}

    dot_gap = _estimate_dot_gap(dots)
    row_tolerance = max(6, dot_gap * 0.45)
    rows = _cluster_axis([dot["y"] for dot in dots], row_tolerance)
    if not rows:
        return [], {"dot_gap": dot_gap, "row_count": 0, "cell_pitch": 0}

    line_groups: dict[int, list[dict]] = {}
    for dot in dots:
        row_index = _nearest_index(dot["y"], rows)
        line_index = row_index // 3
        line_groups.setdefault(line_index, []).append({**dot, "row_slot": row_index % 3})

    cells: list[dict] = []
    cell_index = 0
    for line_index in sorted(line_groups):
        line_dots = sorted(line_groups[line_index], key=lambda item: item["x"])
        x_centers = _cluster_axis([dot["x"] for dot in line_dots], max(6, dot_gap * 0.45))
        if len(x_centers) < 1:
            continue

        cell_pitch = max(dot_gap * 2.2, dot_gap + 8)
        cell_origins = []
        for x_center in x_centers:
            matched = False
            for index, origin in enumerate(cell_origins):
                if abs(x_center - origin) <= cell_pitch * 0.48 or abs(x_center - (origin + dot_gap)) <= cell_pitch * 0.48:
                    matched = True
                    break
            if not matched:
                cell_origins.append(x_center)

        for origin in sorted(cell_origins):
            bits = [0] * 6
            cell_dots = []
            for dot in line_dots:
                if not (origin - dot_gap * 0.65 <= dot["x"] <= origin + dot_gap * 1.65):
                    continue
                col_slot = 0 if abs(dot["x"] - origin) <= abs(dot["x"] - (origin + dot_gap)) else 1
                row_slot = max(0, min(2, dot["row_slot"]))
                idx = col_slot * 3 + row_slot
                bits[idx] = 1
                cell_dots.append(dot)

            if cell_dots:
                cells.append({
                    "index": cell_index,
                    "bits": bits,
                    "dots": cell_dots,
                    "line": line_index,
                    "x_origin": origin,
                    "bbox": _cell_bbox(cell_dots, dot_gap * 2),
                })
                cell_index += 1

    return cells, {"dot_gap": dot_gap, "row_count": len(rows), "cell_pitch": dot_gap * 2.2}


def translate_cells(cells: list[dict]) -> tuple[str, list[dict]]:
    translated = ""
    results = []
    number_mode = False
    capitalize_next = False

    previous_line = None
    previous_x = None
    origins = [cell["x_origin"] for cell in cells]
    origin_gaps = [b - a for a, b in zip(sorted(origins), sorted(origins)[1:]) if b - a > 2]
    cell_pitch = _median(origin_gaps, 0)

    for cell in cells:
        if previous_line is not None and cell["line"] != previous_line:
            translated += " "
            previous_x = None
        elif previous_x is not None and cell_pitch and cell["x_origin"] - previous_x > cell_pitch * 1.65:
            translated += " "

        bit_pattern = tuple(cell["bits"])
        raw_char = BRAILLE_MAP.get(bit_pattern, "?")
        dot_count = sum(cell["bits"])
        structurally_valid = 1 <= dot_count <= 6

        if raw_char == "#":
            number_mode = True
            char = ""
        elif raw_char == "^":
            capitalize_next = True
            char = ""
        elif raw_char == " ":
            number_mode = False
            char = " "
        elif number_mode and raw_char in NUMBER_MAP:
            char = NUMBER_MAP[raw_char]
        else:
            if raw_char not in NUMBER_MAP:
                number_mode = False
            char = raw_char.upper() if capitalize_next and raw_char.isalpha() else raw_char
            capitalize_next = False

        known = raw_char != "?" and structurally_valid
        if known:
            translated += char
        results.append({
            "index": cell["index"],
            "bits": cell["bits"],
            "pattern": "".join(str(bit) for bit in cell["bits"]),
            "char": (char or raw_char) if known else "",
            "bbox": cell["bbox"],
            "dot_count": len(cell["dots"]),
            "confidence": min(0.95, 0.45 + (0.08 * dot_count)) if known else 0.0,
            "line": cell["line"],
            "valid": known,
        })

        previous_line = cell["line"]
        previous_x = cell["x_origin"]

    return " ".join(translated.split()), results


def recognize_with_cells(dots: list[dict]) -> dict:
    cells, geometry = segment_cells(dots)
    text, cell_results = translate_cells(cells)
    valid_cells = [cell for cell in cell_results if cell["valid"]]
    single_dot_cells = [cell for cell in valid_cells if cell["dot_count"] == 1]

    # Random noise often appears as repeated single-dot "a" cells. Suppress that
    # output unless the frame has enough stronger multi-dot structure.
    if len(valid_cells) >= 4 and len(single_dot_cells) / len(valid_cells) > 0.65:
        text = ""
        for cell in cell_results:
            if cell["dot_count"] == 1:
                cell["confidence"] = min(cell["confidence"], 0.25)
                cell["valid"] = False

    known_cells = [cell for cell in cell_results if cell["valid"]]
    confidence = len(known_cells) / len(cell_results) if cell_results else 0.0
    return {
        "text": text,
        "cells": cell_results,
        "confidence": confidence,
        "geometry": geometry,
    }


def recognize(dots: list[dict]) -> str:
    return recognize_with_cells(dots)["text"]


if __name__ == "__main__":
    mock_dots = [
        {"x": 5, "y": 5, "radius": 3},
        {"x": 5, "y": 20, "radius": 3},
        {"x": 25, "y": 20, "radius": 3},
        {"x": 55, "y": 20, "radius": 3},
        {"x": 75, "y": 5, "radius": 3},
    ]
    print(recognize_with_cells(mock_dots))
