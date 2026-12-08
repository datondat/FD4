"""AI classifier lifecycle and image search service."""
from pathlib import Path
import time

from fastapi import HTTPException
from PIL import Image

from ..config import settings
from ..database import database
from ai.inference import Classifier


class ImageSearchService:
    def __init__(self, model_path: Path = settings.model_path, store=database):
        self.model_path = model_path
        self.store = store
        self.classifier = None

    def load(self):
        if self.model_path.exists():
            self.classifier = Classifier(self.model_path)

    def search(self, image: Image.Image):
        if self.classifier is None:
            raise HTTPException(503, "Mô hình chưa được huấn luyện. Chạy python ai/train.py trước.")
        started = time.perf_counter()
        result = self.classifier.predict(image)
        embedding = result.pop("embedding")
        from .store import store_service
        products = store_service.find_similar_products(result["top_predictions"], embedding, encoder=self.classifier.embed)
        result["search_time_ms"] = round((time.perf_counter() - started) * 1000, 1)
        return {**result, "products": products}


image_search_service = ImageSearchService()
