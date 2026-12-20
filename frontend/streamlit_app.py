"""Main Streamlit application."""

from pathlib import Path

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.agent_execution import render_agent_execution
from frontend.components.background_jobs import render_background_jobs
from frontend.components.dashboard import render_dashboard
from frontend.components.integrations import render_integrations
from frontend.components.knowledge import render_knowledge
from frontend.components.sidebar import render_sidebar
from frontend.config import settings
from frontend.session import initialize_session


def load_css() -> None:
    """Load custom frontend CSS."""

    css_path = (
        Path(__file__).parent
        / "styles"
        / "custom.css"
    )

    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True,
        )


def render_page(page: str, client: APIClient) -> None:
    """Render the selected frontend page."""

    page_renderers = {
        "Dashboard": render_dashboard,
        "Agent Execution": render_agent_execution,
        "Background Jobs": render_background_jobs,
        "Knowledge Management": render_knowledge,
        "Integrations": render_integrations,
    }

    renderer = page_renderers.get(page)

    if renderer is None:
        st.error("Unknown frontend page.")
        return

    renderer(client)


def main() -> None:
    """Run the enterprise Streamlit application."""

    st.set_page_config(
        page_title=settings.PAGE_TITLE,
        page_icon=settings.PAGE_ICON,
        layout=settings.LAYOUT,
        initial_sidebar_state="expanded",
    )

    initialize_session()
    load_css()

    page = render_sidebar()

    base_url = (
        st.session_state.api_base_url
        or settings.API_BASE_URL
    )

    client = APIClient(
        base_url=base_url,
        token=st.session_state.api_token or None,
        timeout=settings.API_TIMEOUT,
    )

    if not st.session_state.authenticated:
        st.title("Enterprise Multi-Agent AI Platform")

        st.info(
            "Configure your existing backend API access token "
            "in the sidebar to access the platform."
        )

        st.markdown(
            """
            ### Platform modules

            - Specialized AI agent execution
            - Multi-agent background workflows
            - Knowledge ingestion
            - Enterprise external integrations
            - Job status monitoring
            """
        )

        return

    render_page(page, client)


if __name__ == "__main__":
    main()