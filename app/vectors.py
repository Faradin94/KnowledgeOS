from functools import lru_cache

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .db import ROOT


@lru_cache(maxsize=2)
def model(kind=""):
    folder = ROOT / "models" / kind
    t = Tokenizer.from_file(str(folder / "tokenizer.json"))
    t.enable_padding()
    t.enable_truncation(max_length=256)
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 2
    return t, ort.InferenceSession(
        str(folder / "model_quint8_avx2.onnx"), opt, providers=["CPUExecutionProvider"]
    )


def run(texts, kind=""):
    tokenizer, encoder = model(kind)
    tokens = tokenizer.encode_batch(texts)
    inputs = {
        k: np.array([getattr(t, attr) for t in tokens], dtype=np.int64)
        for k, attr in [
            ("input_ids", "ids"),
            ("token_type_ids", "type_ids"),
            ("attention_mask", "attention_mask"),
        ]
    }
    states = encoder.run(None, inputs)[0]
    return states, inputs


def rerank(query, passages):
    states, _ = run([(query, p) for p in passages], "rerank")
    return states.flatten().tolist()


def embed(texts):
    states, inputs = run(texts)
    pooled = (states * inputs["attention_mask"][:, :, None]).sum(axis=1)
    return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9)
