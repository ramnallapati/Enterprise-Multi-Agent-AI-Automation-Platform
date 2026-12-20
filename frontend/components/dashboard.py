"""Dashboard page."""

import streamlit as st

from frontend.api_client import APIClient, APIClientError


def render_dashboard(client: APIClient) -> None:
    """Render the platform dashboard."""

    st.title("Enterprise AI Dashboard")

    st.write(
        "Monitor and interact with your enterprise "
        "multi-agent automation platform."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Frontend",
            "Running",
        )

    with col2:
        st.metric(
            "Authentication",
            "Configured" if client.token else "Not configured",
        )

    st.divider()

    st.subheader("Backend Integration Status")

    if st.button("Refresh Integration Status"):
        try:
            result = client.list_integrations()

            integrations = result.get("integrations", [])
            health = result.get("health", {})

            if not integrations:
                st.info(
                    "No integrations are currently configured."
                )

            for integration in integrations:
                name = integration.get("name", "Unknown")
                status_data = health.get(name, {})
                healthy = status_data.get("healthy", False)

                with st.container(border=True):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write(f"**{name}**")
                        st.caption(
                            integration.get("description", "")
                        )

                    with col2:
                        if healthy:
                            st.success("Healthy")
                        else:
                            st.warning("Not verified")

        except APIClientError as exc:
            st.error(str(exc))

    st.divider()

    st.subheader("Platform Capabilities")

    cards = [
        ("Agent Execution", "Run specialized AI agents."),
        ("Background Jobs", "Execute asynchronous workflows."),
        ("Knowledge Management", "Index knowledge documents."),
        ("Integrations", "Connect external services."),
    ]

    columns = st.columns(2)

    for index, (title, description) in enumerate(cards):
        with columns[index % 2]:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(description)