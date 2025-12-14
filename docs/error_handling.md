# AgentCore 错误处理机制

## 概述

本文档描述 AgentCore Demo 应用的错误处理机制。应用实现了统一的错误处理框架，用于处理所有 AgentCore 服务的错误，包括认证错误、服务调用错误、代码执行错误、浏览器错误、Memory 错误和 Gateway 错误。

## 错误处理架构

### 错误处理模块

错误处理功能集中在 `error_handlers.py` 模块中，提供以下功能：

1. **统一的错误处理函数**：为每种服务提供专门的错误处理函数
2. **自定义异常类**：定义了一套自定义异常类，用于表示不同类型的错误
3. **错误响应创建**：生成用户友好的错误消息
4. **错误日志记录**：记录带有上下文信息的详细错误日志

### 错误处理流程

```
用户请求
    ↓
代理处理
    ↓
服务调用 → 发生错误
    ↓
错误处理器
    ↓
- 识别错误类型
- 生成友好消息
- 记录详细日志
    ↓
返回错误响应给用户
```

## 错误类型

### 1. 认证错误 (AuthenticationError)

**场景**：
- AWS 凭证未配置或无效
- 令牌已过期
- 访问密钥 ID 无效
- 秘密访问密钥不匹配
- 权限不足

**处理函数**：`handle_authentication_error()`

**示例**：
```python
from error_handlers import handle_authentication_error
from botocore.exceptions import NoCredentialsError

try:
    # AWS API 调用
    client = boto3.client('bedrock-runtime')
except NoCredentialsError as e:
    success, message = handle_authentication_error(e, "初始化 Bedrock 客户端")
    print(message)
```

**错误消息示例**：
```
初始化 Bedrock 客户端: 未找到 AWS 凭证
解决方法：
  1. 运行 'aws configure' 配置凭证
  2. 或设置环境变量 AWS_ACCESS_KEY_ID 和 AWS_SECRET_ACCESS_KEY
  3. 或在 AWS 环境中使用 IAM 角色
```

### 2. 服务调用错误 (ServiceError)

**场景**：
- 资源不存在
- 请求被限流
- 服务暂时不可用
- 参数验证失败

**处理函数**：`handle_service_error()`

**示例**：
```python
from error_handlers import handle_service_error
from botocore.exceptions import ClientError

try:
    memory_client.create_event(...)
except ClientError as e:
    success, message = handle_service_error(e, "Memory", "创建事件")
    print(message)
```

**错误消息示例**：
```
Memory 服务 - 创建事件 资源不存在
错误详情: Memory resource not found
解决方法：
  1. 检查资源 ID 是否正确
  2. 确认资源已创建且在正确的区域
```

### 3. 代码执行错误 (CodeExecutionError)

**场景**：
- 语法错误
- 运行时错误（NameError, TypeError, ValueError 等）
- 执行超时

**处理函数**：`handle_code_execution_error()`

**示例**：
```python
from error_handlers import handle_code_execution_error

try:
    result = code_interpreter.invoke("executeCode", {"code": code})
except Exception as e:
    success, message = handle_code_execution_error(e, code)
    print(message)
```

**错误消息示例**：
```
代码执行失败 - 语法错误
错误详情: invalid syntax
解决方法：
  1. 检查代码语法是否正确
  2. 确认缩进是否正确
```

### 4. 浏览器错误 (BrowserError)

**场景**：
- 页面加载超时
- 网络连接失败
- HTTP 错误（404, 500 等）
- 浏览器会话错误

**处理函数**：`handle_browser_error()`

**示例**：
```python
from error_handlers import handle_browser_error

try:
    await page.goto(url)
except TimeoutError as e:
    success, message = handle_browser_error(e, url, "访问网页")
    print(message)
```

**错误消息示例**：
```
Browser Tool - 访问网页超时 (URL: https://example.com)
解决方法：
  1. 检查网络连接
  2. 增加超时时间
  3. 确认目标网站是否可访问
```

### 5. Memory 错误 (MemoryError)

**场景**：
- Memory 资源不存在
- 事件创建失败
- 历史检索失败

**处理函数**：`handle_memory_error()`

**示例**：
```python
from error_handlers import handle_memory_error

try:
    memory_client.create_event(...)
except Exception as e:
    success, message = handle_memory_error(e, "创建事件", memory_id)
    print(message)
```

### 6. Gateway 错误 (GatewayError)

**场景**：
- Gateway 连接失败
- OAuth 令牌无效或过期
- 工具不存在
- 工具调用失败

