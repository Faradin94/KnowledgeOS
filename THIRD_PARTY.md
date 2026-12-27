# Included third-party assets

The inference files downloaded by `fetch_models.py` are unchanged upstream assets. The generator model used for smoke testing is not included.

| Local location | Upstream and files |
| --- | --- |
| models | [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · tokenizer.json and onnx/model_quint8_avx2.onnx |
| models/rerank | [cross-encoder/ms-marco-MiniLM-L-6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2) · tokenizer.json and onnx/model_quint8_avx2.onnx |

Both model repositories identify Apache 2.0. The license text is bundled as models/LICENSE. Verify bytes from the root with `sha256sum -c models/SHA256SUMS`.

The web bundle includes React, React DOM, scheduler, Lucide icons and Inter. Their distribution notices are in docs/licenses. Python dependencies and Node build tools are listed in requirements.txt and web/package-lock.json. They are installed separately. Review the terms for each component, particularly [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html), before redistribution or commercial deployment.
