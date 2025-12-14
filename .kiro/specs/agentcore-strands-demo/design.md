# 设计文档

## 概述

本 Demo 应用展示如何使用 Strands Agent 框架构建智能代理，并集成 AWS Bedrock AgentCore 的核心服务。应用分为两个阶段：本地开发阶段和云端部署阶段。

**关键理解**：
- **AgentCore 服务都是云端托管的**：Memory、Gateway、Code Interpreter、Browser 都运行在 AWS 云端
- **本地 vs 云端的区别在于代理逻辑的运行位置**：
  - 本地开发：代理逻辑在本地 Python 进程中运行，通过 AWS API 调用云端 AgentCore 服务
  - 云端部署：代理逻辑在 AgentCore Runtime 托管容器中运行，通过 AWS API 调用云端 AgentCore 服务

**本地开发阶段**：
- 在本地环境中实现代理逻辑和工具集成
- 使用本地 Python 环境运行代理代码
- 通过 boto3 客户端调用云端 AgentCore 服务 API
- 优势：快速迭代，无需每次都部署

**云端部署阶段**：
- 使用 AgentCore CLI 将代理代码部署到 AWS
- 代理在 AgentCore Runtime 托管容器中运行
- 同样调用云端 AgentCore 服务 API
- 优势：生产级运行环境，自动扩展，无需管理基础设施

应用将集成以下 AgentCore 组件：
- **Runtime**: 无服务器运行时，负责代理的部署和扩展
- **Memory**: 提供短期和长期记忆能力
- **Gateway**: 将外部 API 转换为代理工具
- **Identity**: 提供身份认证和访问控制
- **Code Interpreter**: 在隔离沙箱中执行 Python 代码
- **Browser Tool**: 与网页进行交互

## 架构

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                      用户交互层                              │
│  (本地: CLI / 云端: AgentCore Runtime API)                  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  Strands Agent 核心                          │
│  - 对话管理                                                  │
│  - 工具调度                                                  │
│  - LLM 推理 (Bedrock Claude)                                │
└─────┬──────────┬──────────┬──────────┬──────────┬──────────┘
      │          │          │          │          │
      ▼          ▼          ▼          ▼          ▼
┌─────────┐ ┌────────┐ ┌────────┐ ┌──────────┐ ┌──────────┐
│ Memory  │ │Gateway │ │  Code  │ │ Browser  │ │ Identity │
│ Service │ │ (MCP)  │ │Interp. │ │   Tool   │ │ Service  │
└─────────┘ └────────┘ └────────┘ └──────────┘ └──────────┘
```

### 本地开发架构

在本地开发阶段，应用直接通过 AWS SDK (boto3) 调用 AgentCore 服务：

```
本地 Python 进程
├── Strands Agent
│   ├── BedrockModel (通过 AWS 凭证调用 Bedrock)
│   └── 工具集成
│       ├── Memory Client (boto3 → AWS AgentCore Memory API)
│       ├── Gateway Client (MCP over HTTP → AWS AgentCore Gateway)
│       ├── Code Interpreter Client (boto3 → AWS AgentCore Code Interpreter API)
│       └── Browser Client (boto3 + Playwright → AWS AgentCore Browser API)
└── BedrockAgentCoreApp (本地运行模式)
```

**重要说明**：
- **所有 AgentCore 服务都是 AWS 托管的云端服务**：
  - Memory：云端托管的记忆存储服务
  - Gateway：云端托管的 API 网关服务
  - Code Interpreter：云端托管的代码执行服务
  - Browser Tool：云端托管的浏览器服务
- 即使在本地开发时，所有这些服务都通过 AWS API 调用云端
- 需要配置 AWS 凭证和相应的 IAM 权限
- 本地开发的优势是可以快速迭代代理逻辑，而无需每次都部署到 Runtime
- 本地 vs 云端的区别：
  - **本地开发**：代理逻辑在本地 Python 进程中运行，调用云端 AgentCore 服务
  - **云端部署**：代理逻辑在 AgentCore Runtime 托管容器中运行，调用云端 AgentCore 服务

### 云端部署架构

部署到 AgentCore Runtime 后，应用运行在托管容器中：

```
AgentCore Runtime (托管容器)
├── Strands Agent
│   ├── BedrockModel (通过 IAM 角色)
│   └── 工具集成 (通过 VPC 或公网)
└── 入口点函数 (处理 Runtime 调用)
```

## 组件和接口

### 1. Strands Agent 核心

**职责**：
- 管理对话上下文
- 调用 LLM 进行推理
- 协调工具调用
- 处理用户输入和生成响应

**接口**：
```python
from strands import Agent
from strands.models import BedrockModel

# 创建模型
model = BedrockModel(
    model_id="global.anthropic.claude-sonnet-4-5-20250929-v1:0",
    region_name="us-west-2",
    temperature=0.7,
    max_tokens=4096
)

