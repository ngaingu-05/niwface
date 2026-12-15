"""Model contract endpoint."""
from fastapi import APIRouter

router = APIRouter()

@router.get("/model")
def model_info(config):
    return {
        "model": "upper_face_temporal_attn",
        "class_order": list(config.class_names),
        "input": {"sample_rate_hz": config.target_sample_rate_hz, "window_frames": config.window_frames, "stride_frames": config.stride_frames, "feature_count": len(config.feature_names)},
        "vote_window": config.vote_window,
        "warnings": [
            "The model was trained on one participant. Results for other people are not validated.",
            "Research prototype. Not for diagnosis.",
        ],
    }
