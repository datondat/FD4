from pathlib import Path

import numpy as np
import torch
from PIL import Image

from ai.preprocessing import preprocess_image
from ai.train import FashionCNN, LABELS

class Classifier:
    def __init__(self, checkpoint: Path):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        bundle = torch.load(checkpoint, map_location=self.device, weights_only=False)
        self.model = FashionCNN().to(self.device)
        self.model.load_state_dict(bundle["state_dict"])
        self.model.eval()

    @staticmethod
    def preprocess(image: Image.Image):
        return preprocess_image(image)

    def predict(self, image: Image.Image):
        arr = self.preprocess(image)
        x = torch.from_numpy(arr[None, None, ...]).to(self.device)
        with torch.inference_mode():
            hidden = self.model.extract_embedding(x)
            probs = torch.softmax(self.model.classify_embedding(hidden), dim=1)[0].cpu().numpy()
            embedding = hidden[0].cpu().numpy()
        order = probs.argsort()[::-1][:3]
        return {"predicted_label": int(order[0]), "category": LABELS[int(order[0])],
                "confidence": float(probs[order[0]]),
                "top_predictions": [{"label": int(i), "category": LABELS[int(i)], "confidence": float(probs[i])} for i in order],
                "embedding": embedding.tolist()}

    def embed(self, image: Image.Image):
        arr = self.preprocess(image)
        x = torch.from_numpy(arr[None, None, ...]).to(self.device)
        with torch.inference_mode():
            vector = self.model.extract_embedding(x)[0].cpu().numpy()
        return vector.tolist()

