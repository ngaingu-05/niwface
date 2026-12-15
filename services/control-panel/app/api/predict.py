"""Prediction endpoint."""
from fastapi import APIRouter, HTTPException
from app.paths import validate_session_id
from app.schemas import PredictRequest
from app.services.predictor import predict

router = APIRouter()

@router.post("/predict")
def run_prediction(request: PredictRequest, config, runner):
    try:
        validate_session_id(request.target_session_id, clean=True)
        validate_session_id(request.neutral_session_id, clean=True)
    except ValueError: raise HTTPException(status_code=400, detail=None)
    target_files=sorted(config.clean_root.rglob(f"{request.target_session_id}.jsonl"))
    neutral_files=sorted(config.clean_root.rglob(f"{request.neutral_session_id}.jsonl"))
    if not target_files or not neutral_files: raise HTTPException(status_code=404, detail=None)
    try: result=predict(target_files[0], neutral_files[0], config, runner)
    except ValueError: raise HTTPException(status_code=400, detail=None)
    result["warnings"]=["The model was trained on one participant. Results for other people are not validated.","Research prototype. Not for diagnosis."]
    return result
