"""
导出API
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from models.schemas import ExportRequest
from services.export_service import export_service
from pathlib import Path

router = APIRouter(prefix="/api/v1", tags=["导出"])

@router.post("/export")
async def export_results(request: ExportRequest):
    """导出提取结果"""
    if not request.task_ids:
        raise HTTPException(status_code=400, detail="请选择要导出的任务")

    try:
        if request.format == "excel":
            file_path = export_service.export_to_excel(request.task_ids, request.include_raw_text)
            return FileResponse(
                path=file_path,
                filename=Path(file_path).name,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        elif request.format == "json":
            file_path = export_service.export_to_json(request.task_ids, request.include_raw_text)
            return FileResponse(
                path=file_path,
                filename=Path(file_path).name,
                media_type="application/json"
            )

        elif request.format == "csv":
            file_path = export_service.export_to_csv(request.task_ids, request.include_raw_text)
            return FileResponse(
                path=file_path,
                filename=Path(file_path).name,
                media_type="text/csv"
            )

        else:
            raise HTTPException(status_code=400, detail=f"不支持的格式: {request.format}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))