from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from ..schemas.predict import PredictRequest, PredictResponse
from ..services.job_store import job_store
from ..services.prediction_service import create_job_id, execute_prediction

router = APIRouter()


def _validate_response(job_id: str, result: dict) -> PredictResponse:
    payload = {
        "job_id": job_id,
        "status": result["status"],
        "risk_score": result["risk_score"],
        "failure_types": result["failure_types"],
        "failure_categories": result.get("failure_categories", []),
        "failure_analysis": result.get("failure_analysis", []),
        "failure_reasons": result["failure_reasons"],
        "recommendations": result["recommendations"],
        "features": result["features"],
        "model": result["model"],
        "parameter_source": result.get("parameter_source", "unknown"),
        "defaulted_parameters": result.get("defaulted_parameters", []),
        "effective_print_params": result.get("effective_print_params", {}),
        "mechanical": result.get("mechanical"),
    }

    try:
        return PredictResponse(**payload)
    except ValidationError:
        if payload["mechanical"] is None:
            raise
        payload["mechanical"] = None
        return PredictResponse(**payload)


@router.post("/", response_model=PredictResponse)
def predict(request: PredictRequest):
    job_id = create_job_id()
    file_name = request.file_name or Path(request.file_path).name

    job_store.create(job_id, request.file_path, file_name)
    job_store.mark_running(job_id)

    try:
        result = execute_prediction(
            request.file_path,
            job_id=job_id,
            print_params=(
                request.print_params.to_feature_dict()
                if request.print_params is not None
                else None
            ),
        )
        response = _validate_response(job_id, result)
        job_store.complete(job_id, response.dict())
    except FileNotFoundError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValidationError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(
            status_code=500,
            detail=f"Prediction response invalid: {exc}",
        ) from exc
    except ValueError as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        job_store.fail(job_id, str(exc))
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    return response
