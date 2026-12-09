import contextlib
import gc
import json
import sys
import traceback

with contextlib.redirect_stdout(sys.stderr):
    import torch
    from qwen_tts import Qwen3TTSModel

    from src.core.constants import QWEN_TTS_LANGUAGES

MODEL_NAME = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
SAMPLE_RATE = 24000


def load_model() -> Qwen3TTSModel:
    has_cuda = torch.cuda.is_available()
    dtype = (
        torch.bfloat16
        if has_cuda and torch.cuda.is_bf16_supported()
        else torch.float16
        if has_cuda
        else torch.float32
    )
    return Qwen3TTSModel.from_pretrained(
        MODEL_NAME,
        device_map="cuda:0" if has_cuda else "cpu",
        dtype=dtype,
    )


class QwenTTSWorker:
    def __init__(self):
        self.model = None

    def unload_model(self):
        self.model = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def generate_speech(self, params):
        options = {
            name: params[name]
            for name in ("temperature", "repetition_penalty", "top_p", "top_k")
            if params.get(name) is not None
        }

        with contextlib.redirect_stdout(sys.stderr), torch.inference_mode():
            if self.model is None:
                self.model = load_model()
            audio, sample_rate = self.model.generate_voice_clone(
                text=params["text"],
                language=QWEN_TTS_LANGUAGES[params["language_id"].lower()],
                ref_audio=params["reference_audio_path"],
                ref_text=params.get("reference_text"),
                x_vector_only_mode=params.get("reference_text") is None,
                **options,
            )

        if sample_rate != SAMPLE_RATE:
            raise RuntimeError(
                f"Unexpected Qwen TTS sample rate: {sample_rate} Hz."
            )
        return torch.as_tensor(audio[0], dtype=torch.float32).unsqueeze(0)


def main():
    worker = QwenTTSWorker()
    for request_line in sys.stdin:
        try:
            request = json.loads(request_line)

            if not isinstance(request, dict):
                raise TypeError("Worker request must be a JSON object.")

            action = request.get("action", "generate")
            if action == "unload":
                worker.unload_model()
                print(json.dumps({"ok": True, "unloaded": True}), flush=True)
                continue
            if action != "generate":
                raise ValueError(f"Unknown worker action: {action!r}")
            
            params = request.get("params")
            output_path = request.get("output_path")

            missing_fields = []
            if params is None:
                missing_fields.append("'params'")
            if output_path is None:
                missing_fields.append("'output_path'")
            if len(missing_fields) > 0:
                raise ValueError(f"Worker request is missing required fields {', '.join(missing_fields)}.")

            if not isinstance(params, dict):
                raise TypeError("Worker request 'params' must be a JSON object.")
            if params.get("text") is None:
                raise ValueError("Worker request 'params' is missing required field 'text'.")

            audio_tensor = worker.generate_speech(params)
            torch.save(audio_tensor, output_path)
            print(json.dumps({"ok": True}), flush=True)

        except Exception as exc:  # noqa: BLE001
            # Keep the worker alive and return inference errors to the caller.
            traceback.print_exc(file=sys.stderr)
            print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}), flush=True)


if __name__ == "__main__":
    main()
