# AgentCore Gateway 使用说明

## 概述

AgentCore Gateway 将现有 API 转换为代理工具，使代理能够调用外部服务。Gateway 支持多种目标类型，包括 Lambda 函数、OpenAPI 规范和 Smithy 模型，并通过 MCP (Model Context Protocol) 协议暴露工具。

## Gateway 架构

### 组件结构

```
代理
  ↓
MCP 客户端
  ↓
Gateway (OAuth 认证)
  ↓
目标 (Target)
  ├── Lambda 函数
  ├── OpenAPI API
  └── Smithy 服务
```

### 工作流程

1. **创建 Gateway**：配置 Gateway 资源和认证
2. **添加目标**：注册 API 端点或 MCP 服务器
3. **工具发现**：通过 MCP 协议获取工具列表
4. **工具调用**：代理通过 Gateway 调用工具
5. **结果返回**：Gateway 返回 API 响应给代理

## 创建 Gateway

### 使用 Python SDK

```python
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

# 初始化客户端
client = GatewayClient(region_name='us-west-2')

# 创建 Gateway（带 OAuth 认证）
gateway = client.create_mcp_gateway(
    name="MyGateway",
    description="我的 API 网关",
    role_arn=None,  # 自动创建 IAM 角色
    authorizer_config=None,  # 稍后配置认证
    enable_semantic_search=True  # 启用语义搜索
)

# 获取 Gateway 信息
gateway_id = gateway['gateway']['gatewayId']
gateway_url = gateway['gateway']['gatewayUrl']

print(f"Gateway ID: {gateway_id}")
print(f"Gateway URL: {gateway_url}")
```

### 配置 OAuth 认证

Gateway 使用 AWS Cognito 提供 OAuth 2.0 认证：

```python
# 创建 OAuth 认证配置
cognito_response = client.create_oauth_authorizer_with_cognito(
    gateway_name="MyGateway"
)

# 提取认证信息
client_info = cognito_response['client_info']
user_pool_id = client_info['user_pool_id']
client_id = client_info['client_id']
client_secret = client_info['client_secret']

# 获取访问令牌
access_token = client.get_access_token_for_cognito(client_info)

print(f"Access Token: {access_token[:20]}...")
```

### 使用 setup_gateway.py 脚本

项目提供了便捷的设置脚本：

```bash
# 运行设置脚本
python setup_gateway.py

# 输出：
# ============================================================
# AgentCore Gateway 设置
# ============================================================
# 
# 正在创建 Gateway...
# ✓ Gateway 创建成功
# 
# 正在配置 OAuth 认证...
# ✓ OAuth 配置成功
# 
# 正在添加天气 MCP 服务器目标...
# ✓ 目标添加成功
# 
# Gateway 配置已保存到 gateway_config.json
```

## 添加目标 (Target)

### Lambda 目标

将 Lambda 函数注册为 MCP 服务器：

```python
# 创建 Lambda 目标
target = client.create_mcp_gateway_target(
    gateway=gateway,
    name="WeatherMCPServer",
    target_type="lambda",
    target_payload={
        "lambdaArn": "arn:aws:lambda:us-west-2:123456789012:function:weather-mcp-server"
    }
)

print(f"Target ID: {target['targetId']}")
```

**Lambda 函数要求**：
- 实现 MCP 协议
- 接受 MCP 请求并返回 MCP 响应
- 有适当的 IAM 权限

### OpenAPI 目标

使用 OpenAPI 规范注册 API：

```python
# 创建 OpenAPI 目标
target = client.create_mcp_gateway_target(
    gateway=gateway,
    name="WeatherAPI",
    target_type="openapi",
    target_payload={
        "url": "https://api.weather.com",
        "openapi_spec": {
            "openapi": "3.0.0",
            "info": {
                "title": "Weather API",
                "version": "1.0.0"
            },
            "paths": {
                "/weather": {
                    "get": {
                        "summary": "获取天气",
                        "parameters": [
                            {
                                "name": "city",
                                "in": "query",
                                "required": True,
                                "schema": {"type": "string"}
                            }
                        ]
                    }
                }
            }
        }
    }
)
```

