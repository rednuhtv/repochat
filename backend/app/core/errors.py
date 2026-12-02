from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base class for RepoChat application errors mapped to HTTP responses."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class InvalidRepoURLError(AppError):
    status_code = 400
    error_code = "invalid_repo_url"


class RepoNotFoundOrPrivateError(AppError):
    status_code = 404
    error_code = "repo_not_found_or_private"


class RepoTooLargeError(AppError):
    status_code = 413
    error_code = "repo_too_large"


class IngestionError(AppError):
    status_code = 500
    error_code = "ingestion_failed"


class RepoNotIngestedError(AppError):
    status_code = 404
    error_code = "repo_not_ingested"


class MissingAPIKeyError(AppError):
    status_code = 500
    error_code = "missing_api_key"


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": exc.error_code, "message": exc.message},
    )
