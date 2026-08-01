# ARGO v0.24 Voice setup

## Better Italian STT

ARGO prefers `ggml-small.bin` when `voice.whisper_model = "small"`.
Models live in `~/.local/share/argo/models/`.

## Neural TTS

ARGO can use the pure-C `qwen_tts` executable in server mode. The default model path is:

`~/.local/share/argo/models/qwen3-tts-0.6b`

When `tts_backend = "auto"`, ARGO starts Qwen3-TTS if both executable and model are available; otherwise it falls back to macOS `say`.

Recommended settings:

```toml
[voice]
whisper_model = "small"
whisper_prompt = "Conversazione in italiano con un assistente chiamato ARGO."
tts_backend = "auto"
tts_executable = "qwen_tts"
tts_model_path = "~/.local/share/argo/models/qwen3-tts-0.6b"
tts_server_port = 8791
tts_speaker = "ryan"
tts_language = "Italian"
tts_instruct = ""
tts_fallback_to_say = true
```
