"""合作项目结题交付领域服务。

把“作者/登记人推断归属”的旧结题记录迁移为可核实项目成果引用，并在
北区主项目、湿地联合使用项目的同一篇成果上管理唯一纸质交付件：

* 旧入口：保留原结题申请文本，可按原文本检索；管理员可登记复制件编号与送交人。
* 新入口：只有验收/联合审批文书支撑的引用才能作为正式结题依据。
* 纸质原件只能签收一次；待交付方凭旧入口登记的复制件继续结题，复制件编号
  与原件编号分开记录，不能把同一件编成第二张“已交”。
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from app.store import store

OUTPUT_SHARED = 7
OUTPUT_LEADER_ONLY = 8
NUMBER_ORIGINAL = "PAPER-2026-001"

PROJECTS = (
    {
        "key": "north",
        "project_id": 7,
        "name": "北区候鸟迁徙通道联合监测项目",
        "role": "主项目",
        "leader": "张凤龙",
        "concluder": "张凤龙",
        "acceptance": {"kind": "主项目验收", "no": "YS-BQ-2026-001", "valid": True},
        "joint_approval": None,
        "allowed_qualifications": ["主项目资格"],
    },
    {
        "key": "wetland",
        "project_id": 8,
        "name": "湿地生态修复与候鸟保护联合项目",
        "role": "联合使用项目",
        "leader": "张凤龙",
        "concluder": "李雪茹",
        "acceptance": None,
        "joint_approval": {"kind": "联合使用审批", "no": "LH-SD-2026-002", "valid": True},
        "allowed_qualifications": ["联合资格"],
    },
)

OUTPUTS = (
    {
        "output_id": OUTPUT_SHARED,
        "title": "北区与湿地候鸟迁徙通道联合监测研究",
        "authors": "张凤龙/李雪茹",
        "registrar": "张凤龙",
        "year": "2026",
        "owner_project": "north",
        "owner_verified": True,
        "same_leader_only": False,
    },
    {
        "output_id": OUTPUT_LEADER_ONLY,
        "title": "野骆驼保护阶段研究报告",
        "authors": "张凤龙",
        "registrar": "张凤龙",
        "year": "2026",
        "owner_project": None,
        "owner_verified": False,
        "same_leader_only": True,
    },
)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _state_path() -> Path:
    configured = os.environ.get("WORKBENCH_DELIVERY_DB")
    if configured:
        return Path(configured)
    return store.path.parent / "project_delivery.sqlite3"


def _default_state() -> dict[str, Any]:
    """初始仍处于旧入口：旧结题申请只凭作者/登记人推断，尚未核验。"""
    return {
        "mode": "legacy",
        "generation": 0,
        "projects": [dict(item) for item in PROJECTS],
        "outputs": [dict(item) for item in OUTPUTS],
        "references": [
            {
                "id": "REF-BQ-INF-1",
                "project_key": "north",
                "output_id": OUTPUT_SHARED,
                "relation": "项目归属（待核验）",
                "basis_kind": "主项目验收",
                "basis_no": "YS-BQ-2026-001",
                "verified": False,
                "source": "旧数据推断",
                "legacy_conclusion_id": 1,
                "reason": "旧记录仅凭作者与登记人推断归属，待核验主项目验收文号",
            },
            {
                "id": "REF-SD-INF-1",
                "project_key": "wetland",
                "output_id": OUTPUT_SHARED,
                "relation": "联合使用（待核验）",
                "basis_kind": "联合使用审批",
                "basis_no": "LH-SD-2026-002",
                "verified": False,
                "source": "旧数据推断",
                "legacy_conclusion_id": 2,
                "reason": "旧记录仅凭作者与登记人推断归属，待核验联合使用审批文号",
            },
            {
                "id": "REF-BQ-INF-2",
                "project_key": "north",
                "output_id": OUTPUT_LEADER_ONLY,
                "relation": "项目归属（不可用）",
                "basis_kind": "无",
                "basis_no": "",
                "verified": False,
                "source": "旧数据推断",
                "legacy_conclusion_id": 3,
                "reason": "仅有同负责人署名，没有项目验收或联合使用审批，不能作为正式结题依据",
            },
        ],
        "deliveries": [
            {
                "id": "DEL-ORIG-001",
                "output_id": OUTPUT_SHARED,
                "deliverable_no": NUMBER_ORIGINAL,
                "kind": "原件",
                "duplicate_of": None,
                "project_key": None,
                "status": "待领取",
                "receiver": "",
                "qualification": "",
                "receipt": "",
                "source": "",
                "registered_by": "",
                "sender": "",
                "legacy_conclusion_id": None,
                "created_at": _now(),
            }
        ],
        "legacy_conclusions": [
            {
                "id": 1,
                "project_key": "north",
                "output_id": OUTPUT_SHARED,
                "project_name": "北区候鸟迁徙通道联合监测项目",
                "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                "applicant": "张凤龙",
                "original_text": (
                    "北区项目结题申请：依据成果作者张凤龙、登记人张凤龙，"
                    "将《北区与湿地候鸟迁徙通道联合监测研究》用于北区项目结题"
                    "（推断归属，未经主项目验收文书核验）。"
                ),
                "status": "已受理",
                "delivery_status": "与湿地项目同时受理，均指向唯一纸质原件 PAPER-2026-001",
            },
            {
                "id": 2,
                "project_key": "wetland",
                "output_id": OUTPUT_SHARED,
                "project_name": "湿地生态修复与候鸟保护联合项目",
                "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                "applicant": "李雪茹",
                "original_text": (
                    "湿地项目结题申请：依据成果作者张凤龙、登记人张凤龙，"
                    "将《北区与湿地候鸟迁徙通道联合监测研究》用于湿地联合项目结题"
                    "（推断归属，未经联合使用审批文书核验）。"
                ),
                "status": "已受理",
                "delivery_status": "与北区项目同时受理，均指向唯一纸质原件 PAPER-2026-001",
            },
            {
                "id": 3,
                "project_key": "north",
                "output_id": OUTPUT_LEADER_ONLY,
                "project_name": "北区候鸟迁徙通道联合监测项目",
                "output_title": "野骆驼保护阶段研究报告",
                "applicant": "张凤龙",
                "original_text": (
                    "北区项目旧结题申请：以同负责人张凤龙署名的"
                    "《野骆驼保护阶段研究报告》作为结题依据（无验收审批，仅署名推断）。"
                ),
                "status": "已受理",
                "delivery_status": "仅有同负责人署名，未形成正式结题依据",
            },
        ],
        "legacy_project_entries": [
            {
                "id": "LEG-BQ-1",
                "project_key": "north",
                "project_name": "北区候鸟迁徙通道联合监测项目",
                "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                "original_text": "北区旧项目登记入口：成果按作者/登记人推断归属登记。",
                "status": "可登记复制件",
            },
            {
                "id": "LEG-SD-1",
                "project_key": "wetland",
                "project_name": "湿地生态修复与候鸟保护联合项目",
                "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                "original_text": "湿地旧项目登记入口：成果按作者/登记人推断归属登记。",
                "status": "可登记复制件",
            },
        ],
        "conclusions": [],
        "switch_attempts": [],
        "audit": [
            {
                "ts": _now(),
                "action": "初始化旧入口",
                "detail": "旧结题记录按原文本保留；唯一纸质原件 PAPER-2026-001 待领取",
            }
        ],
    }


class DeliveryStateStore:
    """独立的交付状态库，避免与模块记录长事务互相锁住。"""

    TABLE = "project_delivery_state"

    def __init__(self) -> None:
        self.path = _state_path()

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=10)
        db.execute(
            f"CREATE TABLE IF NOT EXISTS {self.TABLE} (name TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        db.execute(
            f"INSERT OR IGNORE INTO {self.TABLE} VALUES (?, ?)",
            ("cooperation", json.dumps(_default_state(), ensure_ascii=False)),
        )
        db.commit()
        return db

    def read(self) -> dict[str, Any]:
        with closing(self._connect()) as db:
            row = db.execute(
                f"SELECT payload FROM {self.TABLE} WHERE name=?", ("cooperation",)
            ).fetchone()
            return json.loads(row[0]) if row else _default_state()

    @contextmanager
    def txn(self) -> Iterator[dict[str, Any]]:
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                f"SELECT payload FROM {self.TABLE} WHERE name=?", ("cooperation",)
            ).fetchone()
            state = json.loads(row[0]) if row else _default_state()
            try:
                yield state
                db.execute(
                    f"UPDATE {self.TABLE} SET payload=? WHERE name=?",
                    (json.dumps(state, ensure_ascii=False), "cooperation"),
                )
            finally:
                pass


delivery_store = DeliveryStateStore()


class CooperationDeliveryService:
    MODE_LABELS = {
        "legacy": "旧项目登记入口",
        "verified": "可核实项目成果引用入口",
    }

    # ── 基础查询 ──
    def _project(self, state: dict[str, Any], key_or_id: str | int) -> dict[str, Any] | None:
        for project in state["projects"]:
            if project["key"] == key_or_id or str(project["project_id"]) == str(key_or_id):
                return project
        return None

    def _output(self, state: dict[str, Any], output_id: int) -> dict[str, Any] | None:
        return next(
            (item for item in state["outputs"] if item["output_id"] == output_id), None
        )

    def _delivery(self, state: dict[str, Any], delivery_id: str) -> dict[str, Any] | None:
        return next(
            (item for item in state["deliveries"] if item["id"] == delivery_id), None
        )

    @staticmethod
    def _project_name(state: dict[str, Any], project_key: str | None) -> str:
        project = next(
            (p for p in state["projects"] if p["key"] == project_key), None
        )
        return project["name"] if project else "未归属项目"

    @staticmethod
    def _qualification_for(project: dict[str, Any]) -> str:
        return project["allowed_qualifications"][0]

    @staticmethod
    def _receipt_has_qualification(receipt: str, qualification: str) -> bool:
        return bool(receipt.strip()) and qualification in receipt

    def _reference_for(
        self, state: dict[str, Any], project_key: str, output_id: int
    ) -> dict[str, Any] | None:
        return next(
            (
                ref
                for ref in state["references"]
                if ref["project_key"] == project_key and ref["output_id"] == output_id
            ),
            None,
        )

    def _signed_deliveries(
        self, state: dict[str, Any], project_key: str, output_id: int = OUTPUT_SHARED
    ) -> list[dict[str, Any]]:
        return [
            item
            for item in state["deliveries"]
            if item["output_id"] == output_id
            and item.get("project_key") == project_key
            and item.get("status") in ("已签收", "已登记待交付", "已登记待续用", "已续用")
        ]

    def _audit(self, state: dict[str, Any], action: str, detail: str) -> None:
        state["audit"].insert(0, {"ts": _now(), "action": action, "detail": detail})

    def _pending_detail(self, state: dict[str, Any], project_key: str) -> str:
        project = self._project(state, project_key)
        conclusion = next(
            (
                item
                for item in state["legacy_conclusions"]
                if item["project_key"] == project_key
                and item["output_id"] == OUTPUT_SHARED
            ),
            None,
        )
        if conclusion:
            return conclusion["delivery_status"]
        return f"{project['name'] if project else project_key} 尚无可继续的原结题申请"

    # ── 对外视图 ──
    def snapshot(self) -> dict[str, Any]:
        return self._snapshot_from(delivery_store.read())

    def _snapshot_from(self, state: dict[str, Any]) -> dict[str, Any]:
        projects = []
        for project in state["projects"]:
            signed = self._signed_deliveries(state, project["key"])
            reference = self._reference_for(state, project["key"], OUTPUT_SHARED)
            conclusion = next(
                (c for c in state["conclusions"] if c["project_key"] == project["key"]),
                None,
            )
            qual = self._qualification_for(project)
            if conclusion:
                available = f"已完成结题，依据：{conclusion['relation']} / {conclusion['basis_kind']}"
            elif signed:
                available = f"可使用{qual}，已取得纸质交付件 {signed[0]['deliverable_no']}（{signed[0]['kind']}）"
            elif reference and reference.get("verified"):
                available = f"可使用{qual}签收唯一纸质原件 {NUMBER_ORIGINAL}"
            else:
                available = "暂无可核实结题依据"
            projects.append(
                {
                    **project,
                    "qualification": qual,
                    "verified_reference": bool(reference and reference.get("verified")),
                    "available": available,
                    "delivery": signed[0] if signed else None,
                }
            )

        outputs = []
        for output in state["outputs"]:
            refs = [r for r in state["references"] if r["output_id"] == output["output_id"]]
            outputs.append(
                {
                    **output,
                    "owner_project_name": self._project_name(state, output.get("owner_project")),
                    "references": refs,
                }
            )
        return {
            "mode": state["mode"],
            "mode_label": self.MODE_LABELS.get(state["mode"], state["mode"]),
            "generation": state["generation"],
            "projects": projects,
            "outputs": outputs,
            "references": state["references"],
            "deliveries": state["deliveries"],
            "legacy_conclusions": state["legacy_conclusions"],
            "legacy_project_entries": state["legacy_project_entries"],
            "conclusions": state["conclusions"],
            "switch_attempts": state["switch_attempts"],
            "audit": state["audit"],
            "pending": {
                project["key"]: self._pending_detail(state, project["key"])
                for project in state["projects"]
            },
        }

    def mode(self) -> str:
        return delivery_store.read()["mode"]

    # ── 迁移核验 ──
    def _verify_references(self, state: dict[str, Any]) -> None:
        """把旧推断引用按验收/审批文号核实；同负责人单独署名仍保持不可用。"""
        for ref in state["references"]:
            project = self._project(state, ref["project_key"])
            output = self._output(state, ref["output_id"])
            if project is None or output is None:
                continue
            if ref["output_id"] == OUTPUT_LEADER_ONLY:
                ref["verified"] = False
                ref["relation"] = "项目归属（不可用）"
                ref["reason"] = (
                    "仅有同负责人署名，没有项目验收或联合使用审批，"
                    "不能自动成为北区或湿地的正式结题依据"
                )
                ref["source"] = "旧数据迁移（已判定不可用）"
                continue
            if ref["project_key"] == "north":
                basis = project.get("acceptance")
                matches = bool(basis and basis.get("valid") and basis.get("no") == ref["basis_no"])
                if matches:
                    ref["verified"] = True
                    ref["relation"] = "项目归属"
                    ref["basis_kind"] = basis["kind"]
                    ref["source"] = "旧数据迁移（主项目验收核验）"
                    ref["reason"] = f"主项目验收 {basis['no']} 有效，可核实为北区项目归属"
                else:
                    ref["verified"] = False
                    ref["reason"] = "主项目验收文号未核验通过"
            else:
                basis = project.get("joint_approval")
                matches = bool(basis and basis.get("valid") and basis.get("no") == ref["basis_no"])
                if matches:
                    ref["verified"] = True
                    ref["relation"] = "联合使用"
                    ref["basis_kind"] = basis["kind"]
                    ref["source"] = "旧数据迁移（联合使用审批核验）"
                    ref["reason"] = (
                        f"联合使用审批 {basis['no']} 有效；仅取得联合使用资格，"
                        "不能取得主项目归属"
                    )
                else:
                    ref["verified"] = False
                    ref["reason"] = "联合使用审批文号未核验通过"

    # ── 切换 / 回退 ──
    def switch(self) -> tuple[bool, str, dict[str, Any]]:
        with delivery_store.txn() as state:
            state["generation"] += 1
            self._verify_references(state)
            issues = self._switch_issues(state)
            resolved = self._resolution(state)
            attempt = {
                "generation": state["generation"],
                "ts": _now(),
                "ok": not issues,
                "issues": issues,
                "resolved": resolved,
            }
            state["switch_attempts"].insert(0, attempt)
            if issues:
                state["mode"] = "legacy"
                for delivery in state["deliveries"]:
                    if delivery["status"] == "已登记待交付":
                        delivery["status"] = "已登记待续用"
                self._audit(
                    state,
                    "切换失败回退旧入口",
                    "；".join(issues) + "。旧结题记录仍按原文本可查。",
                )
                return False, "切换未完成，已回退旧入口：" + "；".join(issues), self._snapshot_from(state)

            state["mode"] = "verified"
            for delivery in state["deliveries"]:
                if delivery["status"] == "已登记待交付":
                    delivery["status"] = "已登记待续用"
            mapping = "；".join(
                f"{item['project_name']} → 成果《{item['output_title']}》/ {item['delivery_no']}"
                for item in resolved
            ) or "暂无已签收交付"
            self._audit(
                state,
                "切换到可核实引用入口",
                f"迁移完成，{len([r for r in state['references'] if r['verified']])} 条可核实引用；"
                f"找回对应成果与项目：{mapping}",
            )
            return True, f"切换完成，可核实引用已生效；{mapping}", self._snapshot_from(state)

    def _switch_issues(self, state: dict[str, Any]) -> list[str]:
        issues: list[str] = []
        for project in state["projects"]:
            reference = self._reference_for(state, project["key"], OUTPUT_SHARED)
            if not reference or not reference.get("verified"):
                issues.append(f"{project['name']}缺少可核实成果引用")
        shared_deliveries = [
            item for item in state["deliveries"] if item["output_id"] == OUTPUT_SHARED
        ]
        original = next((d for d in shared_deliveries if d["kind"] == "原件"), None)
        if original is None:
            issues.append("未找到唯一纸质原件")
            return issues
        if original["status"] == "待领取":
            claimants = [
                item
                for item in state["legacy_conclusions"]
                if item["output_id"] == OUTPUT_SHARED
                and item["status"] in ("已受理", "已签收", "待交付")
            ]
            if len({item["project_key"] for item in claimants}) >= 2:
                issues.append(
                    f"两份受理冲突：北区与湿地都要领取同一篇成果的唯一纸质交付件 "
                    f"{original['deliverable_no']}，尚未签收，不能完成切换"
                )
            return issues

        receiver = original.get("project_key")
        for project in state["projects"]:
            if project["key"] == receiver:
                continue
            deliveries = self._signed_deliveries(state, project["key"])
            if not deliveries:
                issues.append(
                    f"{project['name']}待交付：原件 {original['deliverable_no']} "
                    f"已由{original['receiver']}签收，尚未登记可用复制件"
                )
                continue
            for delivery in deliveries:
                if delivery["deliverable_no"] == original["deliverable_no"]:
                    issues.append("同一交付件被重复编为第二张已交付记录")
                if delivery["kind"] != "复制件":
                    issues.append(f"{project['name']}缺少与原件分离的复制件")
        numbers = [d["deliverable_no"] for d in shared_deliveries]
        if len(numbers) != len(set(numbers)):
            issues.append("交付件编号重复，同一件不能编成第二张已交")
        return issues

    def _resolution(self, state: dict[str, Any]) -> list[dict[str, str]]:
        resolved = []
        for delivery in state["deliveries"]:
            if delivery["output_id"] != OUTPUT_SHARED or delivery["status"] not in (
                "已签收", "已登记待交付", "已登记待续用", "已续用"
            ):
                continue
            resolved.append(
                {
                    "project_key": delivery.get("project_key") or "",
                    "project_name": self._project_name(state, delivery.get("project_key")),
                    "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                    "delivery_no": delivery["deliverable_no"],
                    "kind": delivery["kind"],
                    "receiver": delivery.get("receiver", ""),
                }
            )
        return resolved

    def rollback(self, reason: str = "") -> dict[str, Any]:
        with delivery_store.txn() as state:
            state["mode"] = "legacy"
            self._audit(
                state,
                "回退旧入口",
                (reason or "切换失败/人工回退") + "；旧结题记录按原文本继续查询，"
                "已签收事实和复制件登记保留。",
            )
        return self._snapshot_from(state)

    # ── 领取原件 ──
    def claim(
        self,
        project_key: str,
        qualification: str,
        receipt: str,
        deliverable_no: str = NUMBER_ORIGINAL,
    ) -> tuple[bool, str, dict[str, Any]]:
        with delivery_store.txn() as state:
            project = self._project(state, project_key)
            if project is None:
                return False, "项目不存在", self._snapshot_from(state)
            reference = self._reference_for(state, project["key"], OUTPUT_SHARED)
            if state["mode"] == "verified" and not (reference and reference.get("verified")):
                return False, "没有可核实成果引用，不能领取纸质交付件", self._snapshot_from(state)
            if qualification not in project["allowed_qualifications"]:
                return (
                    False,
                    f"{project['name']}只能使用{project['allowed_qualifications'][0]}；"
                    "他方联合使用不能获得主项目归属",
                    self._snapshot_from(state),
                )
            if not self._receipt_has_qualification(receipt, qualification):
                return (
                    False,
                    f"领取回执必须写明实际使用的{qualification}",
                    self._snapshot_from(state),
                )

            delivery = next(
                (d for d in state["deliveries"] if d["deliverable_no"] == deliverable_no),
                None,
            )
            if delivery is None:
                return False, f"纸质交付件 {deliverable_no} 不存在", self._snapshot_from(state)
            if delivery["kind"] == "复制件":
                return (
                    False,
                    f"{delivery['deliverable_no']}是复制件，不能冒充原件重新领取",
                    self._snapshot_from(state),
                )
            if delivery["status"] != "待领取":
                self._mark_pending_for_others(state, project["key"])
                self._audit(
                    state,
                    "拒绝重复签收",
                    f"{delivery['deliverable_no']} 已由{delivery['receiver']}签收；"
                    f"{project['name']}转为待交付",
                )
                return (
                    False,
                    f"同一纸质交付件只能签收一次：{delivery['deliverable_no']} 已由"
                    f"{delivery['receiver']}签收（{delivery['qualification']}）；"
                    f"{project['name']}已从原结题申请取得待交付情况，"
                    "不能把同一件编成第二张已交，请登记复制件后继续",
                    self._snapshot_from(state),
                )

            delivery.update(
                {
                    "project_key": project["key"],
                    "status": "已签收",
                    "receiver": project["concluder"],
                    "qualification": qualification,
                    "receipt": receipt.strip(),
                    "source": "新入口领取" if state["mode"] == "verified" else "旧入口领取",
                }
            )
            conclusion = self._legacy_conclusion(state, project["key"], OUTPUT_SHARED)
            if conclusion:
                conclusion["status"] = "已签收"
                conclusion["delivery_status"] = (
                    f"已由{project['concluder']}签收原件 {delivery['deliverable_no']}；"
                    f"回执写明实际使用{qualification}"
                )
                conclusion["linked_delivery"] = delivery["id"]
            self._mark_pending_for_others(state, project["key"])
            self._audit(
                state,
                "签收纸质原件",
                f"{project['name']}由{project['concluder']}签收 {delivery['deliverable_no']}；"
                f"回执：{receipt.strip()}",
            )
            return (
                True,
                f"已签收原件 {delivery['deliverable_no']}；回执写明实际使用{qualification}",
                self._snapshot_from(state),
            )

    def _legacy_conclusion(
        self, state: dict[str, Any], project_key: str, output_id: int
    ) -> dict[str, Any] | None:
        return next(
            (
                item
                for item in state["legacy_conclusions"]
                if item["project_key"] == project_key and item["output_id"] == output_id
            ),
            None,
        )

    def _mark_pending_for_others(self, state: dict[str, Any], receiver_key: str) -> None:
        original = next(
            (d for d in state["deliveries"] if d["kind"] == "原件" and d["status"] == "已签收"),
            None,
        )
        if original is None:
            return
        for project in state["projects"]:
            if project["key"] == receiver_key:
                continue
            if self._signed_deliveries(state, project["key"]):
                continue
            conclusion = self._legacy_conclusion(state, project["key"], OUTPUT_SHARED)
            if conclusion and conclusion["status"] not in ("已续结", "已作废"):
                conclusion["status"] = "待交付"
                conclusion["delivery_status"] = (
                    f"原件 {original['deliverable_no']} 已由{original['receiver']}签收"
                    f"（{original['qualification']}）；本项目从原结题申请取得待交付情况，"
                    "可在旧入口登记复制件编号及送交人后继续"
                )

    # ── 旧入口登记复制件 ──
    def register_duplicate(
        self,
        project_key: str,
        copy_no: str,
        sender: str,
        note: str = "",
    ) -> tuple[bool, str, dict[str, Any]]:
        with delivery_store.txn() as state:
            if state["mode"] != "legacy":
                return False, "复制件只能在回用旧项目登记入口期间录入", self._snapshot_from(state)
            project = self._project(state, project_key)
            if project is None:
                return False, "项目不存在", self._snapshot_from(state)
            if not copy_no.strip() or not sender.strip():
                return False, "请填写复制件编号和送交人", self._snapshot_from(state)
            copy_no = copy_no.strip()
            if self._signed_deliveries(state, project["key"]):
                return False, f"{project['name']}已取得交付件，不能再用复制件重复登记", self._snapshot_from(state)
            original = next(
                (d for d in state["deliveries"] if d["kind"] == "原件" and d["status"] == "已签收"),
                None,
            )
            if original is None:
                return False, "原件尚未签收，当前不产生复制件交付需求", self._snapshot_from(state)
            if original.get("project_key") == project["key"]:
                return False, "该项目已签收原件，不能把原件再登记为复制件", self._snapshot_from(state)
            if copy_no == original["deliverable_no"]:
                return False, (
                    f"复制件编号不能与首次签收原件 {original['deliverable_no']} 相同，"
                    "同一件不能编成第二张已交"
                ), self._snapshot_from(state)
            if any(d["deliverable_no"] == copy_no for d in state["deliveries"]):
                return False, f"交付件编号 {copy_no} 已被登记，不能重复", self._snapshot_from(state)

            duplicate = {
                "id": f"DEL-COPY-{len(state['deliveries']) + 1:03d}",
                "output_id": OUTPUT_SHARED,
                "deliverable_no": copy_no,
                "kind": "复制件",
                "duplicate_of": original["id"],
                "project_key": project["key"],
                "status": "已登记待交付",
                "receiver": project["concluder"],
                "qualification": self._qualification_for(project),
                "receipt": "",
                "source": "旧入口登记",
                "registered_by": "管理员",
                "sender": sender.strip(),
                "legacy_conclusion_id": None,
                "note": note.strip(),
                "created_at": _now(),
            }
            state["deliveries"].append(duplicate)
            conclusion = self._legacy_conclusion(state, project["key"], OUTPUT_SHARED)
            if conclusion:
                conclusion["status"] = "待交付"
                conclusion["delivery_status"] = (
                    f"复制件 {copy_no} 已由旧项目登记入口录入，送交人{sender.strip()}；"
                    f"与首次签收原件 {original['deliverable_no']} 不是同一交付"
                )
                conclusion["linked_delivery"] = duplicate["id"]
            entry = next(
                (
                    item
                    for item in state["legacy_project_entries"]
                    if item["project_key"] == project["key"]
                ),
                None,
            )
            if entry:
                entry["status"] = "已登记复制件"
            self._audit(
                state,
                "旧入口登记复制件",
                f"{project['name']}登记复制件 {copy_no}，送交人{sender.strip()}；"
                f"区别于原件 {original['deliverable_no']}",
            )
            return (
                True,
                f"已登记复制件 {copy_no}，送交人{sender.strip()}；"
                f"与首次签收原件 {original['deliverable_no']} 不是同一交付",
                self._snapshot_from(state),
            )

    # ── 结题 ──
    def conclusion_readiness(self, project_key: str) -> tuple[bool, str]:
        state = delivery_store.read()
        project = self._project(state, project_key)
        if project is None:
            return False, "项目不存在"
        if state["mode"] != "verified":
            return False, "当前在旧入口，请先完成切换再续结题"
        reference = self._reference_for(state, project["key"], OUTPUT_SHARED)
        if not reference or not reference.get("verified"):
            return False, f"{project['name']}没有可核实项目成果引用，不能正式结题"
        if any(c["project_key"] == project["key"] for c in state["conclusions"]):
            return False, f"{project['name']}已完成结题"
        deliveries = self._signed_deliveries(state, project["key"])
        if not deliveries:
            return False, f"{project['name']}尚无已签收纸质交付件，不能结题"
        return True, "可结题"

    def conclude(
        self, project_key: str, receipt: str = ""
    ) -> tuple[bool, str, dict[str, Any]]:
        with delivery_store.txn() as state:
            project = self._project(state, project_key)
            if project is None:
                return False, "项目不存在", self._snapshot_from(state)
            if state["mode"] != "verified":
                return False, "当前在旧入口，请先完成切换再继续原结题", self._snapshot_from(state)
            reference = self._reference_for(state, project["key"], OUTPUT_SHARED)
            if not reference or not reference.get("verified"):
                reason = reference.get("reason") if reference else "无可核实引用"
                return (
                    False,
                    f"{project['name']}没有可核实项目成果引用，不能作为正式结题依据：{reason}",
                    self._snapshot_from(state),
                )
            if any(c["project_key"] == project["key"] for c in state["conclusions"]):
                return False, f"{project['name']}已完成结题", self._snapshot_from(state)
            deliveries = self._signed_deliveries(state, project["key"])
            if not deliveries:
                return (
                    False,
                    f"{project['name']}尚无已签收纸质交付件；"
                    f"待交付情况：{self._pending_detail(state, project['key'])}",
                    self._snapshot_from(state),
                )
            delivery = deliveries[0]
            qualification = self._qualification_for(project)
            if delivery["kind"] == "复制件" and delivery["status"] in ("已登记待交付", "已登记待续用"):
                delivery["status"] = "已续用"
                if not delivery.get("receipt"):
                    original = self._delivery(state, delivery.get("duplicate_of"))
                    delivery["receipt"] = (
                        f"{qualification}（{reference['basis_kind']} {reference['basis_no']}）；"
                        f"继续原结题使用旧入口登记的复制件 {delivery['deliverable_no']}，"
                        f"区别于首次签收原件 {original['deliverable_no'] if original else '—'}"
                    )
            effective_receipt = receipt.strip() or delivery.get("receipt") or ""
            if not self._receipt_has_qualification(effective_receipt, qualification):
                effective_receipt = (
                    f"{qualification}（{reference['basis_kind']} {reference['basis_no']}）；"
                    f"使用{delivery['kind']} {delivery['deliverable_no']}"
                )
            conclusion = {
                "id": f"CON-{len(state['conclusions']) + 1:03d}",
                "project_key": project["key"],
                "project_id": project["project_id"],
                "project_name": project["name"],
                "output_id": OUTPUT_SHARED,
                "output_title": "北区与湿地候鸟迁徙通道联合监测研究",
                "reference_id": reference["id"],
                "relation": reference["relation"],
                "basis_kind": reference["basis_kind"],
                "basis_no": reference["basis_no"],
                "delivery_id": delivery["id"],
                "deliverable_no": delivery["deliverable_no"],
                "delivery_kind": delivery["kind"],
                "duplicate_of": delivery.get("duplicate_of"),
                "delivery_source": delivery.get("source", ""),
                "qualification": qualification,
                "receipt": effective_receipt,
                "mode": "verified",
                "legacy_conclusion_id": self._legacy_conclusion(
                    state, project["key"], OUTPUT_SHARED
                )["id"]
                if self._legacy_conclusion(state, project["key"], OUTPUT_SHARED)
                else None,
                "created_at": _now(),
            }
            state["conclusions"].append(conclusion)
            legacy = self._legacy_conclusion(state, project["key"], OUTPUT_SHARED)
            if legacy:
                legacy["status"] = "已续结"
                legacy["delivery_status"] = (
                    f"已按可核实引用续结；交付件 {delivery['deliverable_no']}"
                    f"（{delivery['kind']}，{delivery['source']}）"
                )
            self._audit(
                state,
                "项目结题",
                f"{project['name']}以引用 {reference['id']}（{reference['relation']} / "
                f"{reference['basis_kind']} {reference['basis_no']}）结题；"
                f"交付件 {delivery['deliverable_no']}（{delivery['kind']}）",
            )
            return (
                True,
                f"{project['name']}已结题。依据：{reference['relation']} / "
                f"{reference['basis_kind']} {reference['basis_no']}；"
                f"交付件：{delivery['deliverable_no']}（{delivery['kind']}）",
                self._snapshot_from(state),
            )

    # ── 旧文本查询与回查 ──
    def legacy_query(self, keyword: str = "") -> dict[str, Any]:
        state = delivery_store.read()
        keyword = keyword.strip().casefold()

        def matched_text(row: dict[str, Any]) -> bool:
            if not keyword:
                return True
            text = " ".join(
                str(row.get(field, ""))
                for field in ("project_name", "output_title", "applicant", "original_text",
                              "delivery_status", "status")
            )
            return keyword in text.casefold()

        return {
            "mode": state["mode"],
            "mode_label": self.MODE_LABELS.get(state["mode"], state["mode"]),
            "keyword": keyword,
            "conclusions": [
                row for row in state["legacy_conclusions"] if matched_text(row)
            ],
            "project_entries": [
                row for row in state["legacy_project_entries"] if matched_text(row)
            ],
        }

    def trace(self, output_id: int = OUTPUT_SHARED) -> dict[str, Any]:
        state = delivery_store.read()
        output = self._output(state, output_id)
        if output is None:
            return {"error": f"成果 {output_id} 不存在"}
        refs = [r for r in state["references"] if r["output_id"] == output_id]
        deliveries = [d for d in state["deliveries"] if d["output_id"] == output_id]
        conclusions = [c for c in state["conclusions"] if c["output_id"] == output_id]
        return {
            "output": output,
            "owner_project_name": self._project_name(state, output.get("owner_project")),
            "references": refs,
            "deliveries": deliveries,
            "conclusions": conclusions,
            "legacy_conclusions": [
                c for c in state["legacy_conclusions"] if c["output_id"] == output_id
            ],
        }

    def rollback_basis(self, project_key: str) -> dict[str, Any]:
        state = delivery_store.read()
        conclusion = next(
            (c for c in state["conclusions"] if c["project_key"] == project_key), None
        )
        project = self._project(state, project_key)
        return {
            "project": project["name"] if project else project_key,
            "mode": state["mode"],
            "basis": conclusion,
            "recoverable": bool(conclusion),
            "note": "结题依据快照保留，回退旧入口后仍可按原结题申请文本查询"
            if conclusion
            else "该项目尚无新入口结题依据快照",
        }


delivery_service = CooperationDeliveryService()