# 创建代理
agent = Agent(
    model=model,
    tools=[tool1, tool2, ...],
    system_prompt="系统提示词",
    hooks=[hook1, hook2, ...]
)

# 调用代理
response = agent("用户输入")
```

### 2. AgentCore Memory 集成

**职责**：
- 存储对话历史（短期记忆）
- 提取和存储用户偏好和事实（长期记忆）
- 跨会话检索相关信息

**接口**：
```python
from bedrock_agentcore.memory import MemoryClient

# 初始化客户端
memory_client = MemoryClient(region_name='us-west-2')

# 创建记忆资源
memory = memory_client.create_memory_and_wait(
    name="DemoMemory",
    strategies=[
        {"userPreferenceMemoryStrategy": {
            "name": "prefs",
            "namespaces": ["/user/preferences"]
        }},
        {"semanticMemoryStrategy": {
            "name": "facts",
            "namespaces": ["/user/facts"]
        }}
    ],
    event_expiry_days=30
)

# 存储事件
memory_client.create_event(
    memory_id=memory_id,
    actor_id="user",
    session_id=session_id,
    messages=[(content, role)]
)

# 检索历史
turns = memory_client.get_last_k_turns(
    memory_id=memory_id,
    actor_id="user",
    session_id=session_id,
    k=3
)
```

**调用方式**：
- 通过 Strands Hooks 自动集成
- `on_agent_initialized`: 加载历史对话
- `on_message_added`: 保存新消息

### 3. AgentCore Gateway 集成

**职责**：
- 将自定义 MCP 服务器暴露为代理工具
- 处理 OAuth 认证
- 提供工具发现和调用接口

**Demo MCP 服务器场景**：

为了演示 Gateway 功能，我们将创建一个简单的天气查询 MCP 服务器：

**场景**：用户询问某个城市的天气信息
**功能**：
1. `get_weather` - 获取指定城市的当前天气
   - 输入：城市名称
   - 输出：温度、天气状况、湿度
2. `get_forecast` - 获取指定城市的未来天气预报
   - 输入：城市名称、天数
   - 输出：未来几天的天气预报

**实现方式**：
- 创建一个简单的 Python MCP 服务器（使用 `mcp` 库）
- 使用模拟数据或调用免费天气 API（如 OpenWeatherMap）
- 通过 AgentCore Gateway 将 MCP 服务器暴露给代理

**接口**：
```python
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# 创建 Gateway
client = GatewayClient(region_name="us-west-2")
gateway = client.create_mcp_gateway(
    name="DemoWeatherGateway",
    role_arn=None,  # 自动创建 IAM 角色
    authorizer_config=cognito_config,
    enable_semantic_search=True
)

# 添加 MCP 服务器目标
# 方式 1：使用 Lambda 托管 MCP 服务器
target = client.create_mcp_gateway_target(
    gateway=gateway,
    name="WeatherMCPServer",
    target_type="lambda",
    target_payload={
        "lambdaArn": "arn:aws:lambda:us-west-2:account:function:weather-mcp-server"
    }
)

# 方式 2：使用本地运行的 MCP 服务器（开发测试）
# 通过 ngrok 或类似工具暴露本地服务器
target = client.create_mcp_gateway_target(
    gateway=gateway,
    name="WeatherMCPServer",
    target_type="openapi",
    target_payload={
        "url": "https://your-mcp-server-url.com"
    }
)

# 获取访问令牌
access_token = client.get_access_token_for_cognito(client_info)

# 通过 MCP 调用工具
async with streamablehttp_client(gateway_url, headers={"Authorization": f"Bearer {access_token}"}) as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        # tools 将包含 get_weather 和 get_forecast
```

**调用方式**：
- 异步获取 Gateway 工具列表
- 将工具注册到 Strands Agent
- Agent 根据用户查询自动调用相应工具

**示例对话**：
```
用户：北京今天天气怎么样？
代理：[调用 get_weather("北京")]
代理：北京今天晴天，温度 25°C，湿度 60%。

用户：未来三天的天气预报呢？
代理：[调用 get_forecast("北京", 3)]
代理：未来三天北京天气：
      明天：多云，22-28°C
      后天：小雨，18-24°C
      大后天：晴，20-26°C
```

### 4. Code Interpreter 集成

**职责**：
- 在隔离沙箱中执行 Python 代码
- 返回执行结果或错误信息
- 支持数据分析和可视化

**接口**：
```python
from strands_tools.code_interpreter import AgentCoreCodeInterpreter

# 初始化工具
code_interpreter_tool = AgentCoreCodeInterpreter(region="us-west-2")

# 添加到 Agent
agent = Agent(
    tools=[code_interpreter_tool.code_interpreter],
    system_prompt="你是一个可以执行代码的助手"
)