### Smithy 目标

使用 Smithy 模型注册服务：

```python
# 创建 Smithy 目标
target = client.create_mcp_gateway_target(
    gateway=gateway,
    name="MyService",
    target_type="smithy",
    target_payload={
        "smithy_model": "path/to/model.smithy",
        "service_name": "MyService"
    }
)
```

## 创建 MCP 服务器

### MCP 服务器示例

创建一个简单的天气查询 MCP 服务器：

```python
#!/usr/bin/env python3
"""
天气查询 MCP 服务器
"""

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import json

# 创建 MCP 服务器
app = Server("weather-mcp-server")

# 模拟天气数据
WEATHER_DATA = {
    "北京": {"temperature": 25, "condition": "晴天", "humidity": 60},
    "上海": {"temperature": 28, "condition": "多云", "humidity": 70},
    "深圳": {"temperature": 30, "condition": "小雨", "humidity": 80}
}

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """列出可用工具"""
    return [
        types.Tool(
            name="get_weather",
            description="获取指定城市的当前天气",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称"
                    }
                },
                "required": ["city"]
            }
        ),
        types.Tool(
            name="get_forecast",
            description="获取指定城市的未来天气预报",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称"
                    },
                    "days": {
                        "type": "integer",
                        "description": "预报天数",
                        "default": 3
                    }
                },
                "required": ["city"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """调用工具"""
    
    if name == "get_weather":
        city = arguments.get("city")
        
        if city in WEATHER_DATA:
            weather = WEATHER_DATA[city]
            result = f"{city}当前天气：{weather['condition']}，温度 {weather['temperature']}°C，湿度 {weather['humidity']}%"
        else:
            result = f"未找到城市 {city} 的天气数据"
        
        return [types.TextContent(type="text", text=result)]
    
    elif name == "get_forecast":
        city = arguments.get("city")
        days = arguments.get("days", 3)
        
        if city in WEATHER_DATA:
            result = f"{city}未来{days}天天气预报：\n"
            for i in range(1, days + 1):
                result += f"第{i}天：晴天，22-28°C\n"
        else:
            result = f"未找到城市 {city} 的天气数据"
        
        return [types.TextContent(type="text", text=result)]
    
    else:
        raise ValueError(f"未知工具: {name}")

async def main():
    """运行 MCP 服务器"""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

### 本地测试 MCP 服务器

```bash
# 运行 MCP 服务器
python weather_mcp_server.py

# 在另一个终端测试
echo '{"jsonrpc": "2.0", "method": "tools/list", "id": 1}' | python weather_mcp_server.py
```

### 部署 MCP 服务器到 Lambda

```bash
# 1. 创建部署包
zip -r weather-mcp-server.zip weather_mcp_server.py

# 2. 创建 Lambda 函数
aws lambda create-function \
  --function-name weather-mcp-server \
  --runtime python3.10 \
  --role arn:aws:iam::123456789012:role/lambda-execution-role \
  --handler weather_mcp_server.lambda_handler \
  --zip-file fileb://weather-mcp-server.zip

# 3. 在 Gateway 中添加 Lambda 目标
python setup_gateway.py
```

## 工具发现和调用

### 连接到 Gateway

使用 MCP 客户端连接到 Gateway：

```python
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# Gateway 配置
gateway_url = "https://xxxxx.execute-api.us-west-2.amazonaws.com/prod"
access_token = "your-access-token"

# 连接到 Gateway
async with streamablehttp_client(
    gateway_url,
    headers={"Authorization": f"Bearer {access_token}"}
) as (read, write, _):
    async with ClientSession(read, write) as session:
        # 初始化会话
        await session.initialize()
        
        # 列出可用工具
        tools = await session.list_tools()
        
        for tool in tools:
            print(f"工具: {tool.name}")
            print(f"描述: {tool.description}")
            print(f"参数: {tool.inputSchema}")
            print("-" * 40)
