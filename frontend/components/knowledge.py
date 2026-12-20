"""Knowledge ingestion page."""

import streamlit as st

from frontend.api_client import APIClient, APIClientError


def render_knowledge(client: APIClient) -> None:
    """Render knowledge document ingestion interface."""

    st.title("Knowledge Management")

    st.write(
        "Submit documents for asynchronous knowledge ingestion "
        "through the Phase 14 knowledge service and Phase 15 workers."
    )

    title = st.text_input(
        "Document title",
        placeholder="Enterprise HR Policy Handbook",
    )

    uploaded_file = st.file_uploader(
        "Upload a knowledge document",
        type=["txt", "md"],
    )

    content = ""

    if uploaded_file is not None:
        try:
            content = uploaded_file.getvalue().decode("utf-8")
            st.success(
                f"Loaded {uploaded_file.name} "
                f"({len(content)} characters)."
            )
        except UnicodeDecodeError:
            st.error("Only UTF-8 text and Markdown files are supported.")

    manual_content = st.text_area(
        "Or enter document content",
        height=180,
        placeholder="Paste document content here...",
    )

    if manual_content.strip():
        content = manual_content

    if st.button(
        "Submit Knowledge Ingestion",
        type="primary",
        use_container_width=True,
    ):
        if not title.strip() or not content.strip():
            st.warning(
                "Provide both a document title and content."
            )
            return

        try:
            with st.spinner("Submitting knowledge document..."):
                result = client.submit_knowledge(
                    title=title.strip(),
                    content=content,
                )

            st.success("Knowledge ingestion job submitted.")
            st.json(result)

            job_id = result.get("job_id")

            if job_id:
                st.info(
                    f"Track ingestion using job ID: {job_id}"
                )

        except APIClientError as exc:
            st.error(str(exc))