# 直接调用（不通过 Agent）
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter

code_client = CodeInterpreter('us-west-2')
code_client.start()
try:
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": 'print("Hello World")'
    })
finally:
    code_client.stop()
```

**调用方式**：
- 作为 Strands 工具集成
- Agent 根据需要自动调用
- 支持直接 API 调用

### 5. Browser Tool 集成

**职责**：
- 在托管 Chrome 浏览器中访问网页
- 提取网页内容
- 执行网页交互操作

**接口**：
```python
from strands_tools.browser import AgentCoreBrowser

# 初始化工具
browser_tool = AgentCoreBrowser(region="us-west-2")

# 添加到 Agent
agent = Agent(
    tools=[browser_tool.browser],
    system_prompt="你是一个可以浏览网页的助手"
)

# 使用 Playwright 直接控制
from bedrock_agentcore.tools.browser_client import browser_session
from playwright.async_api import async_playwright

with browser_session('us-west-2') as client:
    ws_url, headers = client.generate_ws_headers()
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(ws_url, headers=headers)
        page = browser.contexts[0].pages[0]
        await page.goto("https://example.com")
```

**调用方式**：
- 作为 Strands 工具集成
- Agent 根据需要自动调用
- 支持 Playwright 直接控制

### 6. Identity 服务集成

**职责**：
- 管理 AWS 凭证和 IAM 角色
- 提供服务间认证
- 控制资源访问权限

**接口**：
```python
# 本地开发：使用 AWS CLI 配置的凭证
# 通过环境变量或 ~/.aws/credentials

# 云端部署：使用 IAM 执行角色
# 在 agentcore deploy 时自动配置

# Gateway OAuth 认证
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

client = GatewayClient(region_name="us-west-2")
cognito_response = client.create_oauth_authorizer_with_cognito(gateway_name)
access_token = client.get_access_token_for_cognito(cognito_response["client_info"])
```

**调用方式**：
- 本地：AWS CLI 凭证
- 云端：IAM 执行角色
- Gateway：OAuth 令牌

### 7. Runtime 入口点

**职责**：
- 处理 Runtime 调用请求
- 管理会话状态
- 返回响应

**接口**：
```python
from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload, context):
    """
    处理每个用户请求
    payload: {"prompt": "用户输入"}
    context: 包含 session_id 等运行时信息
    """
    # 更新会话 ID
    if hasattr(context, 'session_id'):
        agent.state.set("session_id", context.session_id)
    
    # 处理请求
    response = agent(payload.get("prompt", "Hello"))
    return response.message['content'][0]['text']

if __name__ == "__main__":
    app.run()  # 本地运行
```

**调用方式**：
- 本地：`python agent.py` 启动 HTTP 服务器
- 云端：AgentCore Runtime 自动调用入口点

## 数据模型

### 用户请求
```python
{
    "prompt": str,  # 用户输入文本
    "session_id": str  # 可选，会话标识符
}
```

### 代理响应
```python
{
    "message": {
        "content": [
            {
                "type": "text",
                "text": str  # 代理响应文本
            }
        ],
        "role": "assistant"
    }
}
```

### Memory 事件
```python
{
    "memory_id": str,
    "actor_id": str,
    "session_id": str,
    "messages": [
        (content: str, role: str)
    ]
}
```

### Gateway 工具定义
```python
{
    "name": str,
    "description": str,
    "inputSchema": {
        "type": "object",
        "properties": {...},
        "required": [...]
    }
}
```

### Code Interpreter 请求
```python
{
    "language": "python",
    "code": str
}
```

### Browser 会话
```python
{
    "session_id": str,
    "ws_url": str,
    "headers": dict
}
```

## 正确性属性

*属性是一个特征或行为，应该在系统的所有有效执行中保持为真。属性本质上是关于系统应该做什么的正式陈述。属性作为人类可读规范和机器可验证正确性保证之间的桥梁。*


### 属性反思

在分析所有可测试的验收标准后，我识别出以下冗余和可合并的属性：

1. **Memory 相关属性可以合并**：属性 2（存储对话）和属性 3（检索上下文）可以合并为一个往返属性，验证存储后能正确检索
2. **Gateway 工具调用属性可以合并**：属性 5（调用 API）和属性 6（返回结果）可以合并为一个完整的工具调用往返属性
3. **Code Interpreter 属性可以合并**：属性 8（调用服务）、属性 9（接收结果）和属性 10（整合响应）可以合并为一个代码执行往返属性
4. **Browser Tool 属性可以合并**：属性 12（调用服务）、属性 13（接收内容）和属性 14（提供内容）可以合并为一个浏览器访问往返属性

合并后，我们将有更简洁且更全面的属性集合，每个属性提供独特的验证价值。

### 正确性属性列表

**属性 1：代理响应生成**
*对于任何*用户输入，代理应该生成一个非空的响应
**验证：需求 1.3**

**属性 2：Memory 往返一致性**
*对于任何*对话消息，存储到 Memory 后再检索应该返回相同的内容
**验证：需求 2.2, 2.3, 2.4, 2.5**

**属性 3：Gateway 工具调用完整性**
*对于任何*通过 Gateway 注册的工具，调用该工具应该返回结果并传递给代理
**验证：需求 3.3, 3.4**

**属性 4：Code Interpreter 执行往返**
*对于任何*有效的 Python 代码，通过 Code Interpreter 执行应该返回结果或错误，并整合到代理响应中
**验证：需求 4.2, 4.3, 4.4**

**属性 5：Browser Tool 访问往返**
*对于任何*有效的 URL，通过 Browser Tool 访问应该返回网页内容，并提供给代理分析
**验证：需求 5.2, 5.3, 5.4**

**属性 6：认证凭证有效性**
*对于任何*AgentCore 服务调用，应该使用有效的认证凭证
**验证：需求 6.2, 6.4**

**属性 7：错误处理完整性**
*对于任何*服务调用失败，应用应该捕获错误并提供有意义的反馈
**验证：需求 8.4**

**属性 8：本地服务集成**
*对于任何*本地运行的代理，应该能够成功调用所有集成的 AgentCore 服务
**验证：需求 9.2**

**属性 9：云端服务响应**
*对于任何*部署到云端的代理，应该能够响应用户请求并使用云端 AgentCore 服务
**验证：需求 10.5**

## 错误处理

### 1. 认证错误

**场景**：AWS 凭证无效或过期

**处理策略**：
- 捕获 `botocore.exceptions.NoCredentialsError`
- 提供清晰的错误消息，指导用户配置凭证
- 对于 Gateway OAuth 令牌过期，自动刷新或提示重新获取

**示例**：
```python
try:
    memory_client.create_event(...)
