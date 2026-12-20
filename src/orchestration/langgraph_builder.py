
"""LangGraph workflow construction and routing."""

from collections.abc import Callable
from typing import Any

from langgraph.graph import END, START, StateGraph

from src.orchestration.langgraph_state import (
    LangGraphWorkflowState,
)


WorkflowNode = Callable[
    [LangGraphWorkflowState],
    dict[str, Any],
]


class LangGraphWorkflowBuilder:
    """
    Builds the LangGraph execution workflow.

    Workflow:

        START
          |
        PLAN
          |
        ROUTE
          |
        EXECUTE <------+
          |            |
        ROUTE --------+
          |
        FINALIZE
          |
         END

    The builder does not execute agents itself.
    Execution responsibilities are provided through injected nodes.
    """

    def __init__(
        self,
        plan_node: WorkflowNode,
        execute_node: WorkflowNode,
        finalize_node: WorkflowNode,
    ) -> None:
        self.plan_node = plan_node
        self.execute_node = execute_node
        self.finalize_node = finalize_node

    @staticmethod
    def _route_after_plan(
        state: LangGraphWorkflowState,
    ) -> str:
        """
        Decide whether workflow execution can begin.
        """

        if state.get("error"):
            return "finalize"

        if state.get("status") == "failed":
            return "finalize"

        steps = state.get("steps", [])

        if not steps:
            return "finalize"

        return "execute"

    @staticmethod
    def _route_after_execution(
        state: LangGraphWorkflowState,
    ) -> str:
        """
        Decide whether another step should execute.
        """

        if state.get("error"):
            return "finalize"

        if state.get("status") == "failed":
            return "finalize"

        steps = state.get("steps", [])

        current_step_index = state.get(
            "current_step_index",
            0,
        )

        if current_step_index >= len(steps):
            return "finalize"

        return "execute"

    def build(
        self,
        checkpointer: Any | None = None,
    ) -> Any:
        """
        Build and compile the LangGraph workflow.

        Args:
            checkpointer:
                Optional LangGraph checkpointer.
                A persistent checkpointer can be supplied
                later for workflow recovery.

        Returns:
            Compiled LangGraph workflow.
        """

        graph = StateGraph(LangGraphWorkflowState)

        # Register workflow nodes.
        graph.add_node(
            "plan",
            self.plan_node,
        )

        graph.add_node(
            "execute",
            self.execute_node,
        )

        graph.add_node(
            "finalize",
            self.finalize_node,
        )

        # Workflow entry point.
        graph.add_edge(
            START,
            "plan",
        )

        # Route after planning.
        graph.add_conditional_edges(
            "plan",
            self._route_after_plan,
            {
                "execute": "execute",
                "finalize": "finalize",
            },
        )

        # Route after every execution step.
        graph.add_conditional_edges(
            "execute",
            self._route_after_execution,
            {
                "execute": "execute",
                "finalize": "finalize",
            },
        )

        # Workflow completion.
        graph.add_edge(
            "finalize",
            END,
        )

        # Compile with optional checkpoint persistence.
        return graph.compile(
            checkpointer=checkpointer,
        )
