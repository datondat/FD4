from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
if __package__:
    from .preprocessing import preprocess_image
else:
    from preprocessing import preprocess_image

LABELS = {
    0: "Áo thun/áo kiểu", 1: "Quần dài", 2: "Áo chui đầu", 3: "Váy",
    4: "Áo khoác", 5: "Xăng-đan", 6: "Áo sơ mi", 7: "Giày thể thao",
    8: "Túi", 9: "Bốt cổ ngắn",
}

class CsvImages(Dataset):
    def __init__(self, root: Path, csv_path: Path, labeled: bool = True):
        self.root, self.labeled = root, labeled
        with csv_path.open(newline="", encoding="utf-8-sig") as f:
            self.rows = list(csv.DictReader(f))
        # Cache the tiny 28x28 images in RAM so epochs do not reopen thousands of PNGs.
        images = []
        for row in self.rows:
            with Image.open(root / row["image_path"]) as im:
                arr = preprocess_image(im)
            images.append(arr)
        self.images = torch.from_numpy(np.stack(images)[:, None, ...])

    def __len__(self): return len(self.rows)

    def __getitem__(self, i):
        row = self.rows[i]
        x = self.images[i]
        return (x, int(row["label"])) if self.labeled else (x, row["image_id"])

class FashionCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Dropout2d(.15),
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.Conv2d(64, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Dropout2d(.2),
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(64 * 7 * 7, 128), nn.ReLU(), nn.Dropout(.3), nn.Linear(128, 10))

    def extract_embedding(self, x):
        """Return the trained 128-value representation before the class logits."""
        x = torch.flatten(self.features(x), start_dim=1)
        return self.head[2](self.head[1](x))

    def classify_embedding(self, embedding):
        return self.head[4](self.head[3](embedding))

    def forward_with_embedding(self, x):
        x = torch.flatten(self.features(x), start_dim=1)
        embedding = self.head[2](self.head[1](x))
        return self.classify_embedding(embedding), embedding

    def forward(self, x): return self.forward_with_embedding(x)[0]

def supervised_contrastive_loss(embeddings, labels, temperature=0.12):
    """Pull same-category embeddings together and separate other categories."""
    embeddings = F.normalize(embeddings, dim=1)
    similarities = embeddings @ embeddings.T / temperature
    batch_size = labels.shape[0]
    not_self = ~torch.eye(batch_size, dtype=torch.bool, device=labels.device)
    positives = (labels[:, None] == labels[None, :]) & not_self
    logits = similarities - similarities.max(dim=1, keepdim=True).values.detach()
    log_denominator = torch.logsumexp(logits.masked_fill(~not_self, -torch.inf), dim=1, keepdim=True)
    log_probabilities = logits - log_denominator
    positive_count = positives.sum(dim=1)
    valid = positive_count > 0
    if not valid.any():
        return embeddings.sum() * 0.0
    mean_positive_log_prob = (log_probabilities * positives).sum(dim=1) / positive_count.clamp_min(1)
    return -mean_positive_log_prob[valid].mean()

def metrics(y_true, y_pred):
    cm = np.zeros((10, 10), dtype=np.int64)
    for a, b in zip(y_true, y_pred): cm[int(a), int(b)] += 1
    tp = np.diag(cm).astype(float)
    precision = tp / np.maximum(cm.sum(0), 1)
    recall = tp / np.maximum(cm.sum(1), 1)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return {"accuracy": float(tp.sum() / max(cm.sum(), 1)), "macro_precision": float(precision.mean()),
            "macro_recall": float(recall.mean()), "macro_f1": float(f1.mean()), "confusion_matrix": cm.tolist(),
            "per_class": {str(i): {"precision": float(precision[i]), "recall": float(recall[i]), "f1": float(f1[i]), "support": int(cm[i].sum())} for i in range(10)}}

def evaluate(model, loader, device):
    model.eval(); ys, ps, total_loss = [], [], 0.0; loss_fn = nn.CrossEntropyLoss()
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device); logits = model(x)
            total_loss += loss_fn(logits, y).item() * len(y); ys.extend(y.cpu().tolist()); ps.extend(logits.argmax(1).cpu().tolist())
    return total_loss / max(len(loader.dataset), 1), metrics(ys, ps)

