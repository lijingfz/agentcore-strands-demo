# 云端部署测试脚本实现说明

## 概述

本文档说明了任务 14（创建云端部署测试脚本）的实现细节。

## 实现内容

### 1. 创建 test_deployment.py 脚本 ✓

创建了完整的云端部署测试脚本，包含以下功能：

#### 核心功能

- **部署状态检查**：验证代理是否已部署且状态为 ACTIVE
- **基本调用测试**：测试代理的基本响应功能
- **Memory 服务测试**：验证对话历史的存储和检索
- **Gateway 工具测试**：验证外部 API 工具调用（天气查询）
- **Code Interpreter 测试**：验证 Python 代码执行功能
- **Browser Tool 测试**：验证网页访问功能
- **错误处理测试**：验证错误处理机制

#### 命令行选项

```bash
# 运行所有测试
python test_deployment.py

# 运行特定测试
python test_deployment.py --test basic
python test_deployment.py --test memory
python test_deployment.py --test gateway
python test_deployment.py --test code
python test_deployment.py --test browser
python test_deployment.py --test error

# 指定代理名称
python test_deployment.py --agent-name my-agent

# 指定会话 ID
python test_deployment.py --session-id my-session

# 显示部署日志
python test_deployment.py --logs
python test_deployment.py --logs --log-lines 100
```

#### 测试流程

1. **前置检查**
   - 检查 AgentCore CLI 是否已安装
   - 检查代理是否已部署
   - 显示代理信息和状态

2. **执行测试**
   - 按顺序执行所有测试或指定测试
   - 每个测试都有合理的超时设置
   - 测试之间有适当的延迟以确保服务状态同步

3. **结果报告**
   - 显示每个测试的详细结果
   - 统计通过/失败的测试数量
   - 提供后续操作建议

#### 测试验证逻辑

**基本调用测试**：
- 发送简单问候
- 验证响应非空且长度合理

**Memory 服务测试**：
- 第一次调用：告诉代理一个信息
- 等待 2 秒确保 Memory 保存完成
- 第二次调用：询问代理记住的信息
- 验证响应中包含之前的信息

**Gateway 工具测试**：
- 检查 Gateway 配置文件是否存在
- 发送天气查询请求
- 验证响应中包含天气相关关键词

**Code Interpreter 测试**：
- 请求计算斐波那契数列
- 验证响应中包含正确的数列结果

**Browser Tool 测试**：
- 请求访问 example.com
- 验证响应中包含页面标题

**错误处理测试**：
- 发送可能触发错误的请求
- 验证代理能够正确处理并响应

### 2. 实现云端代理调用测试 ✓

实现了 `invoke_agent()` 函数，通过 AgentCore CLI 调用云端代理：

```python
def invoke_agent(prompt: str, session_id: str, agent_name: Optional[str] = None, 
                timeout: int = 60) -> Tuple[bool, str, Optional[str]]:
    """
    调用云端代理
    
    Args:
        prompt: 用户输入
        session_id: 会话 ID
        agent_name: 代理名称（可选）
        timeout: 超时时间（秒）
    
    Returns:
        (success, message, response): 是否成功、消息和代理响应
    """
```

特点：
- 支持自定义超时时间
- 支持指定代理名称
- 完整的错误处理
- 返回详细的成功/失败信息

### 3. 验证所有 AgentCore 服务在云端可用 ✓

实现了 6 个独立的测试函数，验证所有 AgentCore 服务：

1. `test_basic_invocation()` - 基本调用
2. `test_memory_integration()` - Memory 服务
3. `test_gateway_integration()` - Gateway 工具
4. `test_code_interpreter()` - Code Interpreter
5. `test_browser_tool()` - Browser Tool
6. `test_error_handling()` - 错误处理

每个测试函数：
- 独立运行，互不依赖
- 有明确的验证逻辑
- 返回详细的测试结果
- 包含错误处理和超时控制

### 4. 添加部署验证步骤到 README.md ✓

在 README.md 中添加了完整的"验证部署"章节，包括：

#### 使用部署测试脚本

- 详细的使用说明和命令示例
- 测试脚本验证的内容清单
- 测试输出示例

#### 手动验证步骤

- 6 个手动验证步骤，对应每个功能
- 每个步骤都有预期结果说明
- 包含查看日志的方法

#### 验证检查清单

- 9 项检查清单，确保部署完全正常
- 可以逐项勾选验证

#### 常见验证问题

- 4 个常见问题及解决方案
- 包含具体的命令和操作步骤

## 技术实现细节

### 依赖项

脚本使用标准库，无需额外依赖：
- `subprocess` - 调用 AgentCore CLI
- `json` - 处理 JSON 数据
- `time` - 时间控制和延迟
- `argparse` - 命令行参数解析
- `logging` - 日志记录

