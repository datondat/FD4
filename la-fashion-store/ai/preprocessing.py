"""Shared image preparation for training and online inference."""
import numpy as np
from PIL import Image, ImageOps


def preprocess_image(image: Image.Image) -> np.ndarray:
    """Center the foreground garment on a 28x28 grayscale canvas."""
    gray = np.asarray(ImageOps.autocontrast(image.convert("L")), dtype=np.uint8)
    height, width = gray.shape
    edge = max(1, min(height, width) // 20)
    border = np.concatenate((gray[:edge].ravel(), gray[-edge:].ravel(), gray[:, :edge].ravel(), gray[:, -edge:].ravel()))
    background = float(np.median(border))
    difference = np.abs(gray.astype(np.float32) - background)
    threshold = max(16.0, min(48.0, float(np.percentile(difference, 90)) * 0.22))
    foreground = difference > threshold
    ys, xs = np.where(foreground)
    canvas = Image.new("L", (28, 28), 0)
    if len(xs) and len(ys) and foreground.mean() < 0.88:
        pad_x = max(1, int((xs.max() - xs.min() + 1) * 0.08))
        pad_y = max(1, int((ys.max() - ys.min() + 1) * 0.08))
        left, right = max(0, xs.min() - pad_x), min(width, xs.max() + pad_x + 1)
        top, bottom = max(0, ys.min() - pad_y), min(height, ys.max() + pad_y + 1)
        crop = difference[top:bottom, left:right]
        scale = 255.0 / max(1.0, float(crop.max()) - threshold)
        crop = np.clip((crop - threshold) * scale, 0, 255).astype(np.uint8)
        crop_image = Image.fromarray(crop)
        crop_image.thumbnail((24, 24), Image.Resampling.LANCZOS)
    else:
        crop_image = Image.fromarray(gray)
        crop_image.thumbnail((28, 28), Image.Resampling.LANCZOS)
    canvas.paste(crop_image, ((28 - crop_image.width) // 2, (28 - crop_image.height) // 2))
    return np.asarray(canvas, dtype=np.float32) / 255.0