except NoCredentialsError:
    print("错误：未找到 AWS 凭证。请运行 'aws configure' 配置凭证。")
except ClientError as e:
    if e.response['Error']['Code'] == 'ExpiredToken':
        print("错误：AWS 令牌已过期。请刷新凭证。")
```

### 2. 服务调用错误

**场景**：AgentCore 服务不可用或请求失败

**处理策略**：
- 捕获 `ClientError` 和网络异常
- 记录详细错误信息
- 提供重试机制（可选）
- 返回用户友好的错误消息

**示例**：
```python
try:
    response = code_client.invoke("executeCode", {...})
except ClientError as e:
    error_code = e.response['Error']['Code']
    error_message = e.response['Error']['Message']
    print(f"Code Interpreter 错误 [{error_code}]: {error_message}")
    return {"error": "代码执行失败，请稍后重试"}
```

### 3. 代码执行错误

**场景**：Code Interpreter 执行的代码包含语法错误或运行时错误

**处理策略**：
- 解析执行结果中的错误信息
- 将错误信息传递给代理，让代理理解并响应
- 不中断代理的执行流程

**示例**：
```python
for event in response["stream"]:
    if "error" in event.get("result", {}):
        error_msg = event["result"]["error"]
        return f"代码执行出错：{error_msg}"
```

### 4. 网页访问错误

**场景**：Browser Tool 无法访问指定 URL

**处理策略**：
- 捕获网络超时和连接错误
- 处理 HTTP 错误状态码
- 提供替代方案或建议

**示例**：
```python
try:
    await page.goto(url, timeout=30000)
except TimeoutError:
    return {"error": f"访问 {url} 超时"}
except Exception as e:
    return {"error": f"无法访问网页：{str(e)}"}
```

### 5. Memory 服务错误

**场景**：Memory 资源不存在或访问被拒绝

**处理策略**：
- 验证 MEMORY_ID 环境变量
- 检查 IAM 权限
- 提供降级方案（不使用 Memory 继续运行）

**示例**：
```python
MEMORY_ID = os.getenv('MEMORY_ID')
if not MEMORY_ID:
    print("警告：未配置 MEMORY_ID，Memory 功能将被禁用")
    # 继续运行，但不使用 Memory
```

### 6. Gateway 连接错误

**场景**：无法连接到 Gateway 或 OAuth 令牌无效

**处理策略**：
- 验证 Gateway URL 和访问令牌
- 提供令牌刷新机制
- 降级到不使用 Gateway 工具

**示例**：
```python
try:
    async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
except Exception as e:
    print(f"Gateway 连接失败：{e}")
    print("将在不使用 Gateway 工具的情况下继续运行")
    tools = None
