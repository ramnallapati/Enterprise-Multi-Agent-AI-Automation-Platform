"""Agent execution page."""

import json

import streamlit as st

from frontend.api_client import APIClient, APIClientError


def render_agent_execution(client: APIClient) -> None:
    """Render specialized agent execution interface."""

    st.title("AI Agent Execution")

    st.write(
        "Submit tasks to an existing specialized agent "
        "through the FastAPI backend."
    )

    agent_name = st.text_input(
        "Agent name",
        value="research_agent",
        help=(
            "Enter an agent identifier registered "
            "in your backend."
        ),
    )

    task = st.text_area(
        "Task description",
        height=180,
        placeholder="Describe the task for the selected agent...",
    )

    if st.button(
        "Execute Agent",
        type="primary",
        use_container_width=True,
    ):
        if not agent_name.strip() or not task.strip():
            st.warning(
                "Provide both an agent name and a task."
            )
            return

        try:
            with st.spinner("Executing agent..."):
                result = client.execute_agent(
                    agent_name=agent_name.strip(),
                    task=task.strip(),
                )

            st.session_state.last_agent_result = result
            st.success("Agent request completed.")

        except APIClientError as exc:
            st.error(str(exc))

        except ValueError as exc:
            st.error(str(exc))

    result = st.session_state.last_agent_result

    if result is not None:
        st.divider()
        st.subheader("Latest Agent Response")

        st.json(result)

        st.download_button(
            "Download agent response",
            data=json.dumps(
                result,
                indent=2,
                default=str,
            ),
            file_name="agent_response.json",
            mime="application/json",
        )