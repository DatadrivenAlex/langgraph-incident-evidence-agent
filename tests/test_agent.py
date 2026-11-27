import pytest
from pydantic import ValidationError

from incident_agent import Query, build_graph, next_step, read_deploys, read_metrics, summarize


def test_trace_routes_elevated_errors_to_deploys():
    trace = list(build_graph().stream({'service': 'catalog'}, stream_mode='updates'))
    assert [next(iter(update)) for update in trace] == ['metrics', 'deploys', 'finish']
    assert trace[-1]['finish']['recommendation'] == 'review-recent-deploy'
    assert 'does not establish cause' in trace[-1]['finish']['reason']


def test_low_volume_does_not_use_second_tool():
    state = build_graph().invoke({'service': 'checkout'})
    assert state['recommendation'] == 'collect-more-data'
    assert list(state['evidence']) == ['metrics']


@pytest.mark.parametrize('fn', [read_metrics, read_deploys])
def test_unknown_service_is_not_a_tool_target(fn):
    with pytest.raises(ValidationError):
        fn.invoke({'service': 'unknown'})


def test_extra_parameters_rejected():
    with pytest.raises(ValidationError):
        Query.model_validate({'service': 'catalog', 'extra': 'unexpected'})


def test_threshold_and_alternative_suggestion():
    state = {'evidence': {'metrics': {'requests': 100, 'errors': 5}}}
    assert next_step(state) == 'deploys'
    assert summarize(state | {'evidence': state['evidence'] | {'deploys': {'minutes_ago': 31}}})[
        'recommendation'] == 'inspect-dependencies'


def test_zero_sample_is_safe():
    state = {'evidence': {'metrics': {'requests': 0, 'errors': 0}}}
    assert next_step(state) == 'finish'
    assert summarize(state)['recommendation'] == 'collect-more-data'