```

## 测试策略

### 单元测试

单元测试用于验证特定组件的功能和边缘情况：

**测试范围**：
- Memory Hook 的初始化和消息处理逻辑
- Gateway 工具发现和调用逻辑
- 错误处理函数
- 配置加载和验证

**示例测试**：
```python
def test_memory_hook_initialization():
    """测试 Memory Hook 正确加载历史对话"""
    # 创建模拟的历史数据
    # 验证 Hook 正确加载到 Agent 的系统提示中

def test_gateway_tool_discovery():
    """测试 Gateway 工具发现功能"""
    # 模拟 Gateway 响应
    # 验证工具列表正确解析

def test_error_handling_no_credentials():
    """测试缺少凭证时的错误处理"""
    # 移除 AWS 凭证
    # 验证错误消息清晰且有帮助
```

### 属性测试

属性测试用于验证通用属性在各种输入下都成立：

**测试框架**：使用 Python 的 `hypothesis` 库进行属性测试

**测试范围**：
- 属性 1：代理响应生成
- 属性 2：Memory 往返一致性
- 属性 3：Gateway 工具调用完整性
- 属性 4：Code Interpreter 执行往返
- 属性 5：Browser Tool 访问往返
- 属性 6：认证凭证有效性
- 属性 7：错误处理完整性
- 属性 8：本地服务集成
- 属性 9：云端服务响应

**示例测试**：
```python
from hypothesis import given, strategies as st

@given(st.text(min_size=1))
def test_agent_response_generation(user_input):
    """属性 1：代理应该为任何输入生成响应"""
    response = agent(user_input)
    assert response is not None
    assert len(response.message['content']) > 0
    assert response.message['content'][0]['text'] != ""

@given(st.text(min_size=1), st.text(min_size=1))
def test_memory_roundtrip(session_id, message_content):
    """属性 2：Memory 往返一致性"""
    # 存储消息
    memory_client.create_event(
        memory_id=MEMORY_ID,
        actor_id="user",
        session_id=session_id,
        messages=[(message_content, "user")]
    )
    
    # 检索消息
    turns = memory_client.get_last_k_turns(
        memory_id=MEMORY_ID,
        actor_id="user",
        session_id=session_id,
        k=1
    )
    
    # 验证内容一致
    assert len(turns) > 0
    assert message_content in str(turns[0])
```

### 集成测试

集成测试验证各组件协同工作：

**测试范围**：
- 完整的用户交互流程（输入 → 代理处理 → Memory 存储 → 响应）
- Gateway 工具调用流程
- Code Interpreter 和 Browser Tool 集成
- 本地运行到云端部署的完整流程

**示例测试**：
```python
def test_full_interaction_with_memory():
    """测试完整的交互流程，包括 Memory"""
    # 第一次交互
    response1 = agent("我的名字是张三")
    assert "张三" in response1.message['content'][0]['text']
    
    # 第二次交互，验证记忆
    response2 = agent("我的名字是什么？")
    assert "张三" in response2.message['content'][0]['text']

def test_code_interpreter_integration():
    """测试 Code Interpreter 集成"""
    response = agent("计算斐波那契数列的前 10 个数")
    # 验证响应包含正确的斐波那契数列
    assert "1, 1, 2, 3, 5, 8, 13, 21, 34, 55" in response.message['content'][0]['text']
```

### 部署测试

部署测试验证应用在 AgentCore Runtime 上的运行：

**测试范围**：
- 本地构建和测试
- 部署到 AgentCore Runtime
- 云端调用和响应
- 所有 AgentCore 服务在云端的可用性

**测试步骤**：
1. 本地运行 `python agent.py` 验证功能
2. 执行 `agentcore configure -e agent.py`
3. 执行 `agentcore deploy` 部署到云端
4. 使用 `agentcore invoke` 测试云端代理
5. 验证所有服务（Memory、Gateway、Code Interpreter、Browser）在云端正常工作

## 部署架构

### 本地开发环境

**组件**：
- Python 3.10+ 虚拟环境
- Strands Agents SDK
- Bedrock AgentCore SDK
- AWS CLI 配置的凭证

**配置**：

**步骤 1：创建和激活虚拟环境**

虚拟环境可以隔离项目依赖，避免与系统 Python 包冲突：

```bash
# 创建虚拟环境（在项目根目录）
python -m venv .venv

# 激活虚拟环境
# macOS/Linux:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate

# 验证虚拟环境已激活（应该看到 (.venv) 前缀）
which python  # macOS/Linux
where python  # Windows
```

**步骤 2：安装依赖**

```bash
# 升级 pip
pip install --upgrade pip

# 安装所有依赖
pip install strands-agents bedrock-agentcore bedrock-agentcore-starter-toolkit strands-agents-tools playwright mcp

# 或使用 requirements.txt
pip install -r requirements.txt
```

**步骤 3：配置 AWS 凭证**

```bash
# 方式 1：使用 AWS CLI 配置
aws configure
# 输入 Access Key ID、Secret Access Key、Region (us-west-2)

