"""No-network readiness check for user-supplied training assets and local adapter."""
from __future__ import annotations

import importlib.util
import platform
import sys

from .dataset import DATA, DatasetError, dataset_info
from .inference import adapter_ready


def main() -> None:
    from app import config
    print("Finny: bring your own training content")
    try:
        info = dataset_info(DATA)
    except (OSError, DatasetError) as exc:
        print("  Your dataset is missing or invalid:", exc)
        print("  Put your materials in finny_training/my_content/, then run:")
        print("    python -m finny_training.import_content")
        sys.exit(1)
    counts = info["counts"]
    print(f"  Dataset: {info['kind']} | train={counts['train']}, valid={counts['valid']}, test={counts['test']}")
    print("  Apple Silicon Mac:", sys.platform == "darwin" and platform.machine() == "arm64")
    print("  MLX-LM installed:", importlib.util.find_spec("mlx_lm") is not None)
    print("  Trained adapter present:", adapter_ready(config.FINNY_TRAINED_ADAPTER_DIR))
    print("  Selected provider:", config.FINNY_PROVIDER)
    if not adapter_ready(config.FINNY_TRAINED_ADAPTER_DIR):
        print("  Next: run zsh ./TRAIN-FINNY-MAC.command on an Apple Silicon Mac")
    else:
        print("  Next: restart Finnvest and test Finny")


if __name__ == "__main__":
    main()
