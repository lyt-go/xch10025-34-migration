"""合作项目领域服务：L8链起点(合作项目→研究成果→年度总结)。项目数据驱动研究产出。"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.services.cooperation_delivery import delivery_service
from app.store import store


class CooperationProjectService(BaseModuleService):
    MODULE = "cooperation_project"
    ENTITY = "项目档案"
    LIST_FIELDS = ["项目名称", "合作机构", "项目周期", "参与人员", "项目目标", "负责人", "项目状态", "备注说明"]
    REQUIRED_FIELDS = ["项目名称", "合作机构", "项目周期"]
    STATUS_ORDER = ["待立项", "已立项", "进行中", "已结题"]
    ACTION_RULES = {"确认立项": "已立项", "启动项目": "进行中", "结题归档": "已结题"}
    NEGATIVE_ACTIONS = []

    def _run_action(self, entry_id: int, action: str):
        entry = self.get_entry(entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"

        project_name = str(entry.get("项目名称", ""))
        manager = str(entry.get("负责人", ""))

        if action == "确认立项":
            if not str(entry.get("项目目标", "")).strip():
                return None, "请先填写项目目标"

        if action == "启动项目":
            if not str(entry.get("参与人员", "")).strip():
                return None, "请先填写参与人员"

        if action == "结题归档":
            key = self._delivery_project_key(entry_id, project_name)
            if delivery_service.mode() == "legacy":
                return self._legacy_conclusion(entry_id, entry)
            if key is None:
                # 非合作交付试点项目仍按原有成果产出检查
                research_rows = store.rows("research_output")
                has_output = any(r for r in research_rows
                                 if manager in str(r.get("登记人", ""))
                                 or any(p in str(r.get("作者团队", "")) for p in manager.split("/")))
                if not has_output:
                    return None, f"项目「{project_name}」暂无研究成果产出，无法结题归档。请先登记研究成果"
            else:
                ok, message, _snapshot = delivery_service.conclude(key)
                if not ok:
                    return None, message
                entry["status"] = target
                entry["pending"] = False
                entry["abnormal"] = False
                entry["结题依据"] = message
                return entry, message

        entry["status"] = target
        entry["pending"] = target not in ("已结题", "进行中")
        entry["abnormal"] = False
        return entry, f"{self.ENTITY}已{action}"

    @staticmethod
    def _delivery_project_key(entry_id: int, project_name: str) -> str | None:
        state = delivery_service.snapshot()
        for project in state["projects"]:
            if project["project_id"] == entry_id or project["name"] == project_name:
                return project["key"]
        return None

    def _legacy_conclusion(self, entry_id: int, entry: dict[str, Any]):
        """旧入口只保留原结题申请文本，不把它当成已核实结论。"""
        state = delivery_service.snapshot()
        key = self._delivery_project_key(entry_id, str(entry.get("项目名称", "")))
        legacy = next(
            (c for c in state["legacy_conclusions"] if c["project_key"] == key), None
        ) if key else None
        if legacy:
            return None, (
                f"项目「{entry.get('项目名称')}」仍处于旧项目登记入口："
                f"原结题申请「{legacy['original_text']}」按原文本保留可查；"
                "请先完成可核实成果引用切换再正式结题"
            )
        return None, "当前处于旧项目登记入口，暂不能正式结题归档。请先完成成果引用迁移"

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        missing = [f for f in self.REQUIRED_FIELDS if not str(values.get(f, "")).strip()]
        if missing:
            return None, missing
        rows = store.rows(self.MODULE)
        entry = {"id": max((int(row.get("id", 0)) for row in rows), default=0) + 1}
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        rows.append(entry)
        return entry, []