# 方式 2：设置环境变量
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-west-2

# 验证凭证配置
aws sts get-caller-identity
```

**步骤 4：设置可选环境变量**

```bash
# 设置 Memory ID（在创建 Memory 资源后）
export MEMORY_ID=your_memory_id
```

**退出虚拟环境**：

```bash
deactivate
```

**IAM 权限要求**：

本地开发需要以下 IAM 权限才能调用 AgentCore 服务：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BedrockModelAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "*"
    },
    {
      "Sid": "AgentCoreMemoryAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateMemory",
        "bedrock-agentcore:GetMemory",
        "bedrock-agentcore:ListMemories",
        "bedrock-agentcore:DeleteMemory",
        "bedrock-agentcore:CreateEvent",
        "bedrock-agentcore:GetLastKTurns",
        "bedrock-agentcore:QueryMemory"
      ],
      "Resource": "arn:aws:bedrock-agentcore:*:*:memory/*"
    },
    {
      "Sid": "AgentCoreGatewayAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateGateway",
        "bedrock-agentcore:GetGateway",
        "bedrock-agentcore:ListGateways",
        "bedrock-agentcore:DeleteGateway",
        "bedrock-agentcore:CreateGatewayTarget",
        "bedrock-agentcore:ListGatewayTargets",
        "bedrock-agentcore:InvokeGateway"
      ],
      "Resource": "arn:aws:bedrock-agentcore:*:*:gateway/*"
    },
    {
      "Sid": "AgentCoreCodeInterpreterAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateCodeInterpreter",
        "bedrock-agentcore:GetCodeInterpreter",
        "bedrock-agentcore:ListCodeInterpreters",
        "bedrock-agentcore:DeleteCodeInterpreter",
        "bedrock-agentcore:StartCodeInterpreterSession",
        "bedrock-agentcore:InvokeCodeInterpreter",
        "bedrock-agentcore:StopCodeInterpreterSession"
      ],
      "Resource": "arn:aws:bedrock-agentcore:*:*:code-interpreter/*"
    },
    {
      "Sid": "AgentCoreBrowserAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateBrowser",
        "bedrock-agentcore:GetBrowser",
        "bedrock-agentcore:ListBrowsers",
        "bedrock-agentcore:DeleteBrowser",
        "bedrock-agentcore:StartBrowserSession",
        "bedrock-agentcore:StopBrowserSession",
        "bedrock-agentcore:ConnectBrowserAutomationStream",
        "bedrock-agentcore:ConnectBrowserLiveViewStream"
      ],
      "Resource": "arn:aws:bedrock-agentcore:*:*:browser/*"
    },
    {
      "Sid": "IAMPassRoleForGateway",
      "Effect": "Allow",
      "Action": [
        "iam:PassRole",
        "iam:CreateRole",
        "iam:AttachRolePolicy",
        "iam:GetRole"
      ],
      "Resource": "arn:aws:iam::*:role/AgentCore*"
    },
    {
      "Sid": "CognitoForGatewayAuth",
      "Effect": "Allow",
      "Action": [
        "cognito-idp:CreateUserPool",
        "cognito-idp:CreateUserPoolClient",
        "cognito-idp:DescribeUserPool",
        "cognito-idp:InitiateAuth"
      ],
      "Resource": "*"
    }
  ]
}
```

**权限说明**：
- **BedrockModelAccess**：调用 Bedrock LLM 模型
- **AgentCoreMemoryAccess**：创建和管理 Memory 资源，存储和检索对话历史
- **AgentCoreGatewayAccess**：创建和管理 Gateway，注册外部 API 工具
- **AgentCoreCodeInterpreterAccess**：创建代码执行会话，执行 Python 代码
- **AgentCoreBrowserAccess**：创建浏览器会话，访问网页
- **IAMPassRoleForGateway**：为 Gateway 创建和管理 IAM 角色
- **CognitoForGatewayAuth**：为 Gateway 创建 OAuth 认证服务器

**本地运行流程**：

1. **启动代理**：
```bash
python agent.py
```

2. **代理如何调用 Memory 服务**：
   - 本地 Python 进程通过 `bedrock_agentcore.memory.MemoryClient` 初始化客户端
   - 该客户端使用 `boto3` 调用 AWS AgentCore Memory API
   - API 调用流程：
     - `CreateMemory` - 在 AWS 云端创建 Memory 资源（首次设置）
     - `CreateEvent` - 将对话事件存储到云端 Memory
     - `GetLastKTurns` - 从云端 Memory 检索历史对话
   - 所有记忆数据存储在 AWS 云端，本地只保存 Memory ID