```

### 调用工具

```python
async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        
        # 调用 get_weather 工具
        result = await session.call_tool(
            "get_weather",
            {"city": "北京"}
        )
        
        print(f"结果: {result.content[0].text}")
        
        # 调用 get_forecast 工具
        result = await session.call_tool(
            "get_forecast",
            {"city": "上海", "days": 5}
        )
        
        print(f"结果: {result.content[0].text}")
```

## 集成到 Agent

### 动态加载 Gateway 工具

```python
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from strands import Agent, tool
import asyncio
import json

# 加载 Gateway 配置
with open('gateway_config.json', 'r') as f:
    gateway_config = json.load(f)

gateway_url = gateway_config['gateway_url']
access_token = gateway_config['access_token']

# 异步获取 Gateway 工具
async def get_gateway_tools():
    """获取 Gateway 工具列表"""
    tools = []
    
    try:
        async with streamablehttp_client(
            gateway_url,
            headers={"Authorization": f"Bearer {access_token}"}
        ) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                mcp_tools = await session.list_tools()
                
                # 为每个 MCP 工具创建 Strands 工具
                for mcp_tool in mcp_tools:
                    # 创建工具函数
                    async def tool_func(**kwargs):
                        async with streamablehttp_client(
                            gateway_url,
                            headers={"Authorization": f"Bearer {access_token}"}
                        ) as (r, w, _):
                            async with ClientSession(r, w) as s:
                                await s.initialize()
                                result = await s.call_tool(mcp_tool.name, kwargs)
                                return result.content[0].text
                    
                    # 设置工具元数据
                    tool_func.__name__ = mcp_tool.name
                    tool_func.__doc__ = mcp_tool.description
                    
                    # 转换为 Strands 工具
                    strands_tool = tool(tool_func)
                    tools.append(strands_tool)
    
    except Exception as e:
        print(f"加载 Gateway 工具失败: {e}")
    
    return tools

# 获取工具
gateway_tools = asyncio.run(get_gateway_tools())

# 创建 Agent
agent = Agent(
    model=model,
    tools=gateway_tools,
    system_prompt="你是一个可以查询天气的助手"
)
```

### 简化集成

使用辅助函数简化集成：

```python
from auth_utils import load_gateway_config_with_refresh

def create_gateway_tool(gateway_config, tool_name, tool_description):
    """创建 Gateway 工具"""
    
    @tool
    async def gateway_tool(**kwargs):
        """Gateway 工具包装器"""
        gateway_url = gateway_config['gateway_url']
        access_token = gateway_config['access_token']
        
        try:
            async with streamablehttp_client(
                gateway_url,
                headers={"Authorization": f"Bearer {access_token}"}
            ) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, kwargs)
                    return result.content[0].text
        except Exception as e:
            return f"工具调用失败: {str(e)}"
    
    gateway_tool.__name__ = tool_name
    gateway_tool.__doc__ = tool_description
    
    return gateway_tool

# 加载配置
gateway_config = load_gateway_config_with_refresh()

if gateway_config:
    # 创建工具
    get_weather_tool = create_gateway_tool(
        gateway_config,
        "get_weather",
        "获取指定城市的当前天气"
    )
    
    get_forecast_tool = create_gateway_tool(
        gateway_config,
        "get_forecast",
        "获取指定城市的未来天气预报"
    )
    
    # 添加到 Agent
    agent = Agent(
        model=model,
        tools=[get_weather_tool, get_forecast_tool]
    )
```

## 认证管理

### 令牌刷新

OAuth 令牌通常在 1 小时后过期，需要刷新：

```python
from auth_utils import is_token_expired, refresh_gateway_token

# 检查令牌是否过期
if is_token_expired(gateway_config):
    print("令牌已过期，正在刷新...")
    
    # 刷新令牌
    new_token = refresh_gateway_token(gateway_config)
    
    if new_token:
        gateway_config['access_token'] = new_token
        
        # 保存更新后的配置
        with open('gateway_config.json', 'w') as f:
            json.dump(gateway_config, f, indent=2)
        
        print("✓ 令牌刷新成功")
    else:
        print("✗ 令牌刷新失败")
