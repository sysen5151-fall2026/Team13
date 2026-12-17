"""Compare local Ollama inventory with the recorded Mac baseline."""
from pathlib import Path
import json
from collect_ollama import collect, read

def differences(meta, lock):
    expected = lock['model']
    model = next((m for m in meta['models'] if m.get('tag') == expected['tag']), {})
    problems = [k for k in ('tag', 'digest', 'size_bytes', 'quantization') if model.get(k) != expected[k]]
    if meta.get('server_version') != lock['server_version']:
        problems.append('server_version')
    return problems

if __name__ == '__main__':
    lock = json.loads((Path(__file__).resolve().parents[1] / 'ollama-lock.json').read_text(encoding='utf-8'))
    try:
        meta = collect(read)
    except Exception as error:
        raise SystemExit(f'Cannot read local Ollama inventory: {error}')
    diff = differences(meta, lock)
    if diff:
        raise SystemExit('Inventory differs from reference: ' + ', '.join(diff))
    print('Server and model match ollama-lock.json. Inference has not been tested.')
