#!/usr/bin/env python3
"""tools/check.py 的测试，只用标准库：python3 scripts/test_check.py [用例名]"""
import datetime
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = datetime.date.today()


def principle(n=1, rule="速度和数据留在本机冲突时，选数据留在本机。"):
    return f"## P{n} — 数据留在本机\n\n- **规则：** {rule}\n- **理由：** 用户信任\n- **例子：** 否决了云端缩略图\n\n"


def goal(n=1, baseline=f"8.1 秒，{TODAY}，3 次中位数", extra=""):
    return (f"## G{n} — 恢复照片快\n\n- **指标：** p95 秒\n- **基线：** {baseline}\n- **目标：** 5 秒，v1 前\n"
            f"- **护栏：** 成功率不低于 99%\n- **测法：** `npm run bench`\n{extra}\n")


def note(basis="P1、G1", verdict="不采纳", standard="低于 5 秒采纳", observed="缩略图占 2.2 秒"):
    return (f"# 服务端缩略图\n\n- **日期：** {TODAY}\n- **主张：** p95 从 8.1 秒到 5 秒\n- **依据：** {basis}\n"
            f"- **判定标准：** {standard}\n- **结论：** {verdict}\n\n## 观察\n\n{observed}\n")


class CheckTest(unittest.TestCase):
    def check(self, principles=None, goals=None, research=None):
        with tempfile.TemporaryDirectory() as tmp:
            docs = pathlib.Path(tmp) / "docs"
            (docs / "research").mkdir(parents=True)
            for name, text in (("principles.md", principles), ("goals.md", goals),
                               ("research/2026-01-01 测试.md", research)):
                if text is not None:
                    (docs / name).write_text(text, encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/check.py"), tmp],
                               capture_output=True, encoding="utf-8")
            self.assertEqual(r.stderr, "")
            return r.returncode, r.stdout

    def ok(self, **files):
        code, out = self.check(**files)
        self.assertEqual(code, 0, out)
        return out

    def bad(self, expected, **files):
        code, out = self.check(**files)
        self.assertEqual(code, 1, out)
        self.assertIn(expected, out)

    def test_valid_project_has_no_diagnostics(self):
        out = self.ok(principles=principle(), goals=goal(), research=note())
        self.assertNotIn("warning", out)

    def test_each_file_is_optional_but_not_all(self):
        self.ok(principles=principle())
        self.ok(goals=goal())
        self.ok(research=note(basis="无"))
        self.bad("没有 principles.md")

    def test_untouched_templates_fail(self):
        for kind, skill in (("principles", "design-principles"), ("goals", "project-goals"),
                            ("research", "empirical-research")):
            text = (ROOT / f"skills/{skill}/assets/{kind}.md").read_text(encoding="utf-8")
            self.bad("模板占位符没填", **{kind: text})

    def test_missing_and_empty_fields(self):
        self.bad("缺「理由」", principles=principle().replace("- **理由：** 用户信任\n", ""))
        self.bad("「护栏」没有写", goals=goal().replace("成功率不低于 99%", "无"))
        self.bad("「判定标准」没有写", research=note(basis="无", standard=""))

    def test_principle_limit(self):
        self.ok(principles="".join(principle(n) for n in range(1, 8)))
        self.bad("上限 7", principles="".join(principle(n) for n in range(1, 9)))

    def test_ids(self):
        self.bad("编号 P1 重复", principles=principle() * 2)
        self.bad("标题要以编号开头", principles=principle().replace("P1 — ", ""))
        self.bad("编号不能复用", principles=principle() + "## 已停用\n\n- P1：不再成立\n")

    def test_note_citations(self):
        self.bad("P9 不在", principles=principle(), research=note(basis="P9"))
        self.bad("G1 不在", principles=principle(), research=note())
        self.assertIn("没有引用", self.ok(principles=principle(), research=note(basis="无")))
        self.ok(principles=principle() + "## 已停用\n\n- P2：不再成立\n", research=note(basis="P2"))
        # 正文里的 P0、P95 是常用说法，不当成引用。
        self.ok(principles=principle(), research=note(basis="P1", observed="P0 问题，P95 为 8 秒"))

    def test_verdict_is_exactly_one(self):
        for verdict in ("采纳", "改后采纳", "不采纳", "待拍板"):
            self.ok(research=note(basis="无", verdict=verdict))
        self.bad("只写一个", research=note(basis="无", verdict="不采纳，但可以改后采纳"))

    def test_observation_required(self):
        self.bad("「## 观察」", research=note(basis="无", observed=""))
        self.ok(research=note(basis="无", observed="```\np95 8.1\n```"))

    def test_baseline(self):
        old, future = TODAY - datetime.timedelta(days=91), TODAY + datetime.timedelta(days=1)
        self.assertIn("91 天", self.ok(goals=goal(baseline=f"8 秒，{old}")))
        self.assertIn("基线未测", self.ok(goals=goal(baseline="未测，缺日志，先加埋点")))
        self.bad("在未来", goals=goal(baseline=f"8 秒，{future}"))
        self.bad("有效的测量日期", goals=goal(baseline="8 秒"))
        self.bad("有效的测量日期", goals=goal(baseline="8 秒，2026-02-30"))

    def test_subsystem_goal_parent(self):
        self.ok(goals=goal() + goal(2, extra="- **服务于：** G1\n"))
        self.bad("服务于", goals=goal() + goal(2, extra="- **服务于：** G9\n"))

    def test_examples_in_code_or_comments_ignored(self):
        self.ok(principles=principle() + "<!-- <原则名> -->\n```\n## P1 — <原则名>\n```\n用 `<甲>` 表示\n")


if __name__ == "__main__":
    unittest.main()
