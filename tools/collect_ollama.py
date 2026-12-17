"""Read only local Ollama metadata. No model pull, download or inference."""
import json, sys, datetime, platform, re, urllib.request, subprocess, shutil
from pathlib import Path
def collect(read):
    out={'captured_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':platform.python_version(),'scope':'current local inventory only'}
    if shutil.which('ollama'):
        proc=subprocess.run(['ollama','--version'],capture_output=True,text=True,timeout=10)
        out['cli']=(proc.stdout or proc.stderr).strip()
    out['server_version']=read('version')['version']
    out['models']=[]
    for m in read('tags')['models']:
        name=m.get('name') or m.get('model')
        if name not in ('llama3.2:3b','llama3.1:8b','llama3.1:8b-instruct'):continue
        digest=m.get('digest','')
        out['models'].append({'tag':name,'digest':digest,'full_digest':bool(re.fullmatch(r'(sha256:)?[a-fA-F0-9]{64}',digest)),'size_bytes':m.get('size'),'quantization':(m.get('details') or {}).get('quantization_level')})
    out['has_3b_pin']=any(x['tag']=='llama3.2:3b' and x['full_digest'] for x in out['models'])
    return out
class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):raise ValueError('Refusing redirect')
def read(path):
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalOnly())
    with op.open('http://127.0.0.1:11434/api/'+path,timeout=5) as response:return json.load(response)
if __name__=='__main__':
    try:data=collect(read)
    except Exception as e:sys.exit('Local Ollama is unavailable or not responding. Open the Ollama app, then retry. '+str(e))
    output=Path('ollama_evidence_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
    with output.open('x') as f:json.dump(data,f,indent=2)
    print(output.resolve());print(json.dumps(data,indent=2))
    if not data['has_3b_pin']:print('No full digest for llama3.2:3b. Keep this record and report the missing tag.')