### 错误处理

- 所有外部调用都有 try-except 包装
- 超时控制防止测试挂起
- 详细的错误消息帮助诊断问题
- 优雅的失败处理，不会中断其他测试

### 超时设置

根据不同服务的特点设置合理的超时：
- 基本调用：60 秒
- Memory 测试：60 秒（包含 2 秒延迟）
- Gateway 调用：90 秒（外部 API 调用）
- Code Interpreter：90 秒（代码执行）
- Browser Tool：120 秒（浏览器操作）
- 错误处理：60 秒

### 会话管理

- 默认生成唯一的会话 ID（基于时间戳）
- 支持用户指定会话 ID
- Memory 测试使用同一会话 ID 验证上下文保持

## 使用示例

### 场景 1：部署后完整验证

```bash
# 部署代理
./deploy.sh

# 运行完整测试
python test_deployment.py

# 查看日志
python test_deployment.py --logs
```

### 场景 2：快速验证特定功能

```bash
# 只测试基本调用
python test_deployment.py --test basic

# 只测试 Memory
python test_deployment.py --test memory
```

### 场景 3：调试失败的测试

```bash
# 运行测试并查看日志
python test_deployment.py --test gateway --logs --log-lines 100

# 查看 AgentCore 日志
agentcore logs --tail 100

# 检查代理状态
agentcore describe
```

### 场景 4：多代理环境

```bash
# 测试特定代理
python test_deployment.py --agent-name production-agent

# 测试开发代理
python test_deployment.py --agent-name dev-agent
```

## 测试覆盖

脚本覆盖了需求 10.5 的所有方面：

- ✓ 验证代理在云端可访问
- ✓ 验证所有 AgentCore 服务可用
- ✓ 验证 Memory 服务集成
- ✓ 验证 Gateway 工具调用
- ✓ 验证 Code Interpreter 功能
- ✓ 验证 Browser Tool 功能
- ✓ 验证错误处理机制
- ✓ 提供详细的测试报告
- ✓ 提供故障排除建议

## 文档更新

### README.md 更新

1. **验证部署章节**（新增）
   - 使用部署测试脚本
   - 手动验证步骤
   - 验证检查清单
   - 常见验证问题

2. **项目结构**
   - 标记 test_deployment.py 为已完成 ✓

### 相关文档

- `docs/deployment.md` - 包含云端部署的详细指南
- `DEPLOYMENT_QUICKSTART.md` - 快速部署指南
- `CLOUD_DEPLOYMENT_IMPLEMENTATION.md` - 部署实现说明

## 最佳实践

### 测试顺序

建议按以下顺序运行测试：
1. 基本调用 - 验证代理可访问
2. Memory 服务 - 验证状态管理
3. Gateway 工具 - 验证外部集成
4. Code Interpreter - 验证代码执行
5. Browser Tool - 验证网页访问
6. 错误处理 - 验证健壮性

### 测试频率

- **部署后**：立即运行完整测试
- **更新后**：运行完整测试验证功能
- **定期检查**：每天运行一次基本测试
- **问题排查**：运行特定测试定位问题

### 日志分析

```bash
# 查看测试相关的日志
agentcore logs --tail 100 | grep -i "test"

# 查看错误日志
agentcore logs --tail 100 | grep -i "error"

# 持续监控
agentcore logs --follow
```

## 故障排除

### 问题：测试脚本报告 CLI 未安装

**解决方案**：
```bash
pip install bedrock-agentcore-cli
agentcore --version
```

### 问题：测试报告代理未部署

**解决方案**：
```bash
# 检查部署状态
agentcore describe

# 如果未部署
./deploy.sh
```

### 问题：所有测试超时

**解决方案**：
```bash
# 检查网络连接
ping bedrock-agentcore.us-west-2.amazonaws.com

# 检查 AWS 凭证
aws sts get-caller-identity

# 检查代理状态
agentcore describe
```

### 问题：Memory 测试失败

**解决方案**：
```bash
# 检查 MEMORY_ID
echo $MEMORY_ID

# 创建 Memory 资源
python setup_memory.py

# 重新部署
agentcore deploy
```

## 总结

任务 14 已完全实现，包括：

1. ✓ 创建了功能完整的 test_deployment.py 脚本
2. ✓ 实现了云端代理调用测试
3. ✓ 验证了所有 AgentCore 服务在云端可用
4. ✓ 添加了详细的部署验证步骤到 README.md

脚本提供了：
- 自动化测试所有 AgentCore 服务
- 灵活的命令行选项
- 详细的测试报告
- 完整的错误处理
- 清晰的使用文档

用户现在可以轻松验证云端部署是否正常工作，并快速诊断任何问题。
