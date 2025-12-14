# AgentCore Runtime 使用说明

## 概述

AgentCore Runtime 是 AWS Bedrock AgentCore 的无服务器运行时服务，负责代理的部署、扩展和执行。Runtime 提供托管的容器环境，自动处理基础设施管理、扩展和监控。

## 运行模式

### 本地运行模式

在本地开发阶段，代理逻辑在本地 Python 进程中运行：

**特点**：
- 代理代码在本地执行
- 通过 boto3 调用云端 AgentCore 服务
- 快速迭代，无需部署
- 适合开发和调试

**架构**：
```
本地 Python 进程
├── Strands Agent (本地运行)
│   ├── LLM 推理 (调用 Bedrock API)
│   └── 工具调用 (调用 AgentCore 服务 API)
└── HTTP 服务器 (BedrockAgentCoreApp)
```

### 云端运行模式

部署到 AgentCore Runtime 后，代理在托管容器中运行：

**特点**：
- 代理代码在 AWS 托管容器中执行
- 自动扩展和负载均衡
- 生产级可靠性和性能
- 集成 CloudWatch 监控

**架构**：
```
AgentCore Runtime (托管容器)
├── Strands Agent (云端运行)
│   ├── LLM 推理 (通过 IAM 角色)
│   └── 工具调用 (通过 VPC 或公网)
└── Runtime API (处理调用请求)
```

## 入口点函数

### 定义入口点

Runtime 需要一个入口点函数来处理每个用户请求：

```python
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# 创建应用实例
app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload, context):
    """
    处理每个用户请求的入口点函数
    
    Args:
        payload: 请求负载，包含用户输入
            {
                "prompt": str,  # 用户输入文本
                "session_id": str  # 可选，会话标识符
            }
        
        context: 运行时上下文，包含会话信息
            - session_id: 会话 ID
            - request_id: 请求 ID
            - invoked_function_arn: 函数 ARN（云端）
    
    Returns:
        str: 代理响应文本
    """
    # 提取用户输入
    user_input = payload.get("prompt", "")
    
    # 更新会话 ID（如果在云端运行）
    if hasattr(context, 'session_id'):
        agent.state.set("session_id", context.session_id)
    
    # 调用代理处理请求
    response = agent(user_input)
    
    # 返回响应文本
    return response.message['content'][0]['text']
```

### 入口点参数

#### payload 对象

包含用户请求数据：

```python
{
    "prompt": "用户输入的文本",
    "session_id": "可选的会话 ID",
    # 可以添加自定义字段
    "user_id": "用户标识",
    "metadata": {...}
}
```

#### context 对象

包含运行时上下文信息：

```python
# 本地运行时
context.session_id = None  # 本地模式没有会话 ID

# 云端运行时
context.session_id = "session-123"  # Runtime 提供的会话 ID
context.request_id = "request-456"  # 请求 ID
context.invoked_function_arn = "arn:aws:..."  # 函数 ARN
```

### 错误处理

入口点函数应该处理所有可能的错误：

```python
from error_handlers import create_error_response, log_error_with_context

@app.entrypoint
def invoke(payload, context):
    try:
        user_input = payload.get("prompt", "")
        
        # 验证输入
        if not user_input:
            return "请提供输入内容"
        
        # 更新会话 ID
        if hasattr(context, 'session_id'):
            agent.state.set("session_id", context.session_id)
        
        # 调用代理
        response = agent(user_input)
        return response.message['content'][0]['text']
        
    except Exception as e:
        # 记录错误
        log_error_with_context(e, "处理用户请求", {
            "user_input": user_input[:50],
            "session_id": getattr(context, 'session_id', 'unknown')
        })
        
        # 返回友好的错误消息
        return create_error_response(e, "处理您的请求")
```

## 本地运行

### 启动本地服务器

```python
if __name__ == "__main__":
    # 本地运行模式
    app.run()
```

运行代理：

```bash
# 激活虚拟环境
source .venv/bin/activate

# 启动代理
python agent.py

# 输出：
# Starting AgentCore app on http://localhost:8000
# Press Ctrl+C to stop
```

### 本地调用

启动后，可以通过 HTTP 请求调用代理：

```bash
# 使用 curl
curl -X POST http://localhost:8000/invoke \
  -H "Content-Type: application/json" \
  -d '{"prompt": "你好，请介绍一下自己"}'

# 使用 Python
import requests

response = requests.post(
    "http://localhost:8000/invoke",
    json={"prompt": "你好，请介绍一下自己"}
)
print(response.json())
```

### 本地测试脚本

创建测试脚本 `test_local.py`：

```python
#!/usr/bin/env python3
"""本地测试脚本"""

import requests
import json

def test_agent(prompt):
    """测试代理响应"""
    response = requests.post(
        "http://localhost:8000/invoke",
        json={"prompt": prompt}
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"用户: {prompt}")
        print(f"代理: {result}")
        print("-" * 60)
    else:
        print(f"错误: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    # 测试基本对话
    test_agent("你好")
    
    # 测试 Memory
    test_agent("我的名字是张三")
    test_agent("我的名字是什么？")
    
    # 测试 Code Interpreter
    test_agent("计算斐波那契数列的前 10 个数")
    
    # 测试 Browser Tool
    test_agent("访问 https://example.com 并告诉我页面标题")
```

