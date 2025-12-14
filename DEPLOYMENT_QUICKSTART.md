# 云端部署快速开始指南

## 5 分钟快速部署

### 前置条件检查

```bash
# 1. 检查 Python
python3 --version  # 需要 3.10+

# 2. 检查 AWS CLI
aws --version
aws sts get-caller-identity  # 验证凭证

# 3. 安装 AgentCore CLI
pip install bedrock-agentcore-cli
agentcore --version
```

### 快速部署（推荐）

```bash
# 一键部署
./deploy.sh
```

就这么简单！脚本会自动完成所有步骤。

### 手动部署

如果您想手动控制每个步骤：

```bash
# 步骤 1: 配置代理
agentcore configure -e agent.py

# 步骤 2: 部署
agentcore deploy

# 步骤 3: 测试
agentcore invoke '{"prompt": "你好"}' --session-id test
```

## 常用命令

### 部署管理

```bash
# 查看代理信息
agentcore describe

# 更新部署
agentcore deploy

# 删除部署
agentcore delete
```

### 调用代理

```bash
# 基本调用
agentcore invoke '{"prompt": "你好，请介绍一下你自己"}'

# 指定会话 ID（保持上下文）
agentcore invoke '{"prompt": "我的名字是张三"}' --session-id user-123
agentcore invoke '{"prompt": "我的名字是什么？"}' --session-id user-123
```

### 查看日志

```bash
# 查看最新日志
agentcore logs --tail

# 实时监控
agentcore logs --follow

# 查看错误
agentcore logs --filter-pattern "ERROR"
```

### 环境变量

```bash
# 设置环境变量
agentcore deploy --env MEMORY_ID=your_id --env LOG_LEVEL=DEBUG

# 更新环境变量
agentcore update-env --env MEMORY_ID=new_id
```

## 故障排除

### 部署失败

```bash
# 检查凭证
aws sts get-caller-identity

# 查看详细错误
agentcore deploy --debug

# 清理并重试
rm -rf .agentcore
agentcore configure -e agent.py
agentcore deploy
```

### 调用失败

```bash
# 检查状态
agentcore describe

# 使用新会话
agentcore invoke '{"prompt": "测试"}' --session-id new-$(date +%s)

# 查看详细错误
agentcore invoke '{"prompt": "测试"}' --debug
```

### 性能问题

```bash
# 预热实例（避免冷启动）
agentcore invoke '{"prompt": "ping"}' --session-id warmup

# 查看性能指标
agentcore metrics --metric-name Duration
```

## 配置文件

### deployment_config.json

标准化的部署配置模板，包含：
- 运行时配置（Python 版本、入口点）
- 环境变量（AWS 区域、Memory ID）
- 资源配置（内存、超时、存储）
- 权限设置
- 自动扩展配置

### iam_policy_cloud_deployment.json

完整的 IAM 策略，包含：
- Bedrock 模型访问
- AgentCore 服务访问（Memory、Gateway、Code Interpreter、Browser）
- CloudWatch 日志写入

## 成本估算

每月 10,000 次调用的估算成本：
- Runtime: ~$5
- Bedrock: ~$20-50
- AgentCore 服务: ~$10-30
- 其他: ~$5
- **总计: ~$40-90/月**

## 最佳实践

1. **使用会话 ID**：为每个用户使用唯一的会话 ID
2. **监控日志**：定期检查错误日志
3. **版本管理**：使用 Git 标签标记每次部署
4. **环境隔离**：开发和生产使用不同的代理名称
5. **成本优化**：设置合理的超时时间，使用最小实例数为 0

## 详细文档

- [完整部署指南](docs/deployment.md)
- [主文档 - 云端部署章节](README.md#云端部署)
- [AgentCore CLI 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-cli.html)

## 获取帮助

```bash
# AgentCore CLI 帮助
agentcore --help
agentcore deploy --help
agentcore invoke --help

# 查看部署脚本
cat deploy.sh

# 查看配置模板
cat deployment_config.json
```

## 下一步

部署成功后：

1. 测试所有功能（Memory、Gateway、Code Interpreter、Browser）
2. 设置 CloudWatch 告警
3. 配置自动化测试
4. 准备生产环境部署

---

**提示**：首次部署可能需要 5-10 分钟，后续更新通常在 2-3 分钟内完成。
