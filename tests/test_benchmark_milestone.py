from backend.app.api.benchmark_routes import summarize, aggregate, Case
import pytest
from pydantic import ValidationError

def test_summary():
    assert summarize([])['mean'] is None  # Missing observations are not zeros
    assert summarize([1,3])['mean']==2
    assert summarize([1])['sd'] is None

def test_failure_exclusion():
    rows=[{'model':'a','judge_model':'b','scores':None},{'model':'a','judge_model':'b','scores':{'relevance':{'score':4}}}]
    result=aggregate(rows)[0]
    assert result['attempted']==2 and result['scored']==1
    assert result['metrics']['relevance']['mean']==4

def test_transcript_pair():
    with pytest.raises(ValidationError): Case(question='test',transcript='x')
