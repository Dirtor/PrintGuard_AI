from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from ..models.user import User
from ..schemas.predict import PredictRequest, PredictResponse
from ..services.job_store import job_store
from ..services.prediction_service import (
    attach_mechanical,
    attach_printability,
    create_job_id,
    execute_prediction,
)
from .deps import get_current_user

router = APIRouter()


@router.post("/", response_model=PredictResponse)
def predict(
    request: PredictRequest,
    current_user: User = Depends(get_current_user),
):
    job_id = create_job_id()
    file_name = request.file_name or Path(request.file_path).name
    print_params = request.print_params.to_feature_dict()

    job_store.create(job_id, request.file_path, file_name)
    job_store.mark_running(job_id)

    try:
        result = execute_prediction(
            request.file_path,
            job_id=job_id,
            print_params=print_params,
        )
    except FileNotFoundError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    try:
        result = attach_mechanical(result, print_params)
        printer_context = (
            request.printer_context.dict() if request.printer_context else None
        )
        result = attach_printability(result, print_params, printer_context)
    except FileNotFoundError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    job_store.complete(job_id, result)

    return PredictResponse(
        job_id=job_id,
        status=result["status"],
        risk_score=result["risk_score"],
        failure_types=result["failure_types"],
        failure_categories=result.get("failure_categories", []),
        failure_reasons=result["failure_reasons"],
        recommendations=result["recommendations"],
        features=result["features"],
        model=result["model"],
        mechanical=result.get("mechanical"),
        geometry_context=result.get("geometry_context"),
        printability=result.get("printability"),
    )