```

### 自动刷新

使用装饰器自动刷新令牌：

```python
from functools import wraps

def with_token_refresh(func):
    """自动刷新令牌的装饰器"""
    
    @wraps(func)
    async def wrapper(*args, **kwargs):
        gateway_config = load_gateway_config()
        
        # 检查并刷新令牌
        if is_token_expired(gateway_config):
            new_token = refresh_gateway_token(gateway_config)
            if new_token:
                gateway_config['access_token'] = new_token
                save_gateway_config(gateway_config)
        
        return await func(*args, **kwargs)
    
    return wrapper

@with_token_refresh
async def call_gateway_tool(tool_name, arguments):
    """调用 Gateway 工具（自动刷新令牌）"""
    # 工具调用逻辑
    pass
```

## 监控和调试

### 查看 Gateway 状态

```python
# 获取 Gateway 信息
gateway_info = client.get_gateway(gateway_id=gateway_id)

print(f"Gateway 名称: {gateway_info['name']}")
print(f"状态: {gateway_info['status']}")
print(f"URL: {gateway_info['gatewayUrl']}")
print(f"创建时间: {gateway_info['createdAt']}")
```

### 列出所有目标

```python
# 列出 Gateway 的所有目标
targets = client.list_gateway_targets(gateway_id=gateway_id)

for target in targets:
    print(f"目标 ID: {target['targetId']}")
    print(f"名称: {target['name']}")
    print(f"类型: {target['type']}")
    print(f"状态: {target['status']}")
    print("-" * 40)