**处理函数**：`handle_gateway_error()`

**示例**：
```python
from error_handlers import handle_gateway_error

try:
    result = await session.call_tool(tool_name, args)
except Exception as e:
    success, message = handle_gateway_error(
        e, 
        "调用工具", 
        gateway_name, 
        tool_name
    )
    print(message)
```

**错误消息示例**：
```
Gateway - 调用工具认证失败 (Gateway: WeatherGateway) (Tool: get_weather)
错误详情: Unauthorized: Invalid token
解决方法：
  1. 检查访问令牌是否有效
  2. 刷新 OAuth 令牌
  3. 确认 Gateway 认证配置正确
```

## 自定义异常类

### 异常层次结构

```
Exception
    └── AgentCoreError (基类)
        ├── AuthenticationError
        ├── ServiceError
        ├── CodeExecutionError
        ├── BrowserError
        ├── MemoryError
        └── GatewayError
```

### 使用自定义异常

所有错误处理函数都支持 `raise_exception` 参数，可以选择抛出自定义异常：

```python
from error_handlers import handle_authentication_error, AuthenticationError

try:
    # AWS API 调用
    pass
except Exception as e:
    # 抛出自定义异常
    handle_authentication_error(e, "操作", raise_exception=True)
```

## 错误响应创建

### create_error_response()

用于生成返回给用户的友好错误消息：

```python
from error_handlers import create_error_response

try:
    # 执行操作
    result = agent(user_input)
except Exception as e:
    # 创建用户友好的错误响应
    error_message = create_error_response(e, "处理您的请求")
    return error_message
```

**输出示例**：
```
抱歉，处理您的请求时发生了错误：
未找到 AWS 凭证
解决方法：
  1. 运行 'aws configure' 配置凭证
  2. 或设置环境变量 AWS_ACCESS_KEY_ID 和 AWS_SECRET_ACCESS_KEY
  3. 或在 AWS 环境中使用 IAM 角色
```

## 错误日志记录

### log_error_with_context()

记录带有上下文信息的详细错误日志：

```python
from error_handlers import log_error_with_context

try:
    # 执行操作
    memory_client.create_event(...)
except Exception as e:
    log_error_with_context(e, "创建 Memory 事件", {
        "memory_id": memory_id,
        "session_id": session_id,
        "actor_id": "user"
    })
```

**日志输出示例**：
```
2025-01-10 10:30:45 - ERROR - 创建 Memory 事件: Resource not found (memory_id=test-123, session_id=session-456, actor_id=user)
```

## 在 agent.py 中的集成

### 初始化阶段

在初始化各个服务时，使用错误处理器捕获和处理错误：

```python
# 初始化 Memory 客户端
try:
    memory_client = MemoryClient(region_name=AWS_REGION)
    logger.info("✓ Memory 客户端初始化成功")
except (NoCredentialsError, ClientError) as e:
    handle_service_error(e, "Memory", "初始化客户端")
    logger.warning("Memory 功能将被禁用")
except Exception as e:
    log_error_with_context(e, "初始化 Memory 客户端", {"memory_id": MEMORY_ID})
    logger.warning("Memory 功能将被禁用")
```

### 运行时错误处理

在处理用户请求时，使用错误处理器生成友好的错误响应：

```python
@app.entrypoint
def invoke(payload, context):
    try:
        user_input = payload.get("prompt", "")
        response = agent(user_input)
        return response.message['content'][0]['text']
    except Exception as e:
        log_error_with_context(e, "处理用户请求", {
            "user_input": user_input[:50],
            "session_id": agent.state.get("session_id", "unknown")
        })
        return create_error_response(e, "处理您的请求")
```

### Gateway 工具调用

在调用 Gateway 工具时，使用错误处理器处理各种错误：

```python
async def gateway_tool_func(**kwargs):
    try:
        # 调用 Gateway 工具
        result = await session.call_tool(tool_name, kwargs)
        return result
    except (NoCredentialsError, ClientError) as e:
        _, error_msg = handle_gateway_error(
            e, 
            "调用工具", 
            gateway_config.get('gateway_name'),
            tool_name
        )
        return error_msg
    except Exception as e:
        _, error_msg = handle_gateway_error(
            e, 
            "调用工具", 
            gateway_config.get('gateway_name'),
            tool_name
        )
        return error_msg
```

### Memory Hook

在 Memory Hook 中，使用错误处理器处理加载和保存错误：

