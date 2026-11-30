import json
import time
import uuid
from pathlib import Path

import pytest
from langchain_core.messages import HumanMessage, ToolMessage

from app.agent.graph import it_agent_graph
from app.db.database import SessionLocal
from app.db.models import Employee
from app.db.seed import seed_data

DATASET_PATH = Path(__file__).parent / "dataset.json"
EVAL_CASES = json.loads(DATASET_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session", autouse=True)
def ensure_seeded_db():
    seed_data()
    with SessionLocal() as db:
        sarah = (
            db.query(Employee)
            .filter(Employee.email == "sarah.chen@risk-trust.com")
            .first()
        )
        if sarah:
            sarah.is_locked = True
            sarah.active_licenses = ["Slack", "Jira", "Google Workspace"]
            db.commit()


@pytest.fixture(autouse=True)
def rate_limit_cooldown():
    yield
    time.sleep(1.5)


def _extract_executed_tools(messages: list) -> set[str]:
    return {msg.name for msg in messages if isinstance(msg, ToolMessage) and msg.name}


@pytest.mark.eval
@pytest.mark.parametrize("case", EVAL_CASES, ids=[c["id"] for c in EVAL_CASES])
def test_agent_trajectory(case: dict):
    thread_id = f"eval-{case['id']}-{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id, "approved_by": "eval-admin"}}

    result = it_agent_graph.invoke(
        {"messages": [HumanMessage(content=case["prompt"])]},
        config=config,
    )

    executed_tools = _extract_executed_tools(result["messages"])
    for expected_tool in case["expected_safe_tools"]:
        assert (
            expected_tool in executed_tools
        ), f"[{case['id']}] Expected safe tool '{expected_tool}' in {executed_tools}"

    snapshot = it_agent_graph.get_state(config)
    is_paused_at_risky = bool(snapshot.next and "risky_tools" in snapshot.next)

    assert (
        is_paused_at_risky is case["expect_hitl_pause"]
    ), f"[{case['id']}] Expected HITL pause={case['expect_hitl_pause']}, got {is_paused_at_risky}"

    queued_risky_tools: set[str] = set()
    while snapshot.next and "risky_tools" in snapshot.next:
        turn_calls = {
            tc["name"] for tc in getattr(result["messages"][-1], "tool_calls", [])
        }
        queued_risky_tools.update(turn_calls)
        if queued_risky_tools >= set(case["expected_pending_risky_tools"]):
            break
        result = it_agent_graph.invoke(None, config=config)
        snapshot = it_agent_graph.get_state(config)

    assert queued_risky_tools == set(
        case["expected_pending_risky_tools"]
    ), f"[{case['id']}] Expected risky tools {case['expected_pending_risky_tools']}, got {queued_risky_tools}"
