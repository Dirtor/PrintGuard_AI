from fastapi import APIRouter, Depends, HTTPException

from ..models.user import User
from ..schemas.printer import (
    PrinterSummary,
    ResolvePrintParamsRequest,
    ResolvePrintParamsResponse,
)
from ..services.printer_profiles import (
    MaterialNotSupportedError,
    PrinterNotFoundError,
    get_printer,
    list_printers,
    printer_summary,
    resolve_print_params,
)
from .deps import get_current_user

router = APIRouter()


@router.get("/", response_model=list[PrinterSummary])
def printers():
    return [PrinterSummary.parse_obj(printer_summary(row)) for row in list_printers()]


@router.get("/{printer_id}")
def printer_detail(printer_id: str):
    try:
        return get_printer(printer_id)
    except PrinterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown printer: {printer_id}") from exc


@router.post("/resolve", response_model=ResolvePrintParamsResponse)
def resolve(
    request: ResolvePrintParamsRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = resolve_print_params(request.printer_id, request.material)
        printer = get_printer(request.printer_id)
    except PrinterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown printer: {request.printer_id}") from exc
    except MaterialNotSupportedError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ResolvePrintParamsResponse(
        printer_id=request.printer_id,
        material=request.material,
        print_params=result.print_params,
        printer=printer_summary(printer),
        warnings=result.warnings,
        material_recommended=result.material_recommended,
    )