```python
def on_agent_initialized(self, event):
    try:
        turns = memory_client.get_last_k_turns(...)
        # 处理历史对话
    except (NoCredentialsError, ClientError) as e:
        handle_memory_error(e, "加载历史对话", MEMORY_ID)
    except Exception as e:
        handle_memory_error(e, "加载历史对话", MEMORY_ID)
```

## 错误处理最佳实践

### 1. 分层错误处理

- **服务层**：捕获和处理服务特定错误
- **应用层**：捕获和处理应用级错误
- **用户层**：生成用户友好的错误消息

### 2. 降级策略

当某个服务不可用时，应用应该继续运行，只是禁用该服务的功能：

```python
# 如果 Memory 初始化失败，禁用 Memory 功能但继续运行
if not memory_client:
    logger.warning("Memory 功能已禁用")
    # 不添加 Memory Hook
else:
    hooks.append(MemoryHook())
```

### 3. 详细日志记录

记录足够的上下文信息以便调试：

```python
log_error_with_context(e, "操作描述", {
    "param1": value1,
    "param2": value2,
    "session_id": session_id
})
```

### 4. 用户友好的错误消息

错误消息应该：
- 清楚地说明发生了什么错误
- 提供可操作的解决方法
- 避免暴露敏感信息

### 5. 不中断用户体验

错误处理应该：
- 捕获所有可能的异常
- 提供有意义的反馈
- 允许用户继续使用其他功能

## 测试

错误处理机制包含完整的测试套件：

```bash
# 运行所有错误处理测试
pytest test_error_handling.py -v

# 运行特定测试类
pytest test_error_handling.py::TestAuthenticationErrorHandling -v

# 运行特定测试
pytest test_error_handling.py::TestAuthenticationErrorHandling::test_handle_no_credentials_error -v
```

测试覆盖：
- ✓ 认证错误处理（5 个测试）
- ✓ 服务错误处理（6 个测试）
- ✓ 代码执行错误处理（5 个测试）
- ✓ 浏览器错误处理（5 个测试）
- ✓ Memory 错误处理（2 个测试）
- ✓ Gateway 错误处理（4 个测试）
- ✓ 错误响应创建（3 个测试）
- ✓ 错误日志记录（2 个测试）
- ✓ 自定义异常类（7 个测试）
- ✓ 集成测试（2 个测试）

**总计：40 个测试，全部通过**

## 故障排除

### 常见问题

#### 1. AWS 凭证错误

**问题**：`未找到 AWS 凭证`

**解决方法**：
```bash
# 配置 AWS 凭证
aws configure

# 或设置环境变量
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-west-2
```

#### 2. 权限不足

**问题**：`权限不足 - AccessDeniedException`

**解决方法**：
- 检查 IAM 策略是否包含必需的权限
- 参考 README.md 中的 IAM 策略示例
- 确认 IAM 角色已正确配置

#### 3. 服务不可用

**问题**：`服务暂时不可用 - ServiceUnavailableException`

**解决方法**：
- 稍后重试
- 检查 AWS 服务状态
- 确认区域配置正确

#### 4. Gateway 令牌过期

**问题**：`Gateway 认证失败 - Unauthorized`

**解决方法**：
```python
from auth_utils import refresh_gateway_token

# 刷新令牌
config = load_gateway_config()
new_token = refresh_gateway_token(config)
if new_token:
    config['access_token'] = new_token
    save_gateway_config(config)
```

## 扩展错误处理

### 添加新的错误类型

1. 定义新的异常类：

```python
class NewServiceError(AgentCoreError):
    """新服务错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "NewService", error_code)
```

2. 创建错误处理函数：

```python
def handle_new_service_error(
    error: Exception,
    operation: str = "",
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """处理新服务错误"""
    # 实现错误处理逻辑
    pass
```

3. 在应用中使用：

```python
try:
    # 调用新服务
    pass
except Exception as e:
    success, message = handle_new_service_error(e, "操作")
    print(message)
```

## 总结

AgentCore Demo 应用实现了全面的错误处理机制，涵盖所有 AgentCore 服务。错误处理机制提供：

- ✓ 统一的错误处理接口
- ✓ 自定义异常类型
- ✓ 用户友好的错误消息
- ✓ 详细的错误日志
- ✓ 降级策略
- ✓ 完整的测试覆盖

这确保了应用在遇到错误时能够：
1. 正确识别和分类错误
2. 提供有用的错误信息
3. 记录详细的调试日志
4. 优雅地降级而不是崩溃
5. 为用户提供清晰的解决方案
