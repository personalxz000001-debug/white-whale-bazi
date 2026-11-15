# 贡献指南 (Contributing to White Whale Bazi)

感谢你对 **白鲸测开源历法与命卜底座 (`white-whale-bazi`)** 的关注与共建。我们欢迎任何基于天文学实证、公版文献校勘与干净工程代码的改进。

## 一、欢迎贡献的方向

1. **真太阳时与历史时区边界算例**
   * 补充更多县级市或海外城市的精确经纬度、IANA 时区及夏令时切换单测；
   * 针对立春、惊蛰等节气交接前后 1 分钟内的跨城实测核验（请对比紫金山天文台《中国天文年历》或 NASA JPL Horizons 数据）。
2. **公版古籍条文校勘**
   * 校对 `classical_canon.py` 与 `liuyao_cast.py` 中《滴天髓》《穷通宝鉴》《周易》通行公版原文的异体字或标点讹误。
3. **MCP / Agent Skill 生态接入**
   * 补充主流 AI 客户端（Claude Code、Cursor、Windsurf、Antigravity 等）的接入配置示例或 JSON Schema 校验改进。

## 二、隐私与合规红线（必读）

1. **严禁提交真实他人隐私信息**：在 Issue、Discussions 或测试算例中探讨命盘时，必须隐去真实姓名、手机号与具体身份指向，测试数据统一使用合成脱敏时间。
2. **保持零运行时重型依赖**：核心包 `src/white_whale_bazi/` 坚持仅使用 Python 3.10+ 标准库实现，不引入需要编译或联网的第三方运行时依赖。
3. **零浏览器本地存储**：修改 `demo/index.html` 时，严禁引入任何外部 CDN 请求或调用浏览器客户端存储接口。

## 三、本地开发与门禁自检

提交 Pull Request 前，请在本地运行完整检查并确保 100% 通过：

```bash
uv venv
uv pip install -e ".[dev]"

uv run ruff check src tests
uv run mypy src
uv run pytest
```