def retrieval_metrics(model, loader, device, ks=(1, 5)):
    """Measure whether a dev image retrieves another image of the same class."""
    model.eval(); vectors, labels = [], []
    with torch.inference_mode():
        for x, y in loader:
            _, embedding = model.forward_with_embedding(x.to(device))
            vectors.append(F.normalize(embedding, dim=1).cpu())
            labels.append(y.cpu())
    vectors, labels = torch.cat(vectors), torch.cat(labels)
    similarities = vectors @ vectors.T
    similarities.fill_diagonal_(-torch.inf)
    max_k = min(max(ks), max(1, len(labels) - 1))
    neighbors = similarities.topk(max_k, dim=1).indices
    same_class = labels[neighbors] == labels[:, None]
    result = {}
    for k in ks:
        used_k = min(k, max_k)
        result[f"recall_at_{k}"] = float(same_class[:, :used_k].any(dim=1).float().mean())
    return result

def main():
    ap = argparse.ArgumentParser(description="Huấn luyện CNN phân loại 10 lớp trang phục")
    ap.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "raw")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "artifacts")
    ap.add_argument("--epochs", type=int, default=20); ap.add_argument("--batch-size", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--metric-weight", type=float, default=0.15, help="Trọng số loss học đặc trưng cùng danh mục")
    ap.add_argument("--temperature", type=float, default=0.12, help="Temperature cho supervised contrastive loss")
    args = ap.parse_args(); random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    train = CsvImages(args.data, args.data / "train.csv"); dev = CsvImages(args.data, args.data / "dev.csv")
    test = CsvImages(args.data, args.data / "test.csv", labeled=False)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_loader = DataLoader(train, batch_size=args.batch_size, shuffle=True, num_workers=0)
    dev_loader = DataLoader(dev, batch_size=args.batch_size, shuffle=False, num_workers=0)
    model = FashionCNN().to(device)
    counts = np.bincount([int(r["label"]) for r in train.rows], minlength=10)
    weights = len(train) / (10 * np.maximum(counts, 1))
    loss_fn = nn.CrossEntropyLoss(weight=torch.tensor(weights, dtype=torch.float32, device=device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    best_f1 = -1.0; patience, stale = 5, 0; history = []
    for epoch in range(1, args.epochs + 1):
        model.train(); running = 0.0; running_class = 0.0; running_metric = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device); optimizer.zero_grad(set_to_none=True)
            logits, embedding = model.forward_with_embedding(x)
            class_loss = loss_fn(logits, y)
            metric_loss = supervised_contrastive_loss(embedding, y, args.temperature)
            loss = class_loss + args.metric_weight * metric_loss
            loss.backward(); optimizer.step()
            running += loss.item() * len(y); running_class += class_loss.item() * len(y); running_metric += metric_loss.item() * len(y)
        dev_loss, dev_metrics = evaluate(model, dev_loader, device)
        retrieval = retrieval_metrics(model, dev_loader, device)
        row = {"epoch": epoch, "train_loss": running / len(train), "train_class_loss": running_class / len(train), "train_metric_loss": running_metric / len(train), "dev_loss": dev_loss, **{k: dev_metrics[k] for k in ("accuracy", "macro_precision", "macro_recall", "macro_f1")}, **retrieval}
        history.append(row); print(json.dumps(row, ensure_ascii=False))
        if dev_metrics["macro_f1"] > best_f1:
            best_f1, stale = dev_metrics["macro_f1"], 0
            torch.save({"state_dict": model.cpu().state_dict(), "labels": LABELS, "input_size": [28, 28], "channels": 1, "embedding_dim": 128, "training_objective": "cross_entropy+supervised_contrastive", "metric_weight": args.metric_weight}, args.out / "fashion_cnn.pt")
            model.to(device)
            (args.out / "dev_metrics.json").write_text(json.dumps(dev_metrics, ensure_ascii=False, indent=2), encoding="utf-8")
            (args.out / "retrieval_metrics.json").write_text(json.dumps(retrieval, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            stale += 1
            if stale >= patience: break
    (args.out / "history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    ckpt = torch.load(args.out / "fashion_cnn.pt", map_location=device, weights_only=False); model.load_state_dict(ckpt["state_dict"]); model.eval()
    predictions = []
    with torch.no_grad():
        for x, image_ids in DataLoader(test, batch_size=args.batch_size, shuffle=False):
            for image_id, pred in zip(image_ids, model(x.to(device)).argmax(1).cpu().tolist()): predictions.append({"image_id": image_id, "predicted_label": pred})
    with (args.out / "test_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["image_id", "predicted_label"]); writer.writeheader(); writer.writerows(predictions)
    print(f"Best dev macro-F1={best_f1:.4f}; artifacts: {args.out}")

if __name__ == "__main__": main()
