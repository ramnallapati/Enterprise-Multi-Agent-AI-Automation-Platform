"""API routes for enterprise integrations."""

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies.auth import get_current_user
from src.integrations.exceptions import (
    EmailDeliveryError,
    IntegrationAuthenticationError,
    IntegrationConnectionError,
    IntegrationError,
    IntegrationNotConfiguredError,
    IntegrationRequestError,
    UnsafeQueryError,
)
from src.integrations.service import IntegrationService
from src.schemas.integrations import (
    DatabaseQueryRequest,
    EmailRequest,
    ExternalAPIRequest,
    IntegrationResponse,
    IntegrationStatusResponse,
)

router = APIRouter(
    prefix="/integrations",
    tags=["Enterprise Integrations"],
)

integration_service = IntegrationService.from_environment()


def get_integration_service() -> IntegrationService:
    return integration_service


def _integration_error(exc: IntegrationError) -> HTTPException:
    if isinstance(exc, IntegrationNotConfiguredError):
        code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(exc, IntegrationAuthenticationError):
        code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, IntegrationConnectionError):
        code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, IntegrationRequestError):
        code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, EmailDeliveryError):
        code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, UnsafeQueryError):
        code = status.HTTP_400_BAD_REQUEST
    else:
        code = status.HTTP_502_BAD_GATEWAY

    return HTTPException(
        status_code=code,
        detail=str(exc),
    )


@router.get(
    "/",
    response_model=IntegrationStatusResponse,
)
def list_integrations(
    current_user=Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    return IntegrationStatusResponse(
        integrations=service.list_integrations(),
        health=service.health_check(),
    )


@router.post(
    "/external-api",
    response_model=IntegrationResponse,
)
def call_external_api(
    request: ExternalAPIRequest,
    current_user=Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    try:
        result = service.call_external_api(
            method=request.method,
            path=request.path,
            payload=request.payload,
            params=request.params,
        )
        return result.to_dict()

    except IntegrationError as exc:
        raise _integration_error(exc) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.post(
    "/email/send",
    response_model=IntegrationResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def send_email(
    request: EmailRequest,
    current_user=Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    try:
        result = service.send_email(
            recipients=request.recipients,
            cc=request.cc,
            subject=request.subject,
            body=request.body,
        )
        return result.to_dict()

    except IntegrationError as exc:
        raise _integration_error(exc) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.post(
    "/database/query",
    response_model=IntegrationResponse,
)
def execute_database_query(
    request: DatabaseQueryRequest,
    current_user=Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    try:
        result = service.execute_database_query(
            query=request.query,
            parameters=request.parameters,
        )
        return result.to_dict()

    except IntegrationError as exc:
        raise _integration_error(exc) from exc