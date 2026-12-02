"""合作项目结题交付回归验证（标准库 unittest，临时库运行，不碰正式数据）。

运行：cd backend && .venv/bin/python -m unittest tests.test_cooperation_delivery -v
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path


class CooperationDeliveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        os.environ["WORKBENCH_DB"] = str(root / "workbench.sqlite3")
        os.environ["WORKBENCH_DELIVERY_DB"] = str(root / "delivery.sqlite3")

        from app.services import cooperation_delivery

        cls.module = cooperation_delivery
        cls.d = cooperation_delivery.delivery_service

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_conflict_requires_single_claim_then_copy(self) -> None:
        d = self.d
        d.switch()
        ok, message, _ = d.switch()
        self.assertFalse(ok)
        self.assertIn("两份受理冲突", message)

        ok, message, _ = d.claim(
            "north", "主项目资格", "北区结题使用主项目资格签收"
        )
        self.assertTrue(ok, message)

        ok, message, snap = d.claim(
            "wetland", "联合资格", "湿地项目使用联合资格"
        )
        self.assertFalse(ok)
        self.assertIn("同一纸质交付件只能签收一次", message)
        self.assertIn("待交付情况", snap["pending"]["wetland"])

        ok, message, _ = d.switch()
        self.assertFalse(ok)
        self.assertIn("尚未登记可用复制件", message)

        ok, message, _ = d.register_duplicate(
            "wetland", "PAPER-2026-001", "李雪茹"
        )
        self.assertFalse(ok)
        self.assertIn("不能与首次签收原件", message)

        ok, message, _ = d.register_duplicate(
            "wetland", "COPY-2026-001", "李雪茹"
        )
        self.assertTrue(ok, message)

        ok, message, _ = d.switch()
        self.assertTrue(ok, message)

        ok, message, snap = d.conclude("wetland")
        self.assertTrue(ok, message)
        copy = next(
            x for x in snap["deliveries"] if x["deliverable_no"] == "COPY-2026-001"
        )
        original = next(
            x for x in snap["deliveries"] if x["deliverable_no"] == "PAPER-2026-001"
        )
        self.assertEqual(copy["kind"], "复制件")
        self.assertNotEqual(copy["deliverable_no"], original["deliverable_no"])
        self.assertEqual(copy["duplicate_of"], original["id"])
        self.assertIn("区别于首次签收原件", copy["receipt"])
        self.assertEqual(copy["status"], "已续用")

    def test_qualification_and_same_leader_guards(self) -> None:
        d = self.d
        ok, message, _ = d.claim(
            "wetland", "主项目资格", "湿地项目使用主项目资格"
        )
        self.assertFalse(ok)
        self.assertIn("他方联合使用不能获得主项目归属", message)

        ok, message, _ = d.claim("north", "主项目资格", "未写资格的回执")
        self.assertFalse(ok)
        self.assertIn("回执必须写明", message)

        trace = d.trace(8)
        ref = trace["references"][0]
        self.assertFalse(ref["verified"])
        self.assertIn("仅有同负责人署名", ref["reason"])

    def test_legacy_text_encoding_stays_queryable(self) -> None:
        d = self.d
        self.assertIn("推断归属", d.legacy_query("推断")["conclusions"][0]
                      ["original_text"])
        self.assertEqual(len(d.legacy_query("")["conclusions"]), 3)


if __name__ == "__main__":
    unittest.main()
