# 常见问题解答 (FAQ)

本文档提供 AgentCore Strands Demo 项目的常见问题解答和详细的故障排除指南。

## 目录

- [环境配置问题](#环境配置问题)
- [AWS 凭证和权限问题](#aws-凭证和权限问题)
- [AgentCore 服务问题](#agentcore-服务问题)
- [本地运行问题](#本地运行问题)
- [云端部署问题](#云端部署问题)
- [性能和优化问题](#性能和优化问题)
- [故障排除指南](#故障排除指南)

---

## 环境配置问题

### Q1: 如何确认虚拟环境已正确激活？

**问题描述**：不确定虚拟环境是否已激活。

**解决方案**：

```bash
# 检查命令提示符
# 应该看到 (.venv) 前缀

# 检查 Python 路径
which python  # macOS/Linux
where python  # Windows

# 应该显示类似：
# /path/to/project/.venv/bin/python  # macOS/Linux
# C:\path\to\project\.venv\Scripts\python.exe  # Windows

# 如果未激活，运行：
source .venv/bin/activate  # macOS/Linux
.venv\Scripts\activate     # Windows
```

### Q2: 安装依赖时出现权限错误

**问题描述**：运行 `pip install -r requirements.txt` 时提示权限不足。

**解决方案**：

```bash
# 确保虚拟环境已激活
source .venv/bin/activate

# 如果仍然有问题，尝试升级 pip
pip install --upgrade pip

# 不要使用 sudo pip install（这会安装到系统 Python）
```

### Q3: Playwright 安装失败

**问题描述**：`playwright install chromium` 失败或超时。

**解决方案**：

```bash
# 方式 1：使用国内镜像（中国用户）
export PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright/
playwright install chromium

# 方式 2：手动下载浏览器
playwright install --with-deps chromium

# 方式 3：跳过浏览器安装（如果不使用 Browser Tool）
# 注释掉 requirements.txt 中的 playwright
```

### Q4: 如何在不同项目之间切换虚拟环境？

**问题描述**：有多个 Python 项目，如何管理虚拟环境？

**解决方案**：

```bash
# 退出当前虚拟环境
deactivate

# 切换到另一个项目
cd /path/to/other/project

# 激活该项目的虚拟环境
source .venv/bin/activate

# 每个项目都有独立的虚拟环境，互不干扰
```

---

## AWS 凭证和权限问题

### Q5: 本地运行时提示 "NoCredentialsError"

**问题描述**：运行代理时出现 `NoCredentialsError: Unable to locate credentials`。

**解决方案**：

```bash
# 方式 1：使用 AWS CLI 配置（推荐）
aws configure
# 输入：
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region: us-west-2
# - Default output format: json

# 验证配置
aws sts get-caller-identity

# 方式 2：设置环境变量
export AWS_ACCESS_KEY_ID=your_key_id
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-west-2

# 方式 3：检查凭证文件
cat ~/.aws/credentials
cat ~/.aws/config
```

### Q6: 提示 "ExpiredToken" 或 "InvalidClientTokenId"

**问题描述**：AWS 凭证已过期或无效。

**解决方案**：

```bash
# 检查凭证是否有效
aws sts get-caller-identity

# 如果使用临时凭证（如 AWS SSO），重新登录
aws sso login --profile your-profile

# 如果使用长期凭证，重新配置
aws configure

# 验证新凭证
python auth_utils.py
```

### Q7: 调用 AgentCore 服务时提示 "AccessDeniedException"

**问题描述**：有凭证但权限不足。

**解决方案**：

```bash
# 1. 检查当前用户/角色
aws sts get-caller-identity

# 2. 验证 IAM 权限
python auth_utils.py

# 3. 添加必需的 IAM 策略
# 登录 AWS 控制台 → IAM → 用户/角色 → 添加权限
# 使用 README.md 中的 IAM 策略模板

# 4. 验证特定服务权限
aws bedrock-agentcore list-memories --region us-west-2
aws bedrock list-foundation-models --region us-west-2
```

### Q8: 如何为团队成员配置最小权限？

**问题描述**：需要为团队成员配置 IAM 权限，但不想给予过多权限。

**解决方案**：

1. **开发人员权限**（本地开发和测试）：
   - 使用 README.md 中的"最小权限 IAM 策略"
   - 只包含 AgentCore 服务的读写权限
   - 不包含 IAM 管理权限

2. **部署人员权限**（云端部署）：
   - 使用 `iam_policy_cloud_deployment.json`
   - 包含 AgentCore 部署权限
   - 包含 IAM 角色创建权限（限制在 AgentCore* 角色）

3. **只读权限**（查看和监控）：
   ```json
   {
     "Effect": "Allow",
     "Action": [
       "bedrock-agentcore:Get*",
       "bedrock-agentcore:List*",
       "bedrock-agentcore:Describe*",
       "logs:GetLogEvents",
       "logs:FilterLogEvents"
     ],
     "Resource": "*"
   }
   ```

---

## AgentCore 服务问题

### Q9: Memory 功能不工作

**问题描述**：代理无法记住对话历史。

**解决方案**：

```bash
# 1. 检查 MEMORY_ID 是否设置
echo $MEMORY_ID

# 2. 如果未设置，创建 Memory 资源
python setup_memory.py

# 3. 设置环境变量
export MEMORY_ID=your_memory_id

# 4. 验证 Memory 资源
python -c "from bedrock_agentcore.memory import MemoryClient; print(MemoryClient('us-west-2').list_memories())"

# 5. 测试 Memory 功能
python run_local.py --test memory

# 6. 检查代理日志
# 应该看到 "加载历史对话" 和 "保存消息到 Memory" 的日志
```

### Q10: Gateway 连接失败

**问题描述**：无法连接到 Gateway 或调用工具失败。

**解决方案**：

```bash
# 1. 检查 Gateway 配置文件
cat gateway_config.json

# 2. 如果文件不存在，创建 Gateway
python setup_gateway.py

# 3. 测试 Gateway 连接
python test_gateway_integration.py

# 4. 检查 OAuth 令牌是否过期
python -c "from auth_utils import load_gateway_config_with_refresh; config = load_gateway_config_with_refresh(); print('Token valid' if config else 'Token expired')"

# 5. 刷新令牌
python -c "from auth_utils import refresh_gateway_token, load_gateway_config_with_refresh; import json; config = load_gateway_config_with_refresh(); new_token = refresh_gateway_token(config); print('Token refreshed' if new_token else 'Refresh failed')"

# 6. 检查 MCP 服务器是否运行
# 如果使用 stdio 模式，确保 weather_mcp_server.py 可执行
python weather_mcp_server.py  # 应该启动服务器
```

### Q11: Code Interpreter 执行超时

**问题描述**：代码执行时间过长或超时。

**解决方案**：

```bash
# 1. 检查代码复杂度
# Code Interpreter 会话默认超时 15 分钟

# 2. 优化代码
# - 避免无限循环
# - 减少计算复杂度
# - 使用更高效的算法

# 3. 测试简单代码
python -c "
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
c = CodeInterpreter('us-west-2')
c.start()
result = c.invoke('executeCode', {'language': 'python', 'code': 'print(1+1)'})
print(result)
c.stop()
"

# 4. 检查会话状态
# 确保每次执行后正确关闭会话
```

### Q12: Browser Tool 无法访问某些网站

**问题描述**：访问特定网站时失败或超时。

**解决方案**：

```bash
# 1. 测试简单网站
python -c "
import asyncio
from bedrock_agentcore.tools.browser_client import browser_session
from playwright.async_api import async_playwright

async def test():
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(ws_url, headers=headers)
            page = browser.contexts[0].pages[0]
            await page.goto('https://example.com', timeout=30000)
            print(await page.title())

asyncio.run(test())
"

# 2. 增加超时时间
# await page.goto(url, timeout=60000)  # 60 秒

# 3. 处理反爬虫机制
# 某些网站可能阻止自动化访问
# 尝试添加 User-Agent 或其他头信息

# 4. 检查网络连接
ping example.com
curl -I https://example.com
```

### Q13: 如何查看 AgentCore 服务的详细日志？

**问题描述**：需要调试 AgentCore 服务调用。

**解决方案**：

```python
# 在代码中启用详细日志
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# 或者在运行时设置环境变量
export LOG_LEVEL=DEBUG
python agent.py

# 查看特定模块的日志
logger = logging.getLogger('bedrock_agentcore')
logger.setLevel(logging.DEBUG)
```

---

## 本地运行问题

### Q14: 本地运行时代理响应很慢

**问题描述**：本地运行代理时响应时间过长。

**解决方案**：

```bash
# 1. 检查网络连接
# AgentCore 服务都在 AWS 云端，需要良好的网络连接
ping bedrock.us-west-2.amazonaws.com

# 2. 检查 AWS 区域
# 使用离您最近的区域
export AWS_REGION=us-west-2  # 或其他区域

# 3. 检查是否是首次调用（冷启动）
# 首次调用 Bedrock 模型可能需要更长时间

# 4. 优化提示词长度
# 减少系统提示词和历史对话的长度

# 5. 检查 Memory 加载
# 减少加载的历史对话轮数
# 在 agent.py 中修改 k=3 为 k=1
```

### Q15: 本地运行时出现 "Connection reset" 错误

**问题描述**：网络连接被重置。

**解决方案**：

```bash
# 1. 检查网络稳定性
ping -c 10 bedrock.us-west-2.amazonaws.com

# 2. 检查防火墙设置
# 确保允许 HTTPS (443) 出站连接

# 3. 检查代理设置
# 如果使用公司网络，可能需要配置代理
export HTTP_PROXY=http://proxy.company.com:8080
export HTTPS_PROXY=http://proxy.company.com:8080

# 4. 重试机制
# 代码中已包含基本的错误处理
# 可以手动重试失败的操作

# 5. 检查 AWS 服务状态
# 访问 https://status.aws.amazon.com/
```

### Q16: 如何在本地运行时使用不同的 AWS 配置文件？

**问题描述**：有多个 AWS 账户或配置文件。

**解决方案**：

```bash
# 1. 列出所有配置文件
aws configure list-profiles

# 2. 使用特定配置文件
export AWS_PROFILE=your-profile-name
python agent.py

# 3. 或者在代码中指定
# 修改 agent.py 中的 boto3 客户端初始化
import boto3
session = boto3.Session(profile_name='your-profile-name')
client = session.client('bedrock-runtime', region_name='us-west-2')

# 4. 验证当前配置文件
aws sts get-caller-identity --profile your-profile-name
```

---

## 云端部署问题

### Q17: 部署时提示 "AgentCore CLI not found"

**问题描述**：`agentcore` 命令不可用。

**解决方案**：

```bash
# 1. 安装 AgentCore CLI
pip install bedrock-agentcore-cli

# 2. 验证安装
agentcore --version

# 3. 如果仍然找不到，检查 PATH
which agentcore  # macOS/Linux
where agentcore  # Windows

# 4. 确保虚拟环境已激活
source .venv/bin/activate

# 5. 重新安装
pip uninstall bedrock-agentcore-cli
pip install bedrock-agentcore-cli
```

### Q18: 部署失败，提示权限不足

**问题描述**：`agentcore deploy` 失败，提示 IAM 权限错误。

**解决方案**：

```bash
# 1. 检查当前用户权限
aws sts get-caller-identity

# 2. 验证部署权限
# 需要以下权限：
# - bedrock-agentcore:CreateAgent
# - bedrock-agentcore:UpdateAgent
# - iam:CreateRole
# - iam:PassRole
# - s3:PutObject

# 3. 应用部署 IAM 策略
# 参考 README.md 中的"IAM 权限配置（云端部署）"部分

# 4. 使用具有足够权限的配置文件
export AWS_PROFILE=admin-profile
agentcore deploy

# 5. 检查详细错误
agentcore deploy --debug
```

### Q19: 部署成功但调用失败

**问题描述**：部署显示成功，但 `agentcore invoke` 失败。

**解决方案**：

```bash
# 1. 检查代理状态
agentcore describe
# 确保 Status 为 ACTIVE

# 2. 查看部署日志
agentcore logs --tail 100

# 3. 测试基本调用
agentcore invoke '{"prompt": "hello"}' --session-id test-$(date +%s)

# 4. 检查环境变量
# 确保 MEMORY_ID 等环境变量已正确配置
agentcore describe --query environment

# 5. 验证 IAM 执行角色
# 代理的执行角色需要访问 AgentCore 服务的权限
aws iam get-role --role-name AgentCoreExecutionRole

# 6. 运行部署测试脚本
python test_deployment.py
```

### Q20: 如何回滚到之前的部署版本？

**问题描述**：新部署有问题，需要回滚。

**解决方案**：

```bash
# 1. 查看部署历史
agentcore history

# 2. 回滚到上一个版本
agentcore rollback

# 3. 回滚到特定版本
agentcore rollback --version v2

# 4. 如果没有 rollback 命令，手动重新部署
# 切换到之前的 Git 提交
git checkout <previous-commit>
agentcore deploy

# 5. 验证回滚
agentcore invoke '{"prompt": "test"}' --session-id test
```

### Q21: 云端部署的成本如何控制？

**问题描述**：担心云端部署成本过高。

**解决方案**：

1. **监控成本**：
```bash
# 使用 AWS Cost Explorer 查看成本
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics BlendedCost \
  --filter file://filter.json
```

2. **优化策略**：
   - 设置合理的超时时间（避免长时间运行）
   - 使用缓存减少重复调用
   - 限制 Memory 历史加载数量
   - 监控和优化 token 使用
   - 设置 CloudWatch 告警

3. **成本估算**：
   - 参考 README.md 中的"成本估算"部分
   - 使用 AWS Pricing Calculator

4. **设置预算告警**：
```bash
# 在 AWS 控制台设置预算告警
# Billing → Budgets → Create budget
```

---

## 性能和优化问题

### Q22: 如何提高代理响应速度？

**问题描述**：代理响应时间较长。

**解决方案**：

1. **优化提示词**：
   - 减少系统提示词长度
   - 限制历史对话加载数量
   - 使用更简洁的指令

2. **优化 Memory 使用**：
```python
# 在 agent.py 中减少历史加载
turns = memory_client.get_last_k_turns(
    memory_id=MEMORY_ID,
    actor_id="user",
    session_id=session_id,
    k=1  # 从 3 改为 1
)
```

3. **使用流式响应**：
```python
# 使用 Bedrock 的流式 API
response = model.invoke_stream(prompt)
for chunk in response:
    print(chunk, end='', flush=True)
```

4. **缓存常用结果**：
```python
# 缓存 Gateway 工具列表
@lru_cache(maxsize=1)
def get_gateway_tools():
    return discover_gateway_tools(gateway_config)
```

5. **并行调用**：
```python
# 并行调用多个工具
import asyncio
results = await asyncio.gather(
    call_tool_1(),
    call_tool_2(),
    call_tool_3()
)
```

### Q23: Memory 存储的对话历史过多，如何清理？

**问题描述**：Memory 中积累了大量历史对话。

**解决方案**：

```python
# 1. 查看 Memory 配置
from bedrock_agentcore.memory import MemoryClient
client = MemoryClient(region_name='us-west-2')
memory = client.get_memory(memory_id='your_memory_id')
print(f"事件过期时间: {memory.get('eventExpiryDays')} 天")

# 2. Memory 会自动清理过期事件
# 默认 30 天后自动删除

# 3. 手动删除特定会话的历史
# 注意：AgentCore Memory API 可能不支持删除单个事件
# 只能删除整个 Memory 资源

# 4. 创建新的 Memory 资源
python setup_memory.py
# 更新 MEMORY_ID 环境变量

# 5. 在代码中限制历史加载
# 只加载最近的对话，不加载全部历史
```

### Q24: 如何监控代理的性能指标？

**问题描述**：需要监控代理的响应时间、错误率等指标。

**解决方案**：

1. **使用 CloudWatch（云端部署）**：
```bash
# 查看指标
agentcore metrics

# 在 AWS 控制台查看
# CloudWatch → Metrics → BedrockAgentCore
```

2. **本地监控**：
```python
# 在代码中添加性能监控
import time

start_time = time.time()
response = agent(user_input)
duration = time.time() - start_time

logger.info(f"响应时间: {duration:.2f} 秒")

# 记录到文件
with open('performance.log', 'a') as f:
    f.write(f"{time.time()},{duration}\n")
```

3. **使用 Python 性能分析工具**：
```python
# 使用 cProfile
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# 运行代理
response = agent(user_input)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(10)  # 显示前 10 个最慢的函数
```

4. **设置告警**：
```bash
# 在 CloudWatch 中设置告警
# 例如：响应时间 > 10 秒时发送通知
```

---

## 故障排除指南

### 系统性故障排除流程

当遇到问题时，按以下顺序排查：

#### 1. 环境检查

```bash
# 检查 Python 版本
python --version  # 应该是 3.10+

# 检查虚拟环境
which python  # 应该指向 .venv

# 检查依赖安装
pip list | grep bedrock
pip list | grep strands
```

#### 2. AWS 凭证检查

```bash
# 验证凭证
aws sts get-caller-identity

# 运行认证工具
python auth_utils.py

# 检查权限
python -c "from auth_utils import check_iam_permissions; all_valid, perms = check_iam_permissions(); print(perms)"
```

#### 3. AgentCore 资源检查

```bash
# 检查 Memory
echo $MEMORY_ID
python -c "from bedrock_agentcore.memory import MemoryClient; print(MemoryClient('us-west-2').list_memories())"

# 检查 Gateway
cat gateway_config.json
python test_gateway_integration.py

# 运行完整测试
python run_local.py
```

#### 4. 日志分析

```bash
# 本地运行时启用详细日志
export LOG_LEVEL=DEBUG
python agent.py

# 云端部署时查看日志
agentcore logs --tail 100 --follow

# 搜索特定错误
agentcore logs --tail 1000 | grep ERROR
```

#### 5. 网络诊断

```bash
# 检查 AWS 服务连接
ping bedrock.us-west-2.amazonaws.com
curl -I https://bedrock.us-west-2.amazonaws.com

# 检查代理设置
echo $HTTP_PROXY
echo $HTTPS_PROXY

# 测试 DNS 解析
nslookup bedrock.us-west-2.amazonaws.com
```

#### 6. 隔离问题

```bash
# 测试单个组件
python run_local.py --test memory
python run_local.py --test gateway
python run_local.py --test code
python run_local.py --test browser

# 使用最小配置运行
# 临时禁用 Memory、Gateway 等
unset MEMORY_ID
rm gateway_config.json
python agent.py
```

### 常见错误代码和解决方案

| 错误代码 | 描述 | 解决方案 |
|---------|------|---------|
| NoCredentialsError | 未找到 AWS 凭证 | 运行 `aws configure` |
| ExpiredToken | AWS 令牌已过期 | 刷新凭证或重新登录 |
| AccessDeniedException | 权限不足 | 检查 IAM 策略 |
| ResourceNotFoundException | 资源不存在 | 检查 MEMORY_ID 或 Gateway 配置 |
| ThrottlingException | 请求被限流 | 减少请求频率或申请提高配额 |
| ValidationException | 参数验证失败 | 检查 API 调用参数 |
| ServiceUnavailableException | 服务不可用 | 稍后重试或检查 AWS 服务状态 |
| TimeoutError | 操作超时 | 增加超时时间或优化代码 |

### 获取帮助

如果以上方法都无法解决问题：

1. **查看详细文档**：
   - [docs/runtime.md](docs/runtime.md)
   - [docs/memory.md](docs/memory.md)
   - [docs/gateway.md](docs/gateway.md)
   - [docs/error_handling.md](docs/error_handling.md)
   - [docs/deployment.md](docs/deployment.md)

2. **运行诊断脚本**：
```bash
# 运行完整诊断
python run_local.py --interactive

# 运行认证诊断
python auth_utils.py

# 运行错误处理测试
python error_handlers.py
```

3. **收集诊断信息**：
```bash
# 创建诊断报告
cat > diagnostic_report.txt << EOF
Python 版本: $(python --version)
虚拟环境: $(which python)
AWS 凭证: $(aws sts get-caller-identity 2>&1)
依赖版本: $(pip list | grep -E "bedrock|strands")
环境变量: MEMORY_ID=$MEMORY_ID, AWS_REGION=$AWS_REGION
Gateway 配置: $(cat gateway_config.json 2>&1)
最近日志: $(tail -50 *.log 2>&1)
EOF

cat diagnostic_report.txt
```

4. **联系支持**：
   - 提供诊断报告
   - 描述问题的详细步骤
   - 包含错误消息和日志

---

## 最佳实践建议

### 开发环境

1. **始终使用虚拟环境**
2. **定期更新依赖包**：`pip install --upgrade -r requirements.txt`
3. **使用版本控制**：提交前确保 `.gitignore` 正确配置
4. **本地测试充分后再部署**

### 安全性

1. **不要提交凭证到 Git**
2. **定期轮换 AWS 访问密钥**
3. **使用最小权限原则**
4. **启用 MFA（多因素认证）**

### 性能优化

1. **限制 Memory 历史加载数量**
2. **使用缓存减少重复调用**
3. **监控和优化 token 使用**
4. **设置合理的超时时间**

### 成本控制

1. **监控 AWS 成本**
2. **设置预算告警**
3. **及时清理不用的资源**
4. **使用免费套餐额度**

---

## 更新日志

- **2024-01-15**: 初始版本，包含基本 FAQ 和故障排除指南
- **2024-01-15**: 添加云端部署相关问题
- **2024-01-15**: 添加性能优化和成本控制建议

---

**注意**：本文档会持续更新。如果您遇到新的问题或有改进建议，欢迎反馈。
