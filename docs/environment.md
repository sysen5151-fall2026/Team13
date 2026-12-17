# Reference environments

The offline replay used Linux x86-64, CPython 3.12.16 and the test packages in requirements-lock.txt. The runtime uses Python's standard library. The expanded demonstration selects MATCHING_DATASET=expanded. The regression suite starts in standard mode.

The local inference demonstration used macOS, Python 3.12.7, Ollama CLI and server 0.40.17 and llama3.2:3b (Q4_K_M). [The reference inventory](../ollama-lock.json) contains the full digest. The launcher sets OLLAMA_MODEL explicitly to override the historical adapter default. See [README](../README.md) for commands and verification.