```

### 测试工具调用

```python
async def test_gateway_tools():
    """测试 Gateway 工具"""
    
    gateway_config = load_gateway_config()
    gateway_url = gateway_config['gateway_url']
    access_token = gateway_config['access_token']
    
    async with streamablehttp_client(
        gateway_url,
        headers={"Authorization": f"Bearer {access_token}"}
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 列出工具
            tools = await session.list_tools()
            print(f"可用工具数量: {len(tools)}")
            
            # 测试每个工具
            for tool in tools:
                print(f"\n测试工具: {tool.name}")
                
                try:
                    # 构造测试参数
                    test_args = {}
                    for prop, schema in tool.inputSchema.get('properties', {}).items():
                        if schema['type'] == 'string':
                            test_args[prop] = "测试"
                        elif schema['type'] == 'integer':
                            test_args[prop] = 1
                    
                    # 调用工具
                    result = await session.call_tool(tool.name, test_args)
                    print(f"✓ 成功: {result.content[0].text[:50]}...")
                    
                except Exception as e:
                    print(f"✗ 失败: {e}")

# 运行测试
asyncio.run(test_gateway_tools())
```

## 错误处理

### 常见错误

```python
from botocore.exceptions import ClientError
from error_handlers import handle_gateway_error

try:
    # Gateway 操作
    result = await session.call_tool(tool_name, arguments)
    
except ClientError as e:
    error_code = e.response['Error']['Code']
    
    if error_code == 'UnauthorizedException':
        print("认证失败，请刷新令牌")
    elif error_code == 'ResourceNotFoundException':
        print("Gateway 或工具不存在")
    elif error_code == 'ThrottlingException':
        print("请求被限流")
    else:
        print(f"未知错误: {error_code}")

# 使用统一错误处理
try:
    result = await session.call_tool(tool_name, arguments)
except Exception as e:
    success, message = handle_gateway_error(
        e,
        "调用工具",
        gateway_name,
        tool_name
    )
    print(message)
```

### 重试机制

```python
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_tool_with_retry(session, tool_name, arguments):
    """带重试的工具调用"""
    return await session.call_tool(tool_name, arguments)

# 使用
try:
    result = await call_tool_with_retry(session, "get_weather", {"city": "北京"})
except Exception as e:
    print(f"重试失败: {e}")
```

## 高级用法

### 语义搜索

启用语义搜索以智能匹配工具：

```python
# 创建 Gateway 时启用语义搜索
gateway = client.create_mcp_gateway(
    name="MyGateway",
    enable_semantic_search=True
)

# 使用自然语言查询工具
async with ClientSession(read, write) as session:
    await session.initialize()
    
    # 语义搜索工具
    tools = await session.search_tools("查询天气")
    
    for tool in tools:
        print(f"匹配工具: {tool.name} (相似度: {tool.score})")
```

### 工具组合

组合多个工具完成复杂任务：

```python
async def get_weather_and_forecast(city):
    """获取天气和预报"""
    
    async with streamablehttp_client(gateway_url, headers=headers) as (r, w, _):
        async with ClientSession(r, w) as session:
            await session.initialize()
            
            # 获取当前天气
            weather = await session.call_tool("get_weather", {"city": city})
            
            # 获取预报
            forecast = await session.call_tool("get_forecast", {"city": city, "days": 3})
            
            return {
                "current": weather.content[0].text,
                "forecast": forecast.content[0].text
            }

# 使用
result = asyncio.run(get_weather_and_forecast("北京"))
print(f"当前天气: {result['current']}")
print(f"未来预报: {result['forecast']}")
```

### 自定义认证

使用自定义认证方案：

```python
# 创建自定义认证器
custom_authorizer = {
    "type": "custom",
    "lambda_arn": "arn:aws:lambda:us-west-2:123456789012:function:custom-authorizer"
}

# 创建 Gateway
gateway = client.create_mcp_gateway(
    name="CustomAuthGateway",
    authorizer_config=custom_authorizer
)
```

## 最佳实践

### 1. 工具命名

使用清晰、描述性的工具名称：

```python
# 好的命名
"get_weather"
"search_products"
"create_order"

# 不好的命名
"tool1"
"api_call"
"function"
```

### 2. 参数验证

在 MCP 服务器中验证参数：

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_weather":
        city = arguments.get("city")
        
        # 验证参数
        if not city:
            raise ValueError("city 参数是必需的")
        
        if not isinstance(city, str):
            raise TypeError("city 必须是字符串")
        
        # 处理请求
        ...
```

### 3. 错误消息

返回有用的错误消息：

```python
if city not in WEATHER_DATA:
    return [types.TextContent(
        type="text",
        text=f"未找到城市 '{city}' 的天气数据。支持的城市：{', '.join(WEATHER_DATA.keys())}"
    )]
```

### 4. 令牌管理

定期刷新令牌，避免过期：

```python
# 在应用启动时刷新令牌
gateway_config = load_gateway_config_with_refresh()

# 在长时间运行的应用中定期刷新
import schedule

def refresh_token_job():
    gateway_config = load_gateway_config()
    new_token = refresh_gateway_token(gateway_config)
    if new_token:
        gateway_config['access_token'] = new_token
        save_gateway_config(gateway_config)

# 每 30 分钟刷新一次
schedule.every(30).minutes.do(refresh_token_job)
```

## 测试

### 单元测试

```python
import pytest
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

@pytest.fixture
def gateway_client():
    return GatewayClient(region_name='us-west-2')

def test_create_gateway(gateway_client):
    """测试创建 Gateway"""
    gateway = gateway_client.create_mcp_gateway(
        name="TestGateway"
    )
    assert gateway['gateway']['gatewayId']

@pytest.mark.asyncio
async def test_call_tool():
    """测试调用工具"""
    gateway_config = load_gateway_config()
    
    async with streamablehttp_client(
        gateway_config['gateway_url'],
        headers={"Authorization": f"Bearer {gateway_config['access_token']}"}
    ) as (r, w, _):
        async with ClientSession(r, w) as session:
            await session.initialize()
            result = await session.call_tool("get_weather", {"city": "北京"})
            assert result.content[0].text
```

### 集成测试

```bash
# 运行 Gateway 集成测试
pytest test_gateway_integration.py -v
```

## 相关资源

- [AgentCore Gateway 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-gateway.html)
- [MCP 协议规范](https://modelcontextprotocol.io/)
- [Gateway API 参考](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agentcore_CreateGateway.html)
- [OAuth 2.0 文档](https://oauth.net/2/)
