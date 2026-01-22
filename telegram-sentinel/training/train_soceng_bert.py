import json
from dataclasses import dataclass
from typing import List, Dict

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
from tqdm import tqdm


MODEL_NAME = "DeepPavlov/rubert-base-cased"
LABELS = [
    "normal",
    "social_engineering",
    "bank_fraud",
    "tech_support_scam",
    "urgent_family_scam",
]
LABEL2ID = {l: i for i, l in enumerate(LABELS)}
ID2LABEL = {i: l for l, i in LABEL2ID.items()}


@dataclass
class TextExample:
    text: str
    label_id: int


class SocEngDataset(Dataset):
    def __init__(self, path: str, tokenizer: AutoTokenizer, max_len: int = 256):
        self.examples: List[TextExample] = []
        self.tokenizer = tokenizer
        self.max_len = max_len

        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                obj: Dict = json.loads(line)
                label = obj.get("label", "normal")
                if label not in LABEL2ID:
                    continue
                text = obj.get("text", "").strip()
                if not text:
                    continue
                self.examples.append(TextExample(text=text, label_id=LABEL2ID[label]))

    def __len__(self):
        return len(self.examples)

    def __getitem__(self, idx):
        ex = self.examples[idx]
        encoded = self.tokenizer(
            ex.text,
            padding="max_length",
            truncation=True,
            max_length=self.max_len,
            return_tensors="pt",
        )
        item = {k: v.squeeze(0) for k, v in encoded.items()}
        item["labels"] = torch.tensor(ex.label_id, dtype=torch.long)
        return item


def train(
    train_path: str,
    val_path: str,
    output_dir: str = "soceng_rubert",
    epochs: int = 3,
    batch_size: int = 16,
    lr: float = 2e-5,
):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(LABELS),
        id2label=ID2LABEL,
        label2id=LABEL2ID,
    ).to(device)

    train_ds = SocEngDataset(train_path, tokenizer)
    val_ds = SocEngDataset(val_path, tokenizer)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size)

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    total_steps = len(train_loader) * epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(0.1 * total_steps),
        num_training_steps=total_steps,
    )

    best_val_acc = 0.0

    for epoch in range(epochs):
        model.train()
        total_loss = 0.0
        for batch in tqdm(train_loader, desc=f"Epoch {epoch+1}/{epochs}"):
            batch = {k: v.to(device) for k, v in batch.items()}
            optimizer.zero_grad()
            out = model(**batch)
            loss = out.loss
            loss.backward()
            optimizer.step()
            scheduler.step()
            total_loss += loss.item()

        avg_loss = total_loss / max(1, len(train_loader))
        print(f"Epoch {epoch+1}: train loss = {avg_loss:.4f}")

        # Валидация
        model.eval()
        correct = 0
        total = 0
        with torch.no_grad():
            for batch in val_loader:
                labels = batch["labels"].to(device)
                batch = {k: v.to(device) for k, v in batch.items()}
                out = model(**batch)
                preds = out.logits.argmax(dim=-1)
                correct += (preds == labels).sum().item()
                total += labels.size(0)

        val_acc = correct / max(1, total)
        print(f"Epoch {epoch+1}: val acc = {val_acc:.4f}")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            print(f"Saving best model to {output_dir} (acc={best_val_acc:.4f})")
            model.save_pretrained(output_dir)
            tokenizer.save_pretrained(output_dir)


if __name__ == "__main__":
    # Пример запуска:
    # python train_soceng_bert.py
    train_path = "training_data/train.jsonl"
    val_path = "training_data/val.jsonl"
    train(train_path, val_path)

