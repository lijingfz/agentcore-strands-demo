# 云端部署属性测试总结

## 概述

本文档总结了云端部署属性测试（Property 9）的实现和执行情况。

## 属性定义

**属性 9：云端服务响应**

*对于任何*部署到云端的代理，应该能够响应用户请求并使用云端 AgentCore 服务

**验证需求：** 需求 10.5

## 测试文件

- **文件名**: `test_cloud_deployment_property.py`
- **测试框架**: pytest + hypothesis
- **测试类型**: 属性测试（Property-Based Testing）

## 测试内容

### 1. 基本响应测试 (`test_property_cloud_agent_basic_response`)

**测试属性**: 云端代理能够响应用户请求

**验证内容**:
- 云端代理能够成功接收请求
- 云端代理能够生成有效的响应
- 响应文本不为空

**测试策略**:
- 使用 hypothesis 生成多种用户输入
- 通过 `agentcore invoke` CLI 调用云端代理
- 验证响应的有效性

**示例输入**:
- "你好"
- "请介绍一下你自己"
- "你能做什么？"
- "今天天气怎么样？"

### 2. Memory 服务集成测试 (`test_property_cloud_agent_memory_integration`)

**测试属性**: 云端代理能够使用 Memory 服务

**验证内容**:
- 云端代理能够存储信息到 Memory
- 云端代理能够在后续请求中检索信息
- 云端代理能够保持会话上下文

**测试策略**:
- 第一次调用：存储特定信息
- 等待 Memory 保存完成
- 第二次调用：请求检索之前的信息
- 验证两次调用都成功

**示例输入**:
- "我的名字是测试用户1234"
- "我喜欢编程"
- "记住这个数字：456"

### 3. Code Interpreter 服务测试 (`test_property_cloud_agent_code_interpreter`)

**测试属性**: 云端代理能够使用 Code Interpreter 服务

**验证内容**:
- 云端代理能够调用 Code Interpreter
- 云端代理能够执行代码并返回结果
- 云端代理能够将结果整合到响应中

**测试策略**:
- 生成代码执行请求
- 通过云端代理执行代码
- 验证响应包含执行结果

**示例输入**:
- "请用 Python 计算 1+1"
- "请用 Python 计算斐波那契数列的前 5 个数"
- "请用 Python 打印 Hello World"

### 4. Browser Tool 服务测试 (`test_property_cloud_agent_browser_tool`)

**测试属性**: 云端代理能够使用 Browser Tool 服务

**验证内容**:
- 云端代理能够调用 Browser Tool
- 云端代理能够访问网页并提取内容
- 云端代理能够将内容整合到响应中

**测试策略**:
- 生成网页访问请求
- 通过云端代理访问网页
- 验证响应包含网页内容

**示例输入**:
- "请访问 https://example.com 并告诉我页面标题"
- "请访问 https://httpbin.org/html 并提取内容"

**注意**: 此测试标记为 `@pytest.mark.slow`，因为浏览器操作较慢

### 5. Gateway 服务集成测试 (`test_property_cloud_agent_gateway_integration`)

**测试属性**: 云端代理能够使用 Gateway 服务

**验证内容**:
- 云端代理能够调用 Gateway 工具
- 云端代理能够获取工具执行结果
- 云端代理能够将结果整合到响应中

**测试策略**:
- 生成 Gateway 工具调用请求（天气查询）
- 通过云端代理调用 Gateway 工具
- 验证响应包含工具执行结果

**示例输入**:
- "北京今天天气怎么样？"
- "上海的天气如何？"
- "深圳未来三天的天气预报"

**前置条件**: 需要配置 Gateway（`gateway_config.json` 存在）

### 6. 部署状态验证 (`test_cloud_deployment_status`)

**测试内容**: 验证云端部署状态

**验证内容**:
- AgentCore CLI 可用
- 存在已部署的代理
- 代理状态为 ACTIVE

## 测试配置

### Hypothesis 设置

```python
@settings(
    max_examples=5,      # 基本测试运行 5 次
    deadline=90000,      # 每个测试最多 90 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
```

### 超时设置

