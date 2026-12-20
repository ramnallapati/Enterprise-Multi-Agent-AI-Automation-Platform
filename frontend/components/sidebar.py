"""Sidebar navigation and backend configuration."""

import streamlit as st

from frontend.config import settings
from frontend.session import clear_session


PAGES = [
    "Dashboard",
    "Agent Execution",
    "Background Jobs",
    "Knowledge Management",
    "Integrations",
]


def render_sidebar() -> str:
    """Render navigation and API configuration."""

    with st.sidebar:
        st.title("Enterprise AI")
        st.caption("Multi-Agent Automation Platform")

        st.divider()

        page = st.radio(
            "Navigation",
            PAGES,
            key="current_page",
        )

        st.divider()

        st.subheader("Backend Configuration")

        st.text_input(
            "API Base URL",
            value=(
                st.session_state.api_base_url
                or settings.API_BASE_URL
            ),
            key="api_base_url_input",
        )

        st.text_input(
            "API Access Token",
            type="password",
            value=st.session_state.api_token,
            key="api_token_input",
        )

        if st.button(
            "Connect to Backend",
            use_container_width=True,
        ):
            st.session_state.api_base_url = (
                st.session_state.api_base_url_input.strip()
            )
            st.session_state.api_token = (
                st.session_state.api_token_input.strip()
            )
            st.session_state.authenticated = bool(
                st.session_state.api_token
            )

            if st.session_state.authenticated:
                st.success("Access token configured.")
            else:
                st.warning("Enter a valid access token.")

        if st.session_state.authenticated:
            st.success("Token configured")

            if st.button(
                "Disconnect",
                use_container_width=True,
            ):
                clear_session()
                st.rerun()
        else:
            st.warning("Backend authentication not configured")

        st.divider()

        st.caption("Enterprise AI Platform")
        st.caption("Frontend Phase 17")

    return page
  
  
if st.button(
    "Connect to Backend",
    use_container_width=True,
):
    st.session_state.api_base_url = (
        st.session_state.api_base_url_input.strip()
    )
    st.session_state.api_token = (
        st.session_state.api_token_input.strip()
    )
    st.session_state.authenticated = bool(
        st.session_state.api_token
    )

    if st.session_state.authenticated:
        st.success("Access token configured.")
    else:
        st.warning("Enter an API access token.")