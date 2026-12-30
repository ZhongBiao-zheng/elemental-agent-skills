# elemental-agent-skills

三个 agent skill（design-principles / project-goals / empirical-research）和一个检查脚本，给 Claude Code、Codex、Gemini CLI 共用。

## 运行与验证

- 验证：`python3 scripts/validate.py && python3 scripts/test_check.py`（声称完成前必须跑）
- 单个用例：`python3 scripts/test_check.py CheckTest.test_baseline`
- 安装：`bash scripts/install.sh`（软链，改仓库即生效）

## 目录

- `skills/<name>/SKILL.md`：正文；`assets/`：模板
- `skills/<name>/scripts/check.py`：指向 `tools/check.py` 的软链，只改 `tools/check.py`

## 开工前读

- 改之前读 `LESSONS.md`

## 硬约束

- 仓库公开：不写个人路径、真实项目名和人名
- 改字段名时同步改三处：`assets/` 模板、`tools/check.py` 的字段常量、SKILL.md
- 不从 upstream 合并：文件格式已不兼容，有用的改动手工移植
