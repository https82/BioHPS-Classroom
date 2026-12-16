# 探知·BioHPS · DeepSeek 参赛版说明

## 模型配置

学生问答、班级问题总结、专题备课、备课优化和连接测试统一使用 DeepSeek 的 Chat Completions 接口。仅访问官方域名，不会跟随重定向或切换到其他模型供应商。

第一次运行时，在 Streamlit Cloud 的 Secrets 或本地 `.streamlit/secrets.toml` 中设置以下内容。密钥只放在运行环境中。

```toml
BIOHPS_API_KEY = "请填写自己的DeepSeek API密钥"
BIOHPS_API_BASE = "https://api.deepseek.com"
BIOHPS_MODEL = "deepseek-flash"
```

- 仅密钥必填。省略地址和模型名时，程序使用示例中的默认值。可显式选择 `deepseek-v4-pro`。
- 兼容原有 DeepSeek 地址的 `/v1` 和 `/chat/completions` 写法。旧名称 `deepseek-chat`、`deepseek-reasoner` 和 `deepseek-v4-flash` 会映射到 `deepseek-flash`。本项目关闭思考模式。
- 从其他供应商迁移时，先移除原有地址和模型名，替换密钥，再保存或重启。地址或模型不兼容时，程序不会向在线接口提交数据。请勿复制其他供应商的配置文件。
- 未配置或调用失败时，学生可阅读本地课程参考。教师可使用规则备课或导入已经审核的备课文件。

接口规范见 [DeepSeek 首次调用 API](https://api-docs.deepseek.com/zh-cn/) 和 [JSON Output](https://api-docs.deepseek.com/zh-cn/guides/json_mode/)。

## 检查与演示

1. 在教师端进入“AI备课与PPT”，展开“在线AI连接检查（教师）”。点击连接测试会发起一次实际请求，可能计费。
2. 用演示学生提出问题。查看每条回答下方的模型名称或本地课程来源。
3. 在孟德尔或减数分裂专题产生演示作答，切到教师端，选定专题和日期范围，查看本次分析依据。
4. 在线生成七节备课。程序使用 DeepSeek JSON 模式，随后核对证据编号、数据版本、标题、要点、推荐题号和专题。教师可编辑后导出 PPTX。
5. 预览并审核推荐题目，选择学生并发布。学生从学习档案作答，教师刷新后检查作答进度和最新学情。

在线备课会将相关提问、选项、作答和探究记录随课程材料提交给 DeepSeek。请仅使用虚构演示内容。程序校验无法代替教师对科学性和教学适用性的审核。

## 本地回归

```shell
python -m pytest -q
```

模型协议测试使用模拟响应。实际联网可用性取决于部署环境、密钥状态和服务额度。
