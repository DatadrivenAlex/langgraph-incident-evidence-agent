"""A bounded LangGraph diagnostic workflow over a synthetic status catalog."""
import argparse
import json
from typing import Literal, TypedDict

from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict

Service = Literal['catalog', 'checkout']


class Query(BaseModel):
    model_config = ConfigDict(extra='forbid')
    service: Service


class State(TypedDict, total=False):
    service: Service
    evidence: dict[str, dict]
    recommendation: str
    reason: str


@tool(args_schema=Query)
def read_metrics(service: Service) -> dict:
    """Read the simulated request and error counts for a named service."""
    return {
        'catalog': {'requests': 500, 'errors': 45},
        'checkout': {'requests': 80, 'errors': 2},
    }[service]


@tool(args_schema=Query)
def read_deploys(service: Service) -> dict:
    """Read the synthetic age of the most recent deployment in minutes."""
    return {'catalog': {'minutes_ago': 12}, 'checkout': {'minutes_ago': 1200}}[service]


def gather_metrics(state: State) -> dict:
    return {'evidence': {'metrics': read_metrics.invoke({'service': state['service']})}}


def next_step(state: State) -> Literal['deploys', 'finish']:
    metrics = state['evidence']['metrics']
    if metrics['requests'] >= 100 and metrics['errors'] / metrics['requests'] >= 0.05:
        return 'deploys'
    return 'finish'


def gather_deploys(state: State) -> dict:
    tool_result = read_deploys.invoke({'service': state['service']})
    return {'evidence': {**state['evidence'], 'deploys': tool_result}}


def summarize(state: State) -> dict:
    evidence = state['evidence']
    metrics = evidence['metrics']
    if metrics['requests'] < 100:
        return {'recommendation': 'collect-more-data', 'reason': 'Fewer than 100 requests.'}
    if 'deploys' not in evidence:
        return {'recommendation': 'observe', 'reason': 'Error rate is below the review threshold.'}
    if evidence['deploys']['minutes_ago'] <= 30:
        return {
            'recommendation': 'review-recent-deploy',
            'reason': 'Elevated errors and recent deploy; timing alone does not establish cause.',
        }
    return {'recommendation': 'inspect-dependencies', 'reason': 'No recent deploy in the catalog.'}


def build_graph():
    graph = StateGraph(State)
    graph.add_node('metrics', gather_metrics)
    graph.add_node('deploys', gather_deploys)
    graph.add_node('finish', summarize)
    graph.add_edge(START, 'metrics')
    graph.add_conditional_edges('metrics', next_step)
    graph.add_edge('deploys', 'finish')
    graph.add_edge('finish', END)
    return graph.compile()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('service', choices=['catalog', 'checkout'])
    args = parser.parse_args()
    for step in build_graph().stream(Query(service=args.service).model_dump(), stream_mode='updates'):
        print(json.dumps(step, sort_keys=True))


if __name__ == '__main__':
    main()
