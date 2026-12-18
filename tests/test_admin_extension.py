import pytest
from matching_service import admin
from matching_service import a6_monitor_and_support_platform_operations as a6
from job_seeker_interface.server import dispatch

@pytest.fixture(autouse=True)
def config(monkeypatch,tmp_path):
    monkeypatch.setenv('MATCHING_ADMIN_TOKEN','test-secret')
    monkeypatch.setenv('MATCHING_ADMIN_DB',str(tmp_path/'audit.sqlite3'))

def call(method,path,body=None,token='Bearer test-secret'):
    return admin.handle(method,'/admin-api/'+path,body or {},token)

def test_PV_01_policy_enforcement():
    p=dict(admin.DEFAULT,allow_seeker_matching=False)
    assert call('POST','policy',p)[0]==200
    assert dispatch('POST','/api/v1/recommendations',{})[0]==403
    assert call('GET','policy')[1]['policy']==p
    assert call('POST','policy',admin.DEFAULT)[0]==200
    assert not admin.blocked('POST','/api/v1/recommendations')

def test_PV_02_review():
    a6.record_status([{'request_id':'PV-02','stage':'A3','state':'failed','failure_category':'request_too_large'}])
    code,result=call('GET','review')
    assert code==200 and result['records'][0]['data']['request_id']=='PV-02'
    assert result['records'][0]['data']['failure_category']=='request_too_large'

def test_PV_03_authorized_persistent_audit():
    import subprocess,sys,json
    a6.record_data_access('JS-001','matching request',['skills'])
    assert call('GET','audit',token='wrong')[0]==403
    output=subprocess.check_output([sys.executable,'-c',"from matching_service import admin; import json; print(json.dumps(admin.handle('GET','/admin-api/audit',{},'Bearer test-secret')))"],text=True)
    code,result=json.loads(output)
    assert code==200
    assert any(r['kind']=='data_access' and r['data']['fields']==['skills'] for r in result['records'])
    assert any(r['kind']=='admin_access' and r['data']['outcome']=='denied' for r in result['records'])
