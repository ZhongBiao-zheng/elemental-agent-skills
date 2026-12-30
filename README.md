# Elemental Agent Skills（中文项目规范版）

三个互相衔接的 agent skill，让 agent 按项目自己的原则和目标做决定，只把该由人定的事交给人。

| Skill | 回答的问题 | 维护的文件 |
|---|---|---|
| [`design-principles`](skills/design-principles/SKILL.md) | 两个合理方案冲突时选哪边 | `docs/principles.md` |
| [`project-goals`](skills/project-goals/SKILL.md) | 项目和子系统怎么算成功 | `docs/goals.md` |
| [`empirical-research`](skills/empirical-research/SKILL.md) | 新想法值不值得做，用数据判断 | `docs/research/*.md` |

## 安装

支持 Claude Code、Codex、Gemini CLI。脚本建软链，不覆盖已有内容，保留克隆下来的目录。

```bash
git clone https://github.com/ZhongBiao-zheng/elemental-agent-skills.git
bash elemental-agent-skills/scripts/install.sh
```

装完新开会话。

## 检查

```bash
python3 tools/check.py <项目目录>
```

只读、不联网、只需 Python 3。检查缺字段、没填的占位符、不存在的编号、过期基线，以及没写判定标准或结论不唯一的研究记录。

## 和上游的区别

Fork 自 [frankchu91/elemental-agent-skills](https://github.com/frankchu91/elemental-agent-skills)，思路来自 [@poteto 的推文](https://x.com/poteto/status/2137630422595231887)。本仓库不是她的原版。

- 正文、模板、字段改为中文；文件统一放 `docs/`
- 有真实取舍或要优化时才建文件，不在开工时铺空模板
- 与 `AGENTS.md`、`LESSONS.md`、`docs/plans/`、`docs/decisions.md` 划清分工
- 基线测不了时写「未测」和补法，不估数
- 研究记录必须先写判定标准，可逆的小改动不走流程
- 检查脚本重写，与上游的文件格式不兼容

## 许可

[MIT](LICENSE)，保留上游版权声明。
