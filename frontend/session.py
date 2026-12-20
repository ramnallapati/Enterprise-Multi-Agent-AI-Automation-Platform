"""Frontend session-state management."""

import streamlit as st


DEFAULTS = {
    "api_token": "",
    "api_base_url": "",
    "authenticated": False,
    "current_page": "Dashboard",
    "last_agent_result": None,
    "last_job_result": None,
    "last_error": None,
}


def initialize_session() -> None:
    """Initialize missing session-state values."""

    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def set_token(token: str) -> None:
    """Store the access token in the current Streamlit session."""

    st.session_state.api_token = token.strip()
    st.session_state.authenticated = bool(token.strip())


def clear_session() -> None:
    """Clear frontend authentication and result state."""

    for key in DEFAULTS:
        if key in st.session_state:
            del st.session_state[key]

    initialize_session()