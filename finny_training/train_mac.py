"""One-command MLX-LM LoRA fine-tuning on an Apple Silicon Mac.

The default base is a DeepSeek-produced open-weight distilled model, not a
proprietary Claude or ChatGPT model. The base weights are downloaded by MLX-LM.
"""
from __future__ import annotations

import argparse
import importlib.util
import platform
import subprocess
import sys
from pathlib import Path

from .dataset import DATA, DatasetError, dataset_info

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "mlx-community/DeepSeek-R1-Distill-Qwen-1.5B-4bit"
DEFAULT_ADAPTERS = ROOT / "finny_training" / "adapters" / "finny"


def build_command(model: str, adapter_path: Path, data: Path, iters: int, batch_size: int, num_layers: int, kind: str = "chat") -> list[str]:
    if iters < 1 or batch_size < 1 or num_layers < 1:
        raise ValueError("iters, batch size and number of layers must be positive")
    command = [sys.executable, "-m", "mlx_lm.lora", "--model", model,
               "--train", "--data", str(data), "--adapter-path", str(adapter_path),
               "--iters", str(iters), "--batch-size", str(batch_size),
               "--num-layers", str(num_layers)]
    if kind == "chat":
        command.append("--mask-prompt")
    elif kind != "text":
        raise ValueError("Unknown dataset kind (expected chat or text)")
    return command


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune Finny on Apple Silicon using MLX-LM LoRA")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--adapter-path", type=Path, default=DEFAULT_ADAPTERS)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--iters", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--num-layers", type=int, default=8)
    parser.add_argument("--dry-run", action="store_true", help="Print command without requiring a Mac or MLX")
    args = parser.parse_args()
    try:
        info = dataset_info(args.data)
    except (DatasetError, OSError) as exc:
        parser.error(f"YOUR training dataset is missing or invalid: {exc}\n"
                     "Put your files in finny_training/my_content and run "
                     "python -m finny_training.import_content")
    counts = info["counts"]
    cmd = build_command(args.model, args.adapter_path, args.data, args.iters,
                        args.batch_size, args.num_layers, kind=info["kind"])
    print(f"Using YOUR {info['kind']} dataset: {counts}. Base model: {args.model}", flush=True)
    print("Training command:", " ".join(cmd), flush=True)
    if args.dry_run:
        return
    if sys.platform != "darwin" or platform.machine() != "arm64":
        parser.error("This trainer requires an Apple Silicon Mac (M1 or newer). See the training guide.")
    if importlib.util.find_spec("mlx_lm") is None:
        parser.error("Install optional MLX dependencies: python -m pip install -r requirements-finny-mac.txt")
    args.adapter_path.mkdir(parents=True, exist_ok=True)
    print("Downloading the base model if needed, then fine-tuning. This may take a while.", flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)
    from .inference import adapter_ready
    if not adapter_ready(args.adapter_path):
        parser.error("Training command exited, but no complete adapter was found. Inspect the MLX output.")
    print("Finny adapter saved! Restart Finnvest; auto mode will now prefer the trained model.")
    print("Next: python -m finny_training.evaluate --limit 10")


if __name__ == "__main__":
    main()
