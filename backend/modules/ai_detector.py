from typing import Protocol

import numpy as np


class DotDetector(Protocol):
    def detect(self, image: np.ndarray) -> list[dict]:
        """
        Returns normalized Braille dot detections.

        Each detection should include x, y, size, radius, confidence, and source.
        """


class YoloBrailleDetector:
    """
    Placeholder adapter for a future YOLO/CNN dot detector.

    The rest of the API already accepts detector results in the same shape as
    the OpenCV pipeline, so a trained model can be added here without changing
    the frontend contract.
    """

    def __init__(self, model_path: str):
        self.model_path = model_path

    def detect(self, image: np.ndarray) -> list[dict]:
        raise NotImplementedError("Train or load a YOLO/CNN model before enabling AI detection.")