- 基本调用: 60 秒
- Memory 集成: 60 秒（每次调用）
- Code Interpreter: 90 秒
- Browser Tool: 120 秒
- Gateway 集成: 90 秒

### 跳过条件

所有测试在以下情况下会跳过：
- AgentCore CLI 不可用
- 未找到已部署的代理

特定测试的额外跳过条件：
- Memory 测试: `MEMORY_ID` 未配置
- Gateway 测试: `gateway_config.json` 不存在

## 运行测试

### 前置条件

1. **安装 AgentCore CLI**:
   ```bash
   pip install bedrock-agentcore-cli
   ```

2. **部署代理到云端**:
   ```bash
   ./deploy.sh
   # 或
   agentcore deploy
   ```

3. **配置环境变量**（可选）:
   ```bash
   export MEMORY_ID=your_memory_id
   export GATEWAY_CONFIG_FILE=gateway_config.json
   export AWS_REGION=us-west-2
   ```

### 运行所有测试

```bash
python -m pytest test_cloud_deployment_property.py -v
```

### 运行特定测试

```bash
# 只运行基本响应测试
python -m pytest test_cloud_deployment_property.py::test_property_cloud_agent_basic_response -v

# 跳过慢速测试
python -m pytest test_cloud_deployment_property.py -v -m "not slow"
```

### 直接运行脚本

```bash
python test_cloud_deployment_property.py
```

## 测试结果解释

### 成功情况

当所有测试通过时，表示：
- ✓ 云端代理已成功部署
- ✓ 云端代理能够响应各种用户请求
- ✓ 云端代理能够成功调用所有 AgentCore 服务
- ✓ 所有服务集成正常工作

### 跳过情况

测试跳过通常是因为：
- AgentCore CLI 未安装
- 代理未部署到云端
- 特定服务未配置（如 Memory、Gateway）

这是正常的，在本地开发环境中测试会跳过。

### 失败情况

如果测试失败，可能的原因：
1. **部署问题**: 代理未正确部署或状态异常
2. **权限问题**: IAM 权限不足
3. **服务问题**: AgentCore 服务不可用或配置错误
4. **超时问题**: 服务响应时间过长

## 故障排除

### 1. CLI 不可用

```bash
# 安装 CLI
pip install bedrock-agentcore-cli

# 验证安装
agentcore --version
```

### 2. 未找到部署

```bash
# 检查部署状态
agentcore describe

# 重新部署
agentcore deploy
```

### 3. 测试超时

- 增加超时时间（在测试代码中修改 `timeout` 参数）
- 检查网络连接
- 检查 AWS 区域配置

### 4. 服务调用失败

```bash
# 查看部署日志
agentcore logs --tail 100

# 检查 IAM 权限
aws sts get-caller-identity
```

## 与本地测试的区别

| 方面 | 本地测试 | 云端测试 |
|------|---------|---------|
| 代理运行位置 | 本地 Python 进程 | AgentCore Runtime 容器 |
| 服务调用方式 | 直接 boto3 API | 通过 Runtime API |
| 测试工具 | Python 直接调用 | agentcore CLI |
| 部署要求 | 无 | 需要部署到云端 |
| 测试速度 | 较快 | 较慢（包含网络延迟） |
| 适用场景 | 开发和调试 | 生产验证 |

## 最佳实践

1. **先运行本地测试**: 在部署前确保本地测试通过
2. **逐步测试**: 先测试基本功能，再测试复杂集成
3. **监控日志**: 使用 `agentcore logs` 查看详细日志
4. **合理设置超时**: 根据实际情况调整超时时间
5. **定期验证**: 在每次部署后运行云端测试

## 相关文件

- `test_cloud_deployment_property.py`: 属性测试实现
- `test_deployment.py`: 云端部署集成测试
- `deploy.sh`: 部署脚本
- `docs/deployment.md`: 部署文档
- `README.md`: 项目文档

## 总结

云端部署属性测试验证了部署到 AgentCore Runtime 的代理能够：
1. 响应各种用户请求
2. 成功调用所有 AgentCore 服务
3. 正确处理和返回结果
4. 在生产环境中稳定运行

这些测试确保了从本地开发到云端部署的完整工作流程，为生产部署提供了信心。
