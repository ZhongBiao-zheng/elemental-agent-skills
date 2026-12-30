#!/usr/bin/env python3
"""检查项目里的 docs/principles.md、docs/goals.md、docs/research/*.md。

用法：python3 check.py [项目目录]
只读、不联网、只用标准库。有 ERROR 退出码为 1；warning 不影响退出码。
文件可以不存在，三类都没有时报错，防止目录写错。
"""
import datetime
import pathlib
import re
import sys

PRINCIPLE_FIELDS = ["规则", "理由", "例子"]
GOAL_FIELDS = ["指标", "基线", "目标", "护栏", "测法"]
NOTE_FIELDS = ["日期", "主张", "依据", "判定标准", "结论"]
VERDICTS = ["采纳", "改后采纳", "不采纳", "待拍板"]
MAX_PRINCIPLES = 7
STALE_DAYS = 90
NON_ANSWERS = {"", "无", "暂无", "没有", "待定", "-", "?", "？", "...", "…",
               "none", "n/a", "tbd", "todo"}

FENCE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
# 模板占位符以中文或 YYYY 开头，不会和 HTML 标签、<https://…> 混淆。
PLACEHOLDER = re.compile(r"<(?:[\u4e00-\u9fff]|YYYY)[^<>\n]*>")
FIELD = re.compile(r"^[ \t]*(?:[-*][ \t]+)?\*\*([^*\n]+?)[:：]\*\*(.*)$", re.MULTILINE)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ID = re.compile(r"(?<![A-Za-z0-9])[PG]\d+(?![A-Za-z0-9])")


def read(path):
    """去掉注释，代码块换成一行占位，避免把示例当成字段或标题。"""
    return FENCE.sub("（代码块）", COMMENT.sub("", path.read_text(encoding="utf-8")))


def sections(text):
    parts = re.split(r"^## +(.*)$", text, flags=re.MULTILINE)
    return [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]


def fields(body):
    return {k.strip(): v.strip() for k, v in FIELD.findall(body)}


def is_empty(value):
    return value.strip().rstrip("。.").lower() in NON_ANSWERS


def parse_date(value):
    m = DATE.search(value)
    try:
        return datetime.date.fromisoformat(m.group()) if m else None
    except ValueError:
        return None


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def require(self, where, values, names):
        for name in names:
            if name not in values:
                self.errors.append(f"{where}：缺「{name}」，加一行 - **{name}：** …")
            elif is_empty(values[name]):
                self.errors.append(f"{where}：「{name}」没有写实际内容")

    def placeholder(self, where, text):
        m = PLACEHOLDER.search(INLINE_CODE.sub("", text))
        if m:
            self.errors.append(f"{where}：模板占位符没填：{m.group()}")


def check_items(path, prefix, required, retired_title, report):
    """检查原则或目标文件，返回 (在用条目 {编号: 字段}, 含停用在内的全部编号)。"""
    text = read(path)
    report.placeholder(path.name, text)
    items, retired = {}, set()
    for head, body in sections(text):
        if head == retired_title:
            retired |= set(re.findall(rf"^[ \t]*[-*][ \t]+({prefix}\d+)(?!\d)", body, re.MULTILINE))
            continue
        values = fields(body)
        m = re.match(rf"({prefix}\d+)(?![A-Za-z0-9])", head)
        if not m:
            if any(name in values for name in required):
                report.errors.append(f"{path.name}「{head}」：标题要以编号开头，如 ## {prefix}1 — 名称")
            continue
        item_id = m.group(1)
        if item_id in items:
            report.errors.append(f"{path.name}：编号 {item_id} 重复")
        items[item_id] = values
        report.require(f"{path.name} {item_id}", values, required)
    for item_id in sorted(retired & set(items)):
        report.errors.append(f"{path.name}：{item_id} 在「{retired_title}」里，编号不能复用")
    if not items and not retired:
        report.errors.append(f"{path.name}：没有条目，标题写成 ## {prefix}1 — 名称；还没内容就删掉这个文件")
    return items, set(items) | retired


def check_goal_details(items, known, today, report):
    for goal_id, values in items.items():
        where = f"goals.md {goal_id}"
        parents = values.get("服务于")
        if parents is not None:
            ids = set(ID.findall(parents))
            if not ids or ids - known or goal_id in ids:
                report.errors.append(f"{where}：「服务于」要写另一条已有目标的编号")
        baseline = values.get("基线", "")
        if is_empty(baseline):
            continue
        if baseline.startswith("未测"):
            report.warnings.append(f"{where}：基线未测，优化前先补")
            continue
        measured = parse_date(baseline)
        if measured is None:
            report.errors.append(f"{where}：基线要带有效的测量日期 YYYY-MM-DD；没测过写「未测，…」")
        elif measured > today:
            report.errors.append(f"{where}：基线日期 {measured} 在未来")
        elif (today - measured).days > STALE_DAYS:
            report.warnings.append(f"{where}：基线已有 {(today - measured).days} 天，使用前重测")


def check_note(path, known, report):
    where = f"research/{path.name}"
    text = read(path)
    values = fields(text)
    report.placeholder(where, text)
    basis = values.get("依据", "")
    no_basis = basis.rstrip("。") == "无"  # 项目没有原则和目标时的合法写法
    report.require(where, values, [n for n in NOTE_FIELDS if not (n == "依据" and no_basis)])
    if not is_empty(values.get("日期", "")) and parse_date(values["日期"]) is None:
        report.errors.append(f"{where}：「日期」写成 YYYY-MM-DD")
    verdict = values.get("结论", "")
    if not is_empty(verdict) and verdict not in VERDICTS:
        report.errors.append(f"{where}：「结论」只写一个：{' / '.join(VERDICTS)}；理由写在正文")
    cited = set(ID.findall(basis))
    if cited - known:
        report.errors.append(f"{where}：依据里的 {'、'.join(sorted(cited - known))} 不在原则或目标文件里")
    if known and basis and not cited:
        report.warnings.append(f"{where}：依据没有引用任何原则或目标编号")
    if not any(head == "观察" and body.strip() for head, body in sections(text)):
        report.errors.append(f"{where}：「## 观察」缺失或为空")


def main():
    if len(sys.argv) > 2 or sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 2
    docs = pathlib.Path(sys.argv[1] if len(sys.argv) == 2 else ".").resolve() / "docs"
    report, known, counts = Report(), set(), [0, 0]
    today = datetime.date.today()

    principles, goals = docs / "principles.md", docs / "goals.md"
    notes = sorted((docs / "research").glob("*.md"))
    if not (principles.is_file() or goals.is_file() or notes):
        print(f"ERROR   {docs} 下没有 principles.md、goals.md 或 research/*.md")
        return 1
    if principles.is_file():
        items, ids = check_items(principles, "P", PRINCIPLE_FIELDS, "已停用", report)
        known |= ids
        counts[0] = len(items)
        if len(items) > MAX_PRINCIPLES:
            report.errors.append(f"principles.md：{len(items)} 条，上限 {MAX_PRINCIPLES}，合并或停用")
    if goals.is_file():
        items, ids = check_items(goals, "G", GOAL_FIELDS, "已达成", report)
        known |= ids
        counts[1] = len(items)
        check_goal_details(items, ids, today, report)
    for note in notes:
        check_note(note, known, report)

    for line in report.errors:
        print(f"ERROR   {line}")
    for line in report.warnings:
        print(f"warning {line}")
    print(f"{counts[0]} 条原则，{counts[1]} 条目标，{len(notes)} 份研究记录："
          + ("未通过" if report.errors else "通过"))
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
