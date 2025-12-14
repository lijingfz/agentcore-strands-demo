# 云端部署属性测试使用指南

## 概述

`test_cloud_deployment_property.py` 实现了 Property 9（云端服务响应）的属性测试，验证部署到 AgentCore Runtime 的代理能够正确响应请求并使用所有 AgentCore 服务。

## 快速开始

### 1. 前置条件

在运行测试之前，确保：

```bash
# 1. 安装 AgentCore CLI
pip install bedrock-agentcore-cli

# 2. 验证 CLI 安装
agentcore --version

# 3. 配置 AWS 凭证
aws configure

# 4. 部署代理到云端
./deploy.sh
# 或
agentcore deploy

# 5. 验证部署状态
agentcore describe
```

### 2. 运行测试

```bash
# 运行所有云端属性测试
python -m pytest test_cloud_deployment_property.py -v

# 或直接运行脚本
python test_cloud_deployment_property.py
```

## 测试内容

### 测试 1: 基本响应
验证云端代理能够响应各种用户输入。

### 测试 2: Memory 服务集成
验证云端代理能够存储和检索对话历史。

**前置条件**: 需要配置 `MEMORY_ID` 环境变量

```bash
export MEMORY_ID=your_memory_id
```

### 测试 3: Code Interpreter 服务
验证云端代理能够执行 Python 代码。

### 测试 4: Browser Tool 服务
验证云端代理能够访问网页内容。

**注意**: 此测试较慢，标记为 `@pytest.mark.slow`

### 测试 5: Gateway 服务集成
验证云端代理能够调用 Gateway 工具。

**前置条件**: 需要配置 Gateway（`gateway_config.json` 存在）

### 测试 6: 部署状态验证
验证代理已成功部署且状态为 ACTIVE。

## 测试选项

### 跳过慢速测试

```bash
python -m pytest test_cloud_deployment_property.py -v -m "not slow"
```

### 运行特定测试

```bash
# 只运行基本响应测试
python -m pytest test_cloud_deployment_property.py::test_property_cloud_agent_basic_response -v

# 只运行 Memory 测试
python -m pytest test_cloud_deployment_property.py::test_property_cloud_agent_memory_integration -v
```

### 查看详细输出

```bash
python -m pytest test_cloud_deployment_property.py -v -s
```

## 测试跳过说明

测试会在以下情况下自动跳过：

1. **AgentCore CLI 不可用**
   - 原因: 未安装 `bedrock-agentcore-cli`
   - 解决: `pip install bedrock-agentcore-cli`

2. **未找到已部署的代理**
   - 原因: 代理未部署到云端
   - 解决: 运行 `agentcore deploy`

3. **Memory 测试跳过**
   - 原因: `MEMORY_ID` 环境变量未设置
   - 解决: `export MEMORY_ID=your_memory_id`

4. **Gateway 测试跳过**
   - 原因: `gateway_config.json` 文件不存在
   - 解决: 运行 `python setup_gateway.py`

## 环境变量

```bash
# AWS 区域（默认: us-west-2）
export AWS_REGION=us-west-2

# Memory ID（可选，用于 Memory 测试）
export MEMORY_ID=your_memory_id

# Gateway 配置文件（默认: gateway_config.json）
export GATEWAY_CONFIG_FILE=gateway_config.json
```

## 故障排除

### 问题 1: CLI 不可用

```
✗ AgentCore CLI 不可用
  请安装: pip install bedrock-agentcore-cli
```

**解决方案**:
```bash
pip install bedrock-agentcore-cli
agentcore --version
```

### 问题 2: 未找到部署

```
✗ 未找到已部署的代理
  请先部署代理: ./deploy.sh 或 agentcore deploy
```

**解决方案**:
```bash
# 检查部署状态
agentcore describe

# 如果没有部署，执行部署
agentcore deploy

# 等待部署完成
agentcore describe
```

### 问题 3: 测试超时