3. **代理如何调用 Gateway 服务**：
   - 本地 Python 进程通过 `bedrock_agentcore_starter_toolkit.operations.gateway.client.GatewayClient` 初始化客户端
   - 该客户端使用 `boto3` 调用 AWS AgentCore Gateway API
   - API 调用流程：
     - `CreateMCPGateway` - 在 AWS 云端创建 Gateway 资源（首次设置）
     - `CreateMCPGatewayTarget` - 注册外部 API 为工具
     - 通过 MCP over HTTP 连接到云端 Gateway
     - Gateway 将外部 API 转换为 MCP 工具定义
   - 工具调用通过云端 Gateway 路由到外部 API

4. **代理如何调用 Code Interpreter**：
   - 本地 Python 进程通过 `strands_tools.code_interpreter.AgentCoreCodeInterpreter` 初始化工具
   - 该工具内部使用 `boto3` 客户端调用 AWS AgentCore Code Interpreter API
   - API 调用流程：
     - `StartCodeInterpreterSession` - 在 AWS 云端创建代码执行会话
     - `InvokeCodeInterpreter` - 发送代码到云端沙箱执行
     - `StopCodeInterpreterSession` - 关闭会话
   - 执行结果通过 API 响应返回到本地代理

5. **代理如何调用 Browser Tool**：
   - 本地 Python 进程通过 `strands_tools.browser.AgentCoreBrowser` 初始化工具
   - 该工具内部使用 `boto3` 客户端和 `playwright` 库
   - API 调用流程：
     - `StartBrowserSession` - 在 AWS 云端创建托管 Chrome 浏览器会话
     - `ConnectBrowserAutomationStream` - 通过 WebSocket 连接到云端浏览器
     - Playwright 通过 CDP (Chrome DevTools Protocol) 控制云端浏览器
     - `StopBrowserSession` - 关闭浏览器会话
   - 网页内容通过 WebSocket 流式传输回本地

**本地开发的优势**：
- 快速迭代：修改代码后立即测试，无需重新部署
- 调试方便：可以使用本地调试工具
- 成本较低：只在测试时调用云端服务
- 完整功能：所有 AgentCore 服务都可以在本地调用

**运行**：
```bash
python agent.py
```

### 云端部署环境

**组件**：
- AgentCore Runtime（托管容器）
- IAM 执行角色
- VPC 配置（可选）
- CloudWatch 日志

**部署流程**：
```bash
# 1. 配置代理
agentcore configure -e agent.py

# 2. 部署到云端
agentcore deploy

# 3. 调用云端代理
agentcore invoke '{"prompt": "你好"}' --session-id test-session

# 4. 查看日志
agentcore logs --tail
```

**IAM 权限要求**：
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock-agentcore:*"
      ],
      "Resource": "*"
    }
  ]
}
```

## 性能考虑

### 响应时间

- **本地运行**：通常 2-5 秒（取决于 LLM 推理时间）
- **云端运行**：首次调用可能需要 10-15 秒（冷启动），后续调用 2-5 秒
- **Code Interpreter**：额外 1-3 秒（代码执行时间）
- **Browser Tool**：额外 3-10 秒（网页加载时间）

### 资源限制

- **Memory 事件过期**：默认 30 天
- **Code Interpreter 会话超时**：默认 900 秒（15 分钟）
- **Browser 会话超时**：默认 900 秒（15 分钟）
- **Gateway OAuth 令牌有效期**：通常 1 小时

### 优化建议

1. **使用 Memory 缓存**：减少重复的上下文加载
2. **复用 Browser 会话**：避免频繁创建和销毁会话
3. **异步工具调用**：并行执行多个工具调用
4. **限制历史对话长度**：只加载最近的 K 轮对话

## 安全考虑

### 1. 凭证管理

- 本地开发使用 AWS CLI 配置的凭证，不在代码中硬编码
- 云端部署使用 IAM 执行角色，不暴露长期凭证
- Gateway OAuth 令牌定期刷新

### 2. 代码执行安全

- Code Interpreter 在隔离沙箱中执行代码
- 限制可执行的代码类型和资源访问
- 记录所有代码执行日志

### 3. 网页访问安全

- Browser Tool 在托管环境中运行
- 限制可访问的域名（可选）
- 记录所有网页访问日志

### 4. 数据隐私

- Memory 数据加密存储
- 支持数据过期和删除
- 遵守数据保护法规

## 监控和日志

### CloudWatch 集成

- 所有 AgentCore 服务调用自动记录到 CloudWatch
- 日志组：`/aws/bedrock-agentcore/runtime/`
- 包含请求、响应、错误和性能指标

### 自定义日志

```python
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# 记录关键操作
logger.info(f"Agent initialized with session_id: {session_id}")
logger.info(f"Memory event created: {event_id}")
logger.error(f"Gateway connection failed: {error}")
```

### 指标监控

- 请求数量和成功率
- 平均响应时间
- 工具调用频率
- 错误率和类型

## 项目文件结构

```
agentcore-strands-demo/
├── .venv/                      # 虚拟环境目录（不提交到 Git）
├── .gitignore                  # Git 忽略文件配置
├── requirements.txt            # Python 依赖列表
├── README.md                   # 项目说明文档
├── agent.py                    # 主代理实现
├── weather_mcp_server.py       # 天气查询 MCP 服务器
├── setup_memory.py             # Memory 资源创建脚本
├── setup_gateway.py            # Gateway 创建脚本
├── run_local.py                # 本地运行脚本
├── test_deployment.py          # 云端部署测试脚本
├── deploy.sh                   # 部署脚本
├── gateway_config.json         # Gateway 配置（运行时生成）
└── docs/                       # 组件说明文档
    ├── runtime.md
    ├── memory.md
    ├── gateway.md
    ├── code_interpreter.md
    ├── browser.md
    └── identity.md