运行测试：

```bash
python test_local.py
```

## 云端部署

### 部署前准备

1. **确保代码可以本地运行**：

```bash
# 测试本地运行
python agent.py

# 在另一个终端测试调用
curl -X POST http://localhost:8000/invoke \
  -H "Content-Type: application/json" \
  -d '{"prompt": "测试"}'
```

2. **配置 AWS 凭证**：

```bash
# 配置凭证
aws configure

# 验证凭证
aws sts get-caller-identity
```

3. **安装 AgentCore CLI**：

```bash
pip install bedrock-agentcore-cli
```

### 配置代理

使用 `agentcore configure` 命令配置代理：

```bash
# 配置入口点
agentcore configure -e agent.py

# 输出：
# ✓ 配置已保存
# 入口点: agent.py
# 函数: invoke
```

配置文件保存在 `.agentcore/config.json`：

```json
{
  "entrypoint": "agent.py",
  "function": "invoke",
  "region": "us-west-2",
  "runtime": "python3.10"
}
```

### 部署到云端

```bash
# 部署代理
agentcore deploy

# 输出：
# 正在打包代码...
# 正在上传到 S3...
# 正在创建 Runtime 资源...
# ✓ 部署成功
# 
# Agent ARN: arn:aws:bedrock-agentcore:us-west-2:123456789012:agent/my-agent
# Endpoint: https://xxxxx.execute-api.us-west-2.amazonaws.com/prod
```

### 部署选项

```bash
# 指定代理名称
agentcore deploy --name my-demo-agent

# 指定区域
agentcore deploy --region us-west-2

# 指定 IAM 角色
agentcore deploy --role-arn arn:aws:iam::123456789012:role/MyAgentRole

# 指定环境变量
agentcore deploy --env MEMORY_ID=mem-123 --env LOG_LEVEL=INFO

# 查看所有选项
agentcore deploy --help
```

## 云端调用

### 使用 AgentCore CLI

```bash
# 调用代理
agentcore invoke '{"prompt": "你好"}' --session-id test-session

# 输出：
# 你好！我是一个基于 AWS Bedrock AgentCore 的智能代理...

# 流式调用
agentcore invoke '{"prompt": "讲个故事"}' --stream

# 指定代理
agentcore invoke '{"prompt": "你好"}' --agent-name my-demo-agent
```

### 使用 Python SDK

```python
import boto3
import json

# 创建客户端
client = boto3.client('bedrock-agentcore-runtime', region_name='us-west-2')

# 调用代理
response = client.invoke_agent(
    agentId='agent-id',
    sessionId='session-123',
    inputText='你好'
)

# 处理响应
for event in response['completion']:
    if 'chunk' in event:
        chunk = event['chunk']
        print(chunk['bytes'].decode('utf-8'), end='')
```

### 使用 HTTP API

```bash
# 获取 API 端点
ENDPOINT=$(agentcore describe --output json | jq -r '.endpoint')

# 调用 API
curl -X POST $ENDPOINT/invoke \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(aws sts get-session-token --output text --query 'Credentials.SessionToken')" \
  -d '{"prompt": "你好", "session_id": "test-session"}'
```

## 会话管理

### 会话 ID

会话 ID 用于跨多个请求维护对话上下文：

```python
@app.entrypoint
def invoke(payload, context):
    # 从 context 获取会话 ID（云端）
    session_id = getattr(context, 'session_id', None)
    
    # 或从 payload 获取（本地或自定义）
    if not session_id:
        session_id = payload.get('session_id', 'default')
    
    # 更新代理状态
    agent.state.set("session_id", session_id)
    
    # 处理请求...
```

### 会话状态

使用 Agent 的 state 对象管理会话状态：

```python
# 设置状态
agent.state.set("session_id", session_id)
agent.state.set("user_name", "张三")

# 获取状态
session_id = agent.state.get("session_id", "default")
user_name = agent.state.get("user_name")

# 清除状态
agent.state.clear()
```

### 会话持久化

使用 Memory 服务持久化会话数据：

```python
from bedrock_agentcore.memory import MemoryClient

memory_client = MemoryClient(region_name='us-west-2')

# 保存会话数据
memory_client.create_event(
    memory_id=MEMORY_ID,
    actor_id="user",
    session_id=session_id,
    messages=[(content, role)]
)

# 加载会话历史
turns = memory_client.get_last_k_turns(
    memory_id=MEMORY_ID,
    actor_id="user",
    session_id=session_id,
    k=5
)
```

## 监控和日志

### CloudWatch 日志

Runtime 自动将日志发送到 CloudWatch：

```bash
# 查看实时日志
agentcore logs --tail

# 查看最近 100 行日志
agentcore logs --tail 100

# 查看特定时间范围的日志
agentcore logs --start-time 2025-01-10T10:00:00 --end-time 2025-01-10T11:00:00

# 过滤日志
agentcore logs --filter-pattern "ERROR"
```

