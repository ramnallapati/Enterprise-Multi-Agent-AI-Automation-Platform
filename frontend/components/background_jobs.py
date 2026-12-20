"""Background workflow management page."""

import json

import streamlit as st

from frontend.api_client import APIClient, APIClientError


def render_background_jobs(client: APIClient) -> None:
    """Render asynchronous workflow management."""

    st.title("Background Workflow Jobs")

    st.write(
        "Submit workflows to Celery and monitor their execution."
    )

    with st.form("workflow_submission_form"):
        task = st.text_area(
            "Workflow task",
            height=150,
            placeholder="Describe the workflow to execute...",
        )

        max_parallel_steps = st.slider(
            "Maximum parallel steps",
            min_value=1,
            max_value=10,
            value=3,
        )

        submitted = st.form_submit_button(
            "Submit Background Workflow",
            use_container_width=True,
        )

    if submitted:
        if not task.strip():
            st.warning("Enter a workflow task.")
        else:
            try:
                with st.spinner("Submitting workflow..."):
                    result = client.submit_workflow(
                        task=task.strip(),
                        max_parallel_steps=max_parallel_steps,
                    )

                st.session_state.last_job_result = result
                st.success("Workflow submitted successfully.")

            except APIClientError as exc:
                st.error(str(exc))

    previous_job = st.session_state.last_job_result

    if previous_job:
        st.divider()
        st.subheader("Submitted Job")

        st.json(previous_job)

    st.divider()
    st.subheader("Monitor Existing Job")

    job_id = st.text_input(
        "Background Job ID",
        placeholder="Enter the job UUID",
    )

    col1, col2 = st.columns(2)

    with col1:
        check_status = st.button(
            "Check Job Status",
            use_container_width=True,
        )

    with col2:
        cancel = st.button(
            "Request Cancellation",
            use_container_width=True,
        )

    if check_status:
        if not job_id.strip():
            st.warning("Enter a job ID.")
        else:
            try:
                result = client.get_job(job_id.strip())

                st.subheader("Job Status")

                st.metric(
                    "Status",
                    result.get("status", "Unknown"),
                )

                progress = result.get("progress")

                if progress is not None:
                    st.progress(
                        max(0, min(100, int(progress))) / 100
                    )
                    st.caption(f"Progress: {progress}%")

                if result.get("message"):
                    st.info(result["message"])

                if result.get("result") is not None:
                    st.json(result["result"])

                if result.get("error"):
                    st.error(result["error"])

            except APIClientError as exc:
                st.error(str(exc))

    if cancel:
        if not job_id.strip():
            st.warning("Enter a job ID.")
        else:
            try:
                result = client.cancel_job(job_id.strip())
                st.info(result.get("message", "Cancellation requested."))
            except APIClientError as exc:
                st.error(str(exc))