```

**.gitignore 内容**：

```gitignore
# 虚拟环境
.venv/
venv/
env/
ENV/

# Python 缓存
__pycache__/
*.py[cod]
*$py.class
*.so

# 配置文件（包含敏感信息）
gateway_config.json
.env
*.env

# AWS 凭证
.aws/

# IDE 配置
.vscode/
.idea/
*.swp
*.swo

# 日志文件
*.log

# 测试覆盖率
.coverage
htmlcov/

# 操作系统文件
.DS_Store
Thumbs.db
```

## 文档结构

项目将包含以下文档：

### 1. README.md

- 项目概述
- 快速开始指南
- 环境配置说明
- 本地运行步骤
- 云端部署步骤

### 2. 组件说明文档

每个 AgentCore 组件都有详细的说明文档：

**Runtime 说明**：
- 入口点函数的实现
- 本地运行 vs 云端运行
- 会话管理

**Memory 说明**：
- Memory 资源创建
- 短期记忆 vs 长期记忆
- Hook 集成方式
- API 调用示例

**Gateway 说明**：
- Gateway 创建和配置
- OAuth 认证流程
- 工具定义和注册
- MCP 协议调用

**Code Interpreter 说明**：
- 工具初始化
- 代码执行流程
- 结果处理
- 错误处理

**Browser Tool 说明**：
- 工具初始化
- 网页访问流程
- Playwright 集成
- 会话管理

**Identity 说明**：
- 本地凭证配置
- IAM 角色配置
- OAuth 令牌管理

### 3. 代码注释

所有关键代码都包含清晰的注释：

```python
# 初始化 Memory 客户端，连接到 us-west-2 区域
memory_client = MemoryClient(region_name='us-west-2')

# 从环境变量获取 Memory ID
# 如果未设置，Memory 功能将被禁用
MEMORY_ID = os.getenv('MEMORY_ID')

class MemoryHook(HookProvider):
    """
    Memory Hook 自动处理记忆操作：
    - 在代理初始化时加载历史对话
    - 在每条消息添加后保存到 Memory
    """
    
    def on_agent_initialized(self, event):
        """
        代理初始化时触发
        从 Memory 加载最近 3 轮对话历史
        """
        if not MEMORY_ID: 
            return
        
        # 获取最近 3 轮对话
        turns = memory_client.get_last_k_turns(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=event.agent.state.get("session_id", "default"),
            k=3  # 加载最近 3 轮对话
        )
        
        # 将历史对话添加到系统提示中
        if turns:
            context = "\n".join([f"{m['role']}: {m['content']['text']}"
                               for t in turns for m in t])
            event.agent.system_prompt += f"\n\n之前的对话：\n{context}"
```

## 扩展性

### 添加新工具

```python
from strands import tool

@tool
def custom_tool(param: str) -> str:
    """
    自定义工具描述
    
    Args:
        param: 参数描述
    """
    # 工具实现
    return result

# 添加到 Agent
agent = Agent(
    tools=[custom_tool, code_interpreter, browser],
    ...
)
```

### 添加新的 Memory 策略

```python
memory = memory_client.create_memory_and_wait(
    name="CustomMemory",
    strategies=[
        {"userPreferenceMemoryStrategy": {...}},
        {"semanticMemoryStrategy": {...}},
        # 添加新策略
        {"customStrategy": {...}}
    ]
)
```

### 集成其他 LLM 模型

```python
# 使用 OpenAI
from strands.models.openai import OpenAIModel

model = OpenAIModel(
    client_args={"api_key": os.environ["OPENAI_API_KEY"]},
    model_id="gpt-4"
)

# 使用 Anthropic
from strands.models.anthropic import AnthropicModel

model = AnthropicModel(
    client_args={"api_key": os.environ["ANTHROPIC_API_KEY"]},
    model_id="claude-3-opus-20240229"
)
```
