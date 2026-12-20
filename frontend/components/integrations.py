"""External integrations management page."""

import streamlit as st

from frontend.api_client import APIClient, APIClientError


def render_integrations(client: APIClient) -> None:
    """Render external integrations interface."""

    st.title("Enterprise Integrations")

    st.write(
        "View configured integration providers and invoke "
        "the backend's configured REST API."
    )

    if st.button("Refresh Integrations"):
        try:
            result = client.list_integrations()

            st.session_state.integration_data = result

        except APIClientError as exc:
            st.error(str(exc))

    integration_data = st.session_state.get(
        "integration_data"
    )

    if integration_data:
        st.subheader("Configured Providers")

        health = integration_data.get("health", {})

        for item in integration_data.get("integrations", []):
            name = item.get("name", "Unknown")
            provider_health = health.get(name, {})

            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.caption(item.get("description", ""))

                if provider_health.get("healthy"):
                    st.success("Healthy")
                else:
                    st.warning("Health not verified")

    st.divider()

    st.subheader("External REST API")

    st.warning(
        "Only use the configured and authorized backend API. "
        "Do not submit secrets or sensitive personal information."
    )

    method = st.selectbox(
        "HTTP method",
        ["GET", "POST"],
    )

    path = st.text_input(
        "API relative path",
        placeholder="/users",
    )

    payload_text = st.text_area(
        "POST JSON payload (optional)",
        height=120,
        placeholder='{"name": "Example"}',
    )

    if st.button("Execute External API Request"):
        if not path.strip():
            st.warning("Enter an API path.")
            return

        payload = None

        if payload_text.strip():
            try:
                import json

                payload = json.loads(payload_text)

                if not isinstance(payload, (dict, list)):
                    raise ValueError(
                        "Payload must be a JSON object or array."
                    )

            except ValueError as exc:
                st.error(f"Invalid JSON payload: {exc}")
                return

        if method == "GET" and payload is not None:
            st.warning("GET requests do not accept a request body.")
            return

        try:
            with st.spinner("Calling external API..."):
                result = client.call_external_api(
                    method=method,
                    path=path.strip(),
                    payload=payload,
                )

            st.success("External API request completed.")
            st.json(result)

        except APIClientError as exc:
            st.error(str(exc))