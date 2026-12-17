"""Candidate safeguards for D4 and D6, using synthetic model responses."""
import pytest
import llm_model_service as model
from job_seeker_interface.server import dispatch
from matching_service.a4_process_and_rank_matching_results import filter_supported_matches
from matching_service.a6_monitor_and_support_platform_operations import status_history


@pytest.fixture(autouse=True)
def expanded(monkeypatch, tmp_path):
    monkeypatch.setenv('MATCHING_DATASET', 'expanded')
    monkeypatch.setenv('MATCHING_PROFILE_STORE', str(tmp_path / 'profiles.json'))
    monkeypatch.setenv('MATCHING_LLM', 'ollama')


@pytest.mark.parametrize('hits,score,keep', [(1, 53, True), (1, 54, False),
                                            (2, 77, True), (2, 78, False), (3, 100, True)])
def test_support_limit(hits, score, keep):
    required = ['SQL', 'Excel', 'Power BI']
    row = dict(job_id='example', score=score, evidence='Relevant experience')
    checked = filter_supported_matches([row], [dict(job_id='example', requirements=required)],
                                       dict(skills=required[:hits]))
    assert checked['matches'] == ([row] if keep else [])


def test_inflated_partial_match(monkeypatch):
    seen = []
    def reply(request):
        rows = [model._offline_score(request['candidate'], job) for job in request['jobs']]
        for row in rows:
            if row['job_id'] == 'J016':
                seen.append(True)
                row.update(score=98, evidence='Excellent match based on all required skills.')
        return rows
    monkeypatch.setattr(model, '_ask_ollama', reply)
    code, data = dispatch('POST', '/api/v1/recommendations', dict(job_seeker_id='JS-001', max_results=3))
    assert code == 200 and seen and data['model'].startswith('ollama:')
    assert [r['job_id'] for r in data['recommendations']] == ['J001', 'J003', 'J013']


def test_mixed_employer(monkeypatch):
    calls = []
    def reply(request):
        calls.append(True)
        if len(calls) == 1:
            return [model._offline_score(request['candidate'], j) for j in request['jobs']]
        return None
    monkeypatch.setattr(model, '_ask_ollama', reply)
    code, data = dispatch('POST', '/api/v1/candidate-recommendations', dict(job_id='J001', max_results=3))
    assert code == 200 and data['model'] == 'mixed' and not data['recommendations']
    assert data['evaluation_warning'] == 'mixed_scoring_models'
    assert status_history(data['request_id'])[-1]['failure_category'] == 'mixed_scoring_models'


@pytest.mark.parametrize("change", [
    "valid", "duplicate_id", "missing_job", "over_100", "empty_evidence", "boolean_score"
])
def test_model_response_validation(change):
    rows = [
        {"job_id": "J001", "score": 100, "evidence": "Python"},
        {"job_id": "J002", "score": 0, "evidence": "No overlap"},
    ]
    if change == "missing_job":
        rows.pop()
    elif change != "valid":
        rows[1].update({
            "duplicate_id": {"job_id": "J001"},
            "over_100": {"score": 101},
            "empty_evidence": {"evidence": ""},
            "boolean_score": {"score": True},
        }[change])
    assert model._valid(rows, {"J001", "J002"}) is (change == "valid")
