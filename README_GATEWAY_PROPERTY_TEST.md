# Gateway 工具调用完整性属性测试

## 概述

这个测试验证 **属性 3：Gateway 工具调用完整性**，确保通过 Gateway 注册的所有工具都可以被发现、调用，并返回有效结果。

**Feature**: agentcore-strands-demo, Property 3: Gateway 工具调用完整性  
**验证**: 需求 3.3, 3.4

## 测试属性

**属性陈述**：对于任何通过 Gateway 注册的工具，调用该工具应该返回结果并传递给代理

这个属性测试验证：
1. 所有通过 Gateway 注册的工具都可以被发现
2. 每个工具都可以被成功调用
3. 工具调用返回有效的结果（非空字符串）
4. 结果可以被代理处理

## 测试框架

- **框架**: Hypothesis (Python 属性测试库)
- **最小迭代次数**: 100
- **测试文件**: `test_gateway_property.py`

## 前置条件

在运行此测试之前，必须完成以下设置：

### 1. 配置 AWS 凭证

```bash
aws configure
# 或
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-west-2
```

### 2. 创建 Gateway 资源

```bash
python setup_gateway.py
```

这将：
- 创建 AgentCore Gateway
- 配置 OAuth 认证（使用 Cognito）
- 生成 `gateway_config.json` 配置文件

### 3. 添加 MCP 服务器目标

在 `setup_gateway.py` 运行时，选择添加 MCP 服务器目标：
- 选项 1: stdio - 使用本地 MCP 服务器（推荐用于测试）
- 选项 2: lambda - 使用 Lambda 托管的 MCP 服务器

### 4. 验证 Gateway 配置

```bash
# 检查配置文件是否存在
cat gateway_config.json

# 运行 Gateway 集成测试
python test_gateway_integration.py
```

## 运行测试

### 基本运行

```bash
python test_gateway_property.py
```

### 测试输出

测试将运行三个阶段：

#### 阶段 1: 工具发现完整性
验证可以连接到 Gateway 并发现工具。

```
============================================================
测试：Gateway 工具发现完整性
============================================================
✓ 发现 2 个工具
  - get_weather: 获取指定城市的当前天气信息
  - get_forecast: 获取指定城市的未来天气预报
✓ 所有工具都有必需的字段
```

#### 阶段 2: 工具调用完整性（属性测试）
使用 Hypothesis 运行 100 次迭代，测试工具调用的完整性。

```
============================================================
运行属性测试：工具调用完整性
迭代次数：100
============================================================
✓ 测试 2 通过：工具调用完整性（属性测试）
```

#### 阶段 3: Gateway 与代理集成
测试完整的工具调用流程，模拟 agent.py 中的集成。

```
============================================================
运行集成测试：Gateway 与代理集成
============================================================

测试工具: get_weather
  参数: {'city': '北京'}
  ✓ 调用成功
  结果预览: 北京 当前天气：

🌡️ 温度：25°C
☁️ 天气：晴天
💧 湿度：60%
💨 风速：15 km/h...

测试工具: get_forecast
  参数: {'city': '北京', 'days': 3}
  ✓ 调用成功
  结果预览: 北京 未来 3 天天气预报：

📅 2025-12-11 (Wednesday)
   天气：多云
   温度：18°C - 28°C...

============================================================
✓ 所有工具都可以成功调用
============================================================
```

### 成功输出

```
============================================================
所有测试通过！✓
============================================================

Gateway 工具调用完整性已验证：
✓ 所有通过 Gateway 注册的工具都可以被发现
✓ 每个工具都可以被成功调用
✓ 工具调用返回有效的结果
✓ 结果可以被代理处理
```

## 测试失败场景

### 场景 1: Gateway 配置不存在

```
✗ 测试 1 失败：Gateway 配置不存在，请先运行 setup_gateway.py
```

**解决方案**: 运行 `python setup_gateway.py` 创建 Gateway

### 场景 2: 未发现任何工具

```
✗ 测试 1 失败：未发现任何 Gateway 工具，请确保已添加 MCP 服务器目标
```

