import argparse
import os
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification


def export(model_dir: str, out_dir: str, opset: int = 17, max_len: int = 256):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    model.eval()

    # Dummy inputs
    text = "Служба безопасности банка. Назовите код из СМС 1234"
    encoded = tokenizer(
        text,
        padding="max_length",
        truncation=True,
        max_length=max_len,
        return_tensors="pt",
    )

    # Some models don't use token_type_ids; keep it for BERT compatibility
    if "token_type_ids" not in encoded:
        encoded["token_type_ids"] = torch.zeros_like(encoded["input_ids"])

    onnx_file = out_path / "model.onnx"
    torch.onnx.export(
        model,
        (encoded["input_ids"], encoded["attention_mask"], encoded["token_type_ids"]),
        str(onnx_file),
        input_names=["input_ids", "attention_mask", "token_type_ids"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch"},
            "attention_mask": {0: "batch"},
            "token_type_ids": {0: "batch"},
            "logits": {0: "batch"},
        },
        opset_version=opset,
    )

    # Save vocab for Android tokenizer
    vocab = tokenizer.get_vocab()
    # tokenizer vocab is token->id; we need id->token lines
    inv = {i: tok for tok, i in vocab.items()}
    vocab_txt = out_path / "vocab.txt"
    with open(vocab_txt, "w", encoding="utf-8") as f:
        for i in range(len(inv)):
            f.write(inv.get(i, "[UNK]") + "\n")

    # Save labels mapping (optional, but handy)
    labels_json = out_path / "labels.txt"
    id2label = getattr(model.config, "id2label", None) or {}
    with open(labels_json, "w", encoding="utf-8") as f:
        for i in range(model.config.num_labels):
            f.write(f"{i}\t{id2label.get(i, str(i))}\n")

    print(f"Exported: {onnx_file}")
    print(f"Vocab: {vocab_txt}")
    print(f"Labels: {labels_json}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model_dir", required=True, help="Path to fine-tuned HF model dir (e.g. soceng_rubert)")
    p.add_argument("--out_dir", required=True, help="Output dir for ONNX + vocab.txt")
    p.add_argument("--opset", type=int, default=17)
    p.add_argument("--max_len", type=int, default=256)
    args = p.parse_args()

    export(args.model_dir, args.out_dir, opset=args.opset, max_len=args.max_len)

