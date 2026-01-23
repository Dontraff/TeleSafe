import argparse
from pathlib import Path

from onnxruntime.quantization import quantize_dynamic, QuantType


def quantize(model_in: str, model_out: str):
    Path(model_out).parent.mkdir(parents=True, exist_ok=True)
    quantize_dynamic(
        model_input=model_in,
        model_output=model_out,
        weight_type=QuantType.QInt8,
    )
    print(f"Quantized model saved to: {model_out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model_in", required=True)
    p.add_argument("--model_out", required=True)
    args = p.parse_args()
    quantize(args.model_in, args.model_out)