**解决方案**: 
1. 检查 `gateway_config.json` 中的 `targets` 数组
2. 运行 `python setup_gateway.py` 并添加 MCP 服务器目标
3. 确保 MCP 服务器（如 `weather_mcp_server.py`）可以正常运行

### 场景 3: 工具调用失败

```
✗ 测试 2 失败：工具调用失败: get_weather, 错误: Connection timeout
```

**可能原因**:
- Gateway URL 不可访问
- OAuth 令牌已过期
- MCP 服务器未运行（stdio 模式）
- 网络连接问题

**解决方案**:
1. 检查网络连接
2. 验证 Gateway URL: `curl -H "Authorization: Bearer $TOKEN" $GATEWAY_URL`
3. 重新生成访问令牌（重新运行 `setup_gateway.py`）
4. 如果使用 stdio 模式，确保 MCP 服务器可以启动

### 场景 4: 工具返回空结果

```
✗ 测试 2 失败：工具返回空结果: get_weather
```

**可能原因**:
- MCP 服务器实现有问题
- 工具参数不正确

**解决方案**:
1. 单独测试 MCP 服务器: `python test_weather_mcp.py`
2. 检查工具的 inputSchema 和参数生成逻辑
3. 查看 MCP 服务器日志

## 测试实现细节

### 属性测试策略

测试使用 Hypothesis 生成随机的工具索引，然后：
1. 选择一个工具（使用模运算确保索引有效）
2. 根据工具的 inputSchema 生成有效的参数
3. 调用工具并验证结果

### 参数生成

测试会根据工具的 JSON Schema 自动生成有效的参数：
- `string` 类型：使用预定义值（如城市名称）
- `integer` 类型：使用 schema 中的 default、minimum 或 maximum
- `boolean` 类型：使用 `true`
- 其他类型：使用空值或默认值

### 结果验证

测试验证：
1. 调用成功（没有抛出异常）
2. 返回值是字符串类型
3. 返回值非空
4. 返回值不包含明显的错误标记（警告级别）

## 与 agent.py 的集成

这个测试模拟了 `agent.py` 中的 Gateway 集成流程：

```python
# agent.py 中的流程
1. 加载 gateway_config.json
2. 连接到 Gateway
3. 发现工具（list_tools）
4. 为每个工具创建包装函数
5. 将工具添加到 Agent
6. Agent 调用工具时，通过 MCP 协议调用 Gateway
```

测试验证了步骤 1-3 和 6，确保 Gateway 集成的核心功能正常工作。

## 调试技巧

### 启用详细日志

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 单独测试工具发现

```python
python -c "
import asyncio
from test_gateway_property import load_gateway_config, discover_gateway_tools

config = load_gateway_config()
tools = asyncio.run(discover_gateway_tools(config))
print(f'发现 {len(tools)} 个工具')
for tool in tools:
    print(f'  - {tool[\"name\"]}: {tool[\"description\"]}')
"
```

### 单独测试工具调用

```python
python -c "
import asyncio
from test_gateway_property import load_gateway_config, call_gateway_tool

config = load_gateway_config()
success, result = asyncio.run(call_gateway_tool(config, 'get_weather', {'city': '北京'}))
print(f'成功: {success}')
print(f'结果: {result}')
"
```

## 相关文件

- `test_gateway_property.py` - 属性测试实现
- `test_gateway_integration.py` - Gateway 集成测试（非属性测试）
- `setup_gateway.py` - Gateway 设置脚本
- `gateway_config.json` - Gateway 配置文件（自动生成）
- `weather_mcp_server.py` - 示例 MCP 服务器
- `test_weather_mcp.py` - MCP 服务器测试

## 参考资料

- [Hypothesis 文档](https://hypothesis.readthedocs.io/)
- [MCP 协议规范](https://modelcontextprotocol.io/)
- [AgentCore Gateway 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-gateway.html)
- [设计文档](../.kiro/specs/agentcore-strands-demo/design.md) - 查看完整的正确性属性定义
