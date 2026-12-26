"""Lazy, local-only inference using the adapter created by train_mac.py.

The large optional MLX dependency is imported ONLY when a trained Finny model
is actually selected; the rest of Finnvest remains portable to Windows/Linux.
"""
from __future__ import annotations

import re
import json
import threading
from pathlib import Path

_LOCK = threading.Lock()
_CACHE: dict = {}


def adapter_ready(path: Path) -> bool:
    path = Path(path)
    return (path / "adapter_config.json").is_file() and any(path.glob("*.safetensors"))


def _sanitize_reply(text: str) -> str:
    """Do not show DeepSeek distillation's internal <think> reasoning blocks."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    if "<think>" in text.lower():
        # Unclosed reasoning: do not expose it as a reply.
        text = text[:text.lower().find("<think>")]
    for marker in ("<|im_end|>", "<|endoftext|>", "<|eot_id|>"):
        text = text.replace(marker, "")
    return text.strip()[:6000]


def generate(messages: list[dict], model_id: str, adapter_path: Path, max_tokens: int = 320) -> str:
    if not adapter_ready(adapter_path):
        raise RuntimeError("Finny's training adapter is missing. Run the Mac training command first.")
    metadata = json.loads((Path(adapter_path) / "adapter_config.json").read_text())
    trained_base = metadata.get("model")
    if trained_base and trained_base != model_id:
        raise ValueError(f"Adapter was trained on {trained_base}, but configured model is {model_id}.")
    # MLX and its model cache are not necessarily safe to use concurrently.
    with _LOCK:
        try:
            from mlx_lm import load, generate as mlx_generate
        except ImportError as exc:
            raise RuntimeError("MLX could not initialize: " + str(exc)) from exc
        cache_key = (model_id, str(Path(adapter_path).resolve()))
        if _CACHE.get("key") != cache_key:
            model, tokenizer = load(model_id, adapter_path=str(adapter_path))
            _CACHE.clear()
            _CACHE.update(key=cache_key, model=model, tokenizer=tokenizer)
        model = _CACHE["model"]
        tokenizer = _CACHE["tokenizer"]
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        response = mlx_generate(model, tokenizer, prompt=prompt, max_tokens=max_tokens, verbose=False)
        if not isinstance(response, str):
            raise RuntimeError("The local model returned an unexpected reply format.")
        reply = _sanitize_reply(response)
        if not reply:
            raise RuntimeError("The local model returned no usable answer; try again.")
        return reply