如果测试超时，可能的原因：
- 网络延迟较高
- AgentCore 服务响应慢
- 代理处理时间长

**解决方案**:
- 检查网络连接
- 查看部署日志: `agentcore logs --tail 100`
- 增加超时时间（修改测试代码中的 `timeout` 参数）

### 问题 4: 测试失败

如果测试失败，检查：

1. **部署状态**:
   ```bash
   agentcore describe
   ```
   确保状态为 `ACTIVE`

2. **IAM 权限**:
   ```bash
   aws sts get-caller-identity
   ```
   确保有足够的权限

3. **服务日志**:
   ```bash
   agentcore logs --tail 100
   ```
   查看详细错误信息

4. **环境配置**:
   - 检查 `MEMORY_ID` 是否正确
   - 检查 `gateway_config.json` 是否存在
   - 检查 AWS 区域配置

## 测试输出示例

### 成功情况

```
============================= test session starts ==============================
test_cloud_deployment_property.py::test_property_cloud_agent_basic_response PASSED
test_cloud_deployment_property.py::test_property_cloud_agent_memory_integration PASSED
test_cloud_deployment_property.py::test_property_cloud_agent_code_interpreter PASSED
test_cloud_deployment_property.py::test_property_cloud_agent_browser_tool PASSED
test_cloud_deployment_property.py::test_property_cloud_agent_gateway_integration PASSED
test_cloud_deployment_property.py::test_cloud_deployment_status PASSED

============================== 6 passed in 120.45s =============================
```

### 跳过情况

```
============================= test session starts ==============================
test_cloud_deployment_property.py::test_property_cloud_agent_basic_response SKIPPED
test_cloud_deployment_property.py::test_property_cloud_agent_memory_integration SKIPPED
test_cloud_deployment_property.py::test_property_cloud_agent_code_interpreter SKIPPED
test_cloud_deployment_property.py::test_property_cloud_agent_browser_tool SKIPPED
test_cloud_deployment_property.py::test_property_cloud_agent_gateway_integration SKIPPED
test_cloud_deployment_property.py::test_cloud_deployment_status SKIPPED

============================== 6 skipped in 1.29s ===============================
```

## 与其他测试的关系

| 测试文件 | 测试类型 | 运行位置 | 用途 |
|---------|---------|---------|------|
| `test_local_service_integration_property.py` | 属性测试 | 本地 | 验证本地代理能调用云端服务 |
| `test_deployment.py` | 集成测试 | 云端 | 验证云端部署的功能 |
| `test_cloud_deployment_property.py` | 属性测试 | 云端 | 验证云端代理的通用属性 |

## 最佳实践

1. **开发流程**:
   - 本地开发 → 本地测试 → 部署到云端 → 云端测试

2. **测试顺序**:
   - 先运行 `test_local_service_integration_property.py`
   - 再运行 `test_deployment.py`
   - 最后运行 `test_cloud_deployment_property.py`

3. **持续验证**:
   - 每次部署后运行云端测试
   - 定期运行完整测试套件
   - 监控测试结果和日志

4. **调试技巧**:
   - 使用 `-v -s` 查看详细输出
   - 使用 `agentcore logs` 查看运行时日志
   - 逐个运行测试定位问题

## 相关文档

- [CLOUD_DEPLOYMENT_PROPERTY_TEST_SUMMARY.md](CLOUD_DEPLOYMENT_PROPERTY_TEST_SUMMARY.md) - 详细测试总结
- [docs/deployment.md](docs/deployment.md) - 部署文档
- [README.md](README.md) - 项目文档
- [test_deployment.py](test_deployment.py) - 云端集成测试

## 支持

如有问题，请：
1. 查看 [故障排除](#故障排除) 部分
2. 检查 [相关文档](#相关文档)
3. 查看 AgentCore 日志: `agentcore logs --tail 100`
4. 参考 AWS Bedrock AgentCore 文档