### 日志记录

在代码中添加日志：

```python
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

@app.entrypoint
def invoke(payload, context):
    # 记录请求
    logger.info(f"收到请求: {payload.get('prompt', '')[:50]}")
    
    try:
        response = agent(payload.get("prompt", ""))
        
        # 记录成功
        logger.info(f"请求处理成功")
        return response.message['content'][0]['text']
        
    except Exception as e:
        # 记录错误
        logger.error(f"请求处理失败: {str(e)}", exc_info=True)
        raise
```

### CloudWatch 指标

Runtime 自动收集以下指标：

- **调用次数**：总请求数
- **错误次数**：失败请求数
- **持续时间**：请求处理时间
- **并发执行数**：同时处理的请求数

查看指标：

```bash
# 使用 AWS CLI
aws cloudwatch get-metric-statistics \
  --namespace AWS/BedrockAgentCore \
  --metric-name Invocations \
  --dimensions Name=AgentName,Value=my-agent \
  --start-time 2025-01-10T00:00:00Z \
  --end-time 2025-01-10T23:59:59Z \
  --period 3600 \
  --statistics Sum
```

## 更新和版本管理

### 更新代理

修改代码后重新部署：

```bash
# 重新部署
agentcore deploy

# 输出：
# 检测到代码更改
# 正在更新代理...
# ✓ 更新成功
```

### 版本管理

Runtime 支持版本管理：

```bash
# 创建新版本
agentcore deploy --create-version

# 列出所有版本
agentcore list-versions

# 回滚到特定版本
agentcore rollback --version 2

# 删除旧版本
agentcore delete-version --version 1
```

### 别名管理

使用别名管理不同环境：

```bash
# 创建别名
agentcore create-alias --name prod --version 3

# 更新别名
agentcore update-alias --name prod --version 4

# 调用特定别名
agentcore invoke '{"prompt": "你好"}' --alias prod
```

## 性能优化

### 冷启动优化

减少冷启动时间：

1. **最小化依赖**：只安装必需的包
2. **延迟加载**：在需要时才导入模块
3. **预热**：定期调用保持容器活跃

```python
# 延迟加载示例
@app.entrypoint
def invoke(payload, context):
    # 只在需要时导入
    if "代码" in payload.get("prompt", ""):
        from strands_tools.code_interpreter import AgentCoreCodeInterpreter
        # 使用 Code Interpreter
```

### 并发控制

配置并发限制：

```bash
# 设置最大并发数
agentcore deploy --max-concurrency 10

# 设置预留并发
agentcore deploy --reserved-concurrency 5
```

### 超时配置

配置请求超时：

```bash
# 设置超时时间（秒）
agentcore deploy --timeout 300
```

## 故障排除

### 问题：部署失败

**症状**：
```
Error: Failed to deploy agent
```

**诊断步骤**：
```bash
# 1. 检查本地是否可以运行
python agent.py

# 2. 检查 AWS 凭证
aws sts get-caller-identity

# 3. 检查 IAM 权限
aws iam get-user

# 4. 查看详细错误
agentcore deploy --verbose
```

### 问题：调用超时

**症状**：
```
Error: Request timeout
```

**解决方法**：
```bash
# 增加超时时间
agentcore deploy --timeout 600

# 优化代码性能
# - 减少不必要的 API 调用
# - 使用缓存
# - 并行处理
```

### 问题：内存不足

**症状**：
```
Error: Out of memory
```

**解决方法**：
```bash
# 增加内存限制
agentcore deploy --memory 2048

# 优化内存使用
# - 及时释放资源
# - 避免加载大文件
# - 使用流式处理
```

## 最佳实践

### 1. 代码组织

```python
# 将初始化代码放在模块级别
memory_client = MemoryClient(region_name='us-west-2')
agent = Agent(...)

# 入口点函数保持简洁
@app.entrypoint
def invoke(payload, context):
    return agent(payload.get("prompt", ""))
```

### 2. 错误处理

```python
@app.entrypoint
def invoke(payload, context):
    try:
        # 处理请求
        pass
    except Exception as e:
        # 记录错误
        logger.error(f"错误: {e}", exc_info=True)
        # 返回友好消息
        return "抱歉，处理请求时发生错误"
```

### 3. 环境配置

```python
import os

# 使用环境变量配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')
MEMORY_ID = os.getenv('MEMORY_ID')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# 部署时设置环境变量
# agentcore deploy --env MEMORY_ID=mem-123
```

### 4. 测试

```python
# 本地测试
if __name__ == "__main__":
    # 测试入口点函数
    class MockContext:
        session_id = "test-session"
    
    result = invoke(
        {"prompt": "测试"},
        MockContext()
    )
    print(result)
    
    # 启动服务器
    app.run()
```

## 相关资源

- [AgentCore Runtime 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-runtime.html)
- [BedrockAgentCoreApp API](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agentcore_InvokeAgent.html)
- [CloudWatch 日志](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/)
- [IAM 角色配置](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
