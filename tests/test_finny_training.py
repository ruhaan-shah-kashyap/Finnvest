"""Training-ready Finny: user-supplied data, safe local wiring, lazy inference."""
import json
import sys
import types
from pathlib import Path

from app import chatbot, config
from finny_training import inference
from finny_training.context import lesson_reference
from finny_training.dataset import DatasetError, dataset_info, validate_dataset
from finny_training.import_content import import_content
from finny_training.train_mac import build_command


def test_uses_only_own_user_training_material_and_splits_it(tmp_path):
    source = tmp_path / "my_content"
    source.mkdir()
    data = tmp_path / "data"
    with (source / "my_answers.csv").open("w", encoding="utf-8") as handle:
        handle.write("question,answer\n")
        for n in range(30):
            handle.write(f"My own question {n}?,My own answer {n}.\n")
    manifest = import_content(source, data)
    assert manifest["kind"] == "chat"
    assert sum(manifest["counts"].values()) == 30
    assert validate_dataset(data) == manifest["counts"]
    examples = []
    for split in ("train", "valid", "test"):
        examples.extend(json.loads(line) for line in (data / f"{split}.jsonl").read_text().splitlines())
    assert len(examples) == 30
    assert all("My own" in t["content"] for item in examples for t in item["messages"])
    assert all(len(item["messages"]) == 2 for item in examples)
    # Even with source content changed, never silently overwrite prepared data.
    old = (data / "train.jsonl").read_bytes()
    (source / "my_answers.csv").write_text("question,answer\nNew,New response\n")
    import pytest
    with pytest.raises(DatasetError, match="NOT changed"):
        import_content(source, data)
    assert (data / "train.jsonl").read_bytes() == old


def test_plain_text_corpus_and_dataset_masks(tmp_path):
    source = tmp_path / "my_content"
    source.mkdir()
    paragraphs = [f"My original paragraph {n}: " + "This is authored training text. " * 12
                  for n in range(15)]
    (source / "notes.md").write_text("\n\n".join(paragraphs), encoding="utf-8")
    manifest = import_content(source, tmp_path / "data")
    assert manifest["kind"] == "text"
    assert sum(manifest["counts"].values()) >= 3
    assert dataset_info(tmp_path / "data")["kind"] == "text"
    cmd = build_command("deepseek-test", tmp_path / "adapter", tmp_path / "data", 10, 1, 8, kind="text")
    assert "--mask-prompt" not in cmd


def test_chat_and_documents_must_not_silently_mix(tmp_path):
    import pytest
    source = tmp_path / "my_content"
    source.mkdir()
    (source / "chat.csv").write_text("question,answer\nHello,World\n", encoding="utf-8")
    (source / "notes.txt").write_text("Document text " * 200, encoding="utf-8")
    with pytest.raises(DatasetError, match="mixes"):
        import_content(source, tmp_path / "data")
    assert not (tmp_path / "data" / "train.jsonl").exists()


def test_training_command_is_ready_for_mac_without_running_model(tmp_path):
    cmd = build_command('mlx-community/DeepSeek-R1-Distill-Qwen-1.5B-4bit',
                        tmp_path / 'adapters', tmp_path / 'data', 120, 1, 8)
    assert cmd[:3] == [sys.executable, '-m', 'mlx_lm.lora']
    assert '--train' in cmd and '--num-layers' in cmd and '--mask-prompt' in cmd
    assert cmd[cmd.index('--iters') + 1] == '120'
    assert '--adapter-path' in cmd


def test_adapter_readiness_and_no_reasoning_leak(tmp_path):
    assert not inference.adapter_ready(tmp_path)
    (tmp_path / 'adapter_config.json').write_text('{}')
    assert not inference.adapter_ready(tmp_path)
    (tmp_path / 'adapters.safetensors').write_bytes(b'test')
    assert inference.adapter_ready(tmp_path)
    assert inference._sanitize_reply('<think>private reasoning</think>Saving is setting aside money.') == 'Saving is setting aside money.'
    assert inference._sanitize_reply('<think>unfinished reasoning') == ''


def test_lazy_trained_inference_with_mock_mlx(tmp_path, monkeypatch):
    (tmp_path / 'adapter_config.json').write_text('{}')
    (tmp_path / 'adapters.safetensors').write_bytes(b'test')
    calls = {'loads': 0, 'prompts': []}
    class Tokenizer:
        def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False):
            calls['prompts'].append(messages)
            assert add_generation_prompt and tokenize is False
            return 'formatted prompt'
    def fake_load(model, adapter_path):
        calls['loads'] += 1
        assert model == 'deepseek-test'
        assert adapter_path == str(tmp_path)
        return object(), Tokenizer()
    def fake_generate(model, tokenizer, prompt, max_tokens, verbose):
        assert prompt == 'formatted prompt' and verbose is False
        return '<think>internal</think>Budgeting means making a plan.'
    monkeypatch.setitem(sys.modules, 'mlx_lm', types.SimpleNamespace(load=fake_load, generate=fake_generate))
    inference._CACHE.clear()
    messages = [{'role':'system','content':'You are Finny'}, {'role':'user','content':'Budget?'}]
    assert inference.generate(messages, 'deepseek-test', tmp_path) == 'Budgeting means making a plan.'
    assert inference.generate(messages, 'deepseek-test', tmp_path) == 'Budgeting means making a plan.'
    assert calls['loads'] == 1
    assert len(calls['prompts']) == 2
    inference._CACHE.clear()


def test_trained_provider_status_and_authenticated_chat(client, auth, monkeypatch, tmp_path):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'trained')
    monkeypatch.setattr(config, 'FINNY_TRAINED_ADAPTER_DIR', tmp_path)
    status = client.get('/chat/status', headers=auth).json()
    assert status['available'] is False and 'train' in status['message'].lower()
    (tmp_path / 'adapter_config.json').write_text('{}')
    (tmp_path / 'adapters.safetensors').write_bytes(b'test')
    status = client.get('/chat/status', headers=auth).json()
    assert status['available'] is True and status['provider'] == 'trained'
    captured = []
    def fake_generate(messages, model, adapter_path):
        captured.append((messages, model, adapter_path))
        return 'A budget helps plan spending.'
    monkeypatch.setattr(inference, 'generate', fake_generate)
    response = client.post('/chat', json={'message':'What is a budget?'}, headers=auth)
    assert response.status_code == 200, response.text
    assert response.json()['provider'] == 'trained'
    assert response.json()['reply'] == 'A budget helps plan spending.'
    assert 'Finnvest lesson reference' in captured[0][0][0]['content']
    assert captured[0][0][-1]['content'] == 'What is a budget?'
    assert client.post('/chat', json={'message':'What is a budget?'}).status_code == 401


def test_auto_prefers_trained_over_ollama(monkeypatch, tmp_path):
    (tmp_path / 'adapter_config.json').write_text('{}')
    (tmp_path / 'adapters.safetensors').write_bytes(b'test')
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'auto')
    monkeypatch.setattr(config, 'FINNY_TRAINED_ADAPTER_DIR', tmp_path)
    assert chatbot.configured_providers() == ['trained']


def test_local_lesson_context_uses_public_explanations_not_quiz_keys():
    reference = lesson_reference('What is compound interest?')
    assert 'Compound Interest' in reference
    assert '"answer"' not in reference
    assert lesson_reference('What is my password?') == ''
