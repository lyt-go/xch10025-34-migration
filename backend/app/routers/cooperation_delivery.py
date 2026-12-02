"""合作项目结题交付接口：迁移核验、切换/回退、纸质交付、旧入口复制件与续结。

固定路径必须注册在通用资源路由之前，避免被 `/api/{module}` 动态段抢先匹配。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.services.cooperation_delivery import delivery_service

router = APIRouter(prefix="/api/cooperation-delivery", tags=["合作项目结题交付"])


class ClaimPayload(BaseModel):
    project_key: str
    qualification: str
    receipt: str = ""
    deliverable_no: str = "PAPER-2026-001"


class DuplicatePayload(BaseModel):
    project_key: str
    copy_no: str
    sender: str
    note: str = ""


class ConcludePayload(BaseModel):
    project_key: str
    receipt: str = ""


class RollbackPayload(BaseModel):
    reason: str = ""


def _result(ok: bool, message: str, snapshot: dict[str, Any]) -> dict[str, Any]:
    return {"ok": ok, "message": message, "snapshot": snapshot}


@router.get("/snapshot")
def snapshot() -> dict[str, Any]:
    return delivery_service.snapshot()


@router.get("/mode")
def mode() -> dict[str, Any]:
    return delivery_service.snapshot()["mode"]


@router.post("/switch")
def switch() -> dict[str, Any]:
    ok, message, snapshot = delivery_service.switch()
    return _result(ok, message, snapshot)


@router.post("/rollback")
def rollback(payload: RollbackPayload | None = None) -> dict[str, Any]:
    reason = payload.reason if payload else ""
    return {"ok": True, "message": "已回退旧入口，旧记录按原文本继续查询", "snapshot": delivery_service.rollback(reason)}


@router.post("/claim")
def claim(payload: ClaimPayload) -> dict[str, Any]:
    ok, message, snapshot = delivery_service.claim(
        payload.project_key, payload.qualification, payload.receipt, payload.deliverable_no
    )
    return _result(ok, message, snapshot)


@router.post("/duplicates")
def register_duplicate(payload: DuplicatePayload) -> dict[str, Any]:
    ok, message, snapshot = delivery_service.register_duplicate(
        payload.project_key, payload.copy_no, payload.sender, payload.note
    )
    return _result(ok, message, snapshot)


@router.post("/conclude")
def conclude(payload: ConcludePayload) -> dict[str, Any]:
    ok, message, snapshot = delivery_service.conclude(payload.project_key, payload.receipt)
    return _result(ok, message, snapshot)


@router.get("/legacy")
def legacy(keyword: str = Query(default="")) -> dict[str, Any]:
    return delivery_service.legacy_query(keyword)


@router.get("/trace/{output_id}")
def trace(output_id: int) -> dict[str, Any]:
    return delivery_service.trace(output_id)


@router.get("/rollback-basis/{project_key}")
def rollback_basis(project_key: str) -> dict[str, Any]:
    return delivery_service.rollback_basis(project_key)
