"""Isolated neural speech process; no changes to Finny's trained answer model."""
import io
import base64
import json
import re
import sys
import tempfile
import shutil
import wave
from pathlib import Path


def clean_text(text):
    text = re.sub(r'\[\[.*?\]\]', '', text, flags=re.S)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'[*#`_]', '', text)
    text = re.sub(r'(?m)^\s*[-•]\s*', '', text)
    return text.strip()


def main():
    import espeakng_loader
    import numpy as np
    from kokoro_onnx import Kokoro
    from kokoro_onnx.config import EspeakConfig
    data = json.loads(sys.stdin.read(30000))
    if data.get('voice') not in {'af_heart', 'am_michael'}:
        raise ValueError('Unknown Finny voice')
    text = clean_text(data['text'][:6000])
    if not text:
        raise ValueError('No speech text')
    folder = Path(__file__).resolve().parents[1] / 'models' / 'finny-voice'
    # Keep library/log output away from the WAV byte stream.
    output = sys.stdout.buffer
    sys.stdout = sys.stderr
    # eSpeak silently rejects long installation paths. Use a short private data copy;
    # symlinks do not work because phonemizer resolves them before initialization.
    with tempfile.TemporaryDirectory(prefix='fv-') as temporary:
        speech_data = Path(temporary) / 'data'
        shutil.copytree(espeakng_loader.get_data_path(), speech_data)
        engine = Kokoro(str(folder / 'kokoro-v1.0.onnx'), str(folder / 'voices-v1.0.bin'),
                        espeak_config=EspeakConfig(data_path=str(speech_data)))
        chunks = [x.strip() for x in re.split(r'(?<=[.!?])\s+|\n+', text) if x.strip()]
        # Sentence cues use actual generated samples, not a guessed speaking speed.
        parts, cues, offset = [], [], 0
        for chunk in chunks:
            samples, rate = engine.create(chunk, voice=data['voice'], speed=1.0, lang='en-us')
            if not len(samples) or not np.isfinite(samples).all():
                raise ValueError('No usable speech')
            cues.append({'start':round(offset / rate, 3), 'end':round((offset + len(samples)) / rate, 3), 'text':chunk})
            pause = np.zeros(int(rate * .13), dtype=np.float32)
            parts.extend([samples, pause]); offset += len(samples) + len(pause)
        samples = np.concatenate(parts)
    if not len(samples) or not np.isfinite(samples).all() or not np.any(samples):
        raise ValueError('Voice produced no usable audio')
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
        wav.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
    output.write(json.dumps({'audio':base64.b64encode(buffer.getvalue()).decode(), 'cues':cues}).encode())


if __name__ == '__main__':
    main()
