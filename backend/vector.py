from . import VAR
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

options = ort.SessionOptions()
options.intra_op_num_threads = 2
model = ort.InferenceSession(
    str(VAR / "model_quantized.onnx"), options, providers=["CPUExecutionProvider"]
)
tokenizer = Tokenizer.from_file(str(VAR / "tokenizer.json"))
tokenizer.enable_truncation(max_length=256)
tokenizer.enable_padding()


def encode(lines):
    batch = tokenizer.encode_batch(lines)
    ids = np.array([x.ids for x in batch], dtype=np.int64)
    inputs = dict(
        input_ids=ids,
        attention_mask=np.array([x.attention_mask for x in batch], dtype=np.int64),
        token_type_ids=np.zeros_like(ids),
    )
    out = model.run(None, {i.name: inputs[i.name] for i in model.get_inputs()})[0][:, 0]
    return out / np.linalg.norm(out, axis=1, keepdims=True)
