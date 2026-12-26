"""Bounded local inference for hosts without a paid model endpoint."""

import hashlib
import json
import os
import tempfile
from pathlib import Path
from threading import Lock

import httpx

MODEL = "LiquidAI/LFM2.5-350M-Q4_K_M"
SOURCE = "https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/resolve/657e078c94084481950a2d555a941481f715536b/LFM2.5-350M-Q4_K_M.gguf"
SHA = "7e6f72643caafc9a68256686638c4d7916f2cec76d1df478d4c3ddcd95a6aed4"
lock = Lock()
_model = None


def verified(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == SHA


def weights():
    path = Path(
        os.environ.get(
            "GENIE_WEIGHTS", str(Path(tempfile.gettempdir()) / f"{SHA}.gguf")
        )
    )
    if path.is_file() and verified(path):
        return path
    if "GENIE_WEIGHTS" in os.environ:
        raise ValueError("Invalid weights")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        target = Path(tmp.name)
        try:
            with httpx.stream(
                "GET", SOURCE, follow_redirects=True, timeout=35, trust_env=False
            ) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(1024 * 1024):
                    if tmp.tell() + len(chunk) > 229312224:
                        raise ValueError("Unexpected model size")
                    tmp.write(chunk)
            tmp.close()
            if not verified(target):
                raise ValueError("Invalid weights")
            target.replace(path)
        finally:
            tmp.close()
            target.unlink(missing_ok=True)
    return path


def infer(message, tool):
    global _model
    if not lock.acquire(timeout=10):
        raise TimeoutError()
    try:
        from llama_cpp import Llama, LlamaGrammar

        if _model is None:
            _model = Llama(
                model_path=str(weights()),
                n_ctx=2048,
                n_threads=1,
                n_batch=128,
                verbose=False,
            )
        schema = tool["parameters"]
        grammar = LlamaGrammar.from_json_schema(
            json.dumps(
                {
                    "type": "object",
                    "properties": {
                        "name": {"const": tool["name"]},
                        "arguments": {**schema, "additionalProperties": False},
                    },
                    "required": ["name", "arguments"],
                    "additionalProperties": False,
                }
            ),
            verbose=False,
        )
        clean = message.replace("<|", "").replace("|>", "")[:640]
        prompt = (
            "<|im_start|>system\nSelect the search tool and return a JSON call with name and arguments. "
            "Extract exact food, cuisine or restaurant spans only. Omit modifiers, quantity, allergies, diet and price. "
            "If no entity is present use empty arguments. Tool: "
            + json.dumps(tool, ensure_ascii=False)
            + "<|im_end|>\n<|im_start|>user\n"
            + clean
            + "<|im_end|>\n<|im_start|>assistant\n"
        )
        output = _model.create_completion(
            prompt, grammar=grammar, temperature=0, max_tokens=96, stop=["<|im_end|>"]
        )
        call = json.loads(output["choices"][0]["text"])
        if call.get("name") != tool["name"]:
            raise ValueError("Unexpected tool")
        return call["arguments"], output["usage"]
    finally:
        lock.release()
