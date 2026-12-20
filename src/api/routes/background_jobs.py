
"""FastAPI routes for background job processing."""

from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from src.api.dependencies.auth import get_current_user

from src.schemas.background_jobs import (
    WorkflowJobRequest,
    KnowledgeIngestionJobRequest,
    BackgroundJobSubmissionResponse,
    BackgroundJobStatusResponse,
    BackgroundJobCancellationResponse,
)

from src.services.background_job_service import (
    BackgroundJobService,
    BackgroundJobNotFoundError,
)


router = APIRouter(
    prefix="/background-jobs",
    tags=["Background Processing"],
)


background_job_service = BackgroundJobService()


def get_background_job_service() -> BackgroundJobService:
    return background_job_service


@router.post(
    "/workflows",
    response_model=BackgroundJobSubmissionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def submit_workflow_job(
    request: WorkflowJobRequest,
    current_user=Depends(get_current_user),
    service: BackgroundJobService = Depends(
        get_background_job_service
    ),
):
    """Submit a multi-agent workflow for background execution."""

    try:
        result = service.submit_workflow(
            task=request.task,
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
            max_parallel_steps=request.max_parallel_steps,
        )

        return BackgroundJobSubmissionResponse(**result)

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to submit background workflow.",
        ) from exc


@router.post(
    "/knowledge",
    response_model=BackgroundJobSubmissionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def submit_knowledge_job(
    request: KnowledgeIngestionJobRequest,
    current_user=Depends(get_current_user),
    service: BackgroundJobService = Depends(
        get_background_job_service
    ),
):
    """Submit a knowledge document for background ingestion."""

    try:
        result = service.submit_knowledge_ingestion(
            document_id=str(uuid4()),
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
            title=request.title,
            content=request.content,
            source=request.source,
            metadata=request.metadata,
        )

        return BackgroundJobSubmissionResponse(**result)

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to submit knowledge ingestion job.",
        ) from exc


@router.get(
    "/{job_id}",
    response_model=BackgroundJobStatusResponse,
)
def get_background_job(
    job_id: UUID,
    current_user=Depends(get_current_user),
    service: BackgroundJobService = Depends(
        get_background_job_service
    ),
):
    """Retrieve the status of an owned background job."""

    try:
        result = service.get_job(
            job_id=str(job_id),
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
        )

        return BackgroundJobStatusResponse(**result)

    except BackgroundJobNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Background job was not found.",
        ) from exc


@router.post(
    "/{job_id}/cancel",
    response_model=BackgroundJobCancellationResponse,
)
def cancel_background_job(
    job_id: UUID,
    current_user=Depends(get_current_user),
    service: BackgroundJobService = Depends(
        get_background_job_service
    ),
):
    """Request cancellation of an owned background job."""

    try:
        result = service.cancel_job(
            job_id=str(job_id),
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
        )

        return BackgroundJobCancellationResponse(**result)

    except BackgroundJobNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Background job was not found.",
        ) from exc
