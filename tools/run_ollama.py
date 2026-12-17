"""Start TalentMatch with the local 3B model. Never install, pull or replace a model."""
import datetime, os, sys, json, webbrowser, threading
from pathlib import Path
from collect_ollama import collect, read
def main():
    root=Path(__file__).resolve().parents[1]
    os.chdir(root)
    try:
        meta=collect(read)
    except Exception as exc:
        sys.exit("Cannot reach local Ollama. Open the Ollama app on your Mac and try again. "+str(exc))
    model='llama3.2:3b'
    meta['models']=[item for item in meta['models'] if item['tag']==model]
    if not meta['models']:
        sys.exit("The required local model is missing. Run: ollama pull llama3.2:3b\nThen repeat: python3 tools/run_ollama.py")
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    target=Path('ollama_evidence_'+stamp+'.json')
    with target.open('x',encoding='utf-8') as f: json.dump(meta,f,indent=2)
    print(json.dumps(meta,indent=2),flush=True)
    print('Local inventory saved in',target,flush=True)
    if not meta['has_3b_pin']:print('Full model digest unavailable. This run has no verified pin.')
    os.environ.update(MATCHING_DATASET='expanded',MATCHING_LLM='ollama',OLLAMA_MODEL=model,OLLAMA_URL='http://127.0.0.1:11434/api/generate')
    sys.path.insert(0,str(root))
    from job_seeker_interface.server import Handler,ThreadingHTTPServer
    for port in range(8000,8011):
        try:
            server=ThreadingHTTPServer(('127.0.0.1',port), Handler)
            break
        except OSError:continue
    else:sys.exit('No free local port from 8000 to 8010. Stop an older demo before retrying.')
    url='http://127.0.0.1:%s/seeker'%port
    print('Open',url,'and select Jordan Lee. Check for ollama:llama3.2:3b after requesting results. Ctrl+C stops the app.',flush=True)
    if sys.platform=='darwin':threading.Timer(0.5,lambda:webbrowser.open(url)).start()
    with server:
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
