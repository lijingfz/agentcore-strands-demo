# AgentCore Strands Demo

这是一个演示性的 Agentic 应用，展示如何使用 Strands Agent 框架开发智能代理，并通过 AWS Bedrock AgentCore 平台部署和运行。

## 项目概述

本项目集成了 AWS Bedrock AgentCore 的核心服务组件：

- **Runtime**: 无服务器运行时，负责代理的部署和扩展
- **Memory**: 提供短期和长期记忆能力，存储对话历史和知识
- **Gateway**: 将外部 API 转换为代理工具（通过 MCP 协议）
- **Identity**: 提供身份认证和访问控制
- **Code Interpreter**: 在隔离沙箱中执行 Python 代码
- **Browser Tool**: 与网页进行交互

## 架构说明

### 本地开发 vs 云端部署

**重要理解**：
- **所有 AgentCore 服务都是 AWS 云端托管的**：Memory、Gateway、Code Interpreter、Browser 都运行在 AWS 云端
- **本地开发**：代理逻辑在本地 Python 进程中运行，通过 AWS API 调用云端 AgentCore 服务
- **云端部署**：代理逻辑在 AgentCore Runtime 托管容器中运行，通过 AWS API 调用云端 AgentCore 服务

### 本地开发的优势
- 快速迭代：修改代码后立即测试，无需重新部署
- 调试方便：可以使用本地调试工具
- 成本较低：只在测试时调用云端服务
- 完整功能：所有 AgentCore 服务都可以在本地调用

## 快速开始

### 前置要求

1. **Python 3.10+**
2. **AWS 账户**，并配置好凭证
3. **AWS CLI** 已安装并配置
4. **AgentCore CLI** 已安装（用于云端部署）

### 安装步骤

#### 1. 克隆项目并创建虚拟环境

**什么是虚拟环境？**

虚拟环境是 Python 的一个隔离环境，可以为每个项目创建独立的依赖包空间，避免不同项目之间的包版本冲突。

**创建和激活虚拟环境：**

```bash
# 创建虚拟环境（在项目根目录）
python -m venv .venv

# 激活虚拟环境
# macOS/Linux:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate

# 验证虚拟环境已激活
# 命令提示符应该显示 (.venv) 前缀
# 检查 Python 路径
which python  # macOS/Linux
where python  # Windows
# 应该显示 .venv 目录中的 Python
```

**退出虚拟环境：**

```bash
deactivate
```

**重要提示：**
- ✅ 每次运行项目前都要激活虚拟环境
- ✅ .venv 目录已添加到 .gitignore，不会提交到版本控制
- ✅ 虚拟环境只需创建一次，但每次打开新终端都需要激活

#### 2. 安装依赖

```bash
pip install -r requirements.txt

# 安装 Playwright 浏览器（用于 Browser Tool）
playwright install chromium
```

#### 3. 配置 AWS 凭证

**重要**：本项目需要有效的 AWS 凭证才能调用 AgentCore 服务。

##### 方式 1：使用 AWS CLI 配置（推荐）

```bash
# 安装 AWS CLI（如果尚未安装）
# macOS: brew install awscli
# Linux: pip install awscli
# Windows: 下载安装程序

# 配置凭证
aws configure

# 系统会提示输入：
# AWS Access Key ID: 您的访问密钥 ID
# AWS Secret Access Key: 您的秘密访问密钥
# Default region name: us-west-2
# Default output format: json

# 验证配置
aws sts get-caller-identity
```

##### 方式 2：设置环境变量

```bash
# 设置凭证环境变量
export AWS_ACCESS_KEY_ID=your_access_key_id
export AWS_SECRET_ACCESS_KEY=your_secret_access_key
export AWS_REGION=us-west-2

# 验证凭证
aws sts get-caller-identity
```

##### 方式 3：使用 IAM 角色（EC2/ECS/Lambda）

如果在 AWS 环境中运行（如 EC2、ECS、Lambda），可以使用 IAM 角色：

```bash
# 无需配置凭证，SDK 会自动使用实例角色
# 确保实例角色具有必需的权限
```

##### 凭证安全最佳实践

- ✅ **不要**在代码中硬编码凭证
- ✅ **不要**将凭证提交到版本控制系统
- ✅ 使用 AWS CLI 配置或环境变量
- ✅ 定期轮换访问密钥
- ✅ 使用最小权限原则配置 IAM 策略
- ✅ 在生产环境使用 IAM 角色而非长期凭证

#### 4. 配置 IAM 权限

确保您的 AWS 凭证具有以下权限：

**最小权限 IAM 策略示例**：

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
      "Resource": "arn:aws:bedrock:*::foundation-model/*"
    },
    {
      "Sid": "AgentCoreServices",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateMemory",
        "bedrock-agentcore:GetMemory",
        "bedrock-agentcore:ListMemories",
        "bedrock-agentcore:DeleteMemory",
        "bedrock-agentcore:CreateEvent",
        "bedrock-agentcore:GetLastKTurns",
        "bedrock-agentcore:QueryMemory",
        "bedrock-agentcore:CreateGateway",
        "bedrock-agentcore:GetGateway",
        "bedrock-agentcore:ListGateways",
        "bedrock-agentcore:DeleteGateway",
        "bedrock-agentcore:CreateGatewayTarget",
        "bedrock-agentcore:ListGatewayTargets",
        "bedrock-agentcore:InvokeGateway",
        "bedrock-agentcore:StartCodeInterpreterSession",
        "bedrock-agentcore:InvokeCodeInterpreter",
        "bedrock-agentcore:StopCodeInterpreterSession",
        "bedrock-agentcore:StartBrowserSession",
        "bedrock-agentcore:StopBrowserSession",
        "bedrock-agentcore:ConnectBrowserAutomationStream"
      ],
      "Resource": "*"
    },
    {
      "Sid": "IAMForGateway",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole",
        "iam:AttachRolePolicy",
        "iam:GetRole",
        "iam:PassRole"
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

**如何应用 IAM 策略**：

1. 登录 AWS 控制台
2. 进入 IAM 服务
3. 选择"用户"或"角色"
4. 点击"添加权限" → "创建内联策略"
5. 选择 JSON 标签，粘贴上述策略
6. 保存策略

#### 5. 创建 AgentCore 资源（首次运行）

```bash
# 创建 Memory 资源
python setup_memory.py

# 创建 Gateway 资源
python setup_gateway.py

# 测试 Gateway 集成
python test_gateway_integration.py

# 记录返回的 MEMORY_ID
export MEMORY_ID=your_memory_id

# Gateway 配置会自动保存到 gateway_config.json
```

### 本地运行

#### 理解本地运行模式

**重要概念**：
- **所有 AgentCore 服务都是 AWS 云端托管的**：Memory、Gateway、Code Interpreter、Browser 都运行在 AWS 云端
- **本地开发**：代理逻辑在本地 Python 进程中运行，通过 boto3 客户端调用云端 AgentCore 服务 API
- **优势**：快速迭代、方便调试、无需每次都部署

**服务调用流程**：

```
本地 Python 进程 (agent.py)
    ↓
boto3 客户端 (使用 AWS 凭证)
    ↓
AWS API (通过 HTTPS)
    ↓
AgentCore 云端服务
    ├── Memory Service (存储对话历史)
    ├── Gateway Service (调用外部 API)
    ├── Code Interpreter (执行代码)
    └── Browser Service (访问网页)
```

#### 运行测试脚本

**推荐：先运行测试脚本验证所有服务**

```bash
# 确保虚拟环境已激活
source .venv/bin/activate  # macOS/Linux
.venv\Scripts\activate     # Windows

# 运行所有服务测试
python run_local.py

# 交互式测试模式（推荐）
python run_local.py --interactive

# 只测试特定服务
python run_local.py --test memory
python run_local.py --test gateway
python run_local.py --test code
python run_local.py --test browser
```

测试脚本会验证：
- ✓ 虚拟环境是否激活
- ✓ AWS 凭证是否配置
- ✓ Memory 服务是否可用
- ✓ Gateway 服务是否可用
- ✓ Code Interpreter 是否可用
- ✓ Browser Tool 是否可用

#### 运行代理

```bash
# 方式 1：交互式命令行模式（推荐用于测试）
python agent.py

# 方式 2：HTTP 服务器模式（模拟 Runtime API）
RUN_SERVER=true python agent.py

# 方式 3：通过测试脚本启动
python run_local.py --interactive
# 然后选择选项 6
```

#### 本地运行示例对话

```
用户: 你好，请介绍一下你自己
代理: 你好！我是一个由 AWS Bedrock AgentCore 提供支持的智能助手...

用户: 北京今天天气怎么样？
代理: [调用 Gateway 天气工具]
代理: 北京今天晴天，温度 20°C...

用户: 帮我计算斐波那契数列的前 10 个数
代理: [调用 Code Interpreter]
代理: 斐波那契数列的前 10 个数是：1, 1, 2, 3, 5, 8, 13, 21, 34, 55

用户: 访问 https://example.com 并告诉我页面标题
代理: [调用 Browser Tool]
代理: 页面标题是 "Example Domain"
```

### 云端部署

#### 理解云端部署

**云端部署 vs 本地开发**：

- **本地开发**：代理逻辑在本地 Python 进程中运行，通过 boto3 调用云端 AgentCore 服务
- **云端部署**：代理逻辑在 AgentCore Runtime 托管容器中运行，通过 AWS API 调用云端 AgentCore 服务

**云端部署的优势**：
- ✅ 生产级运行环境
- ✅ 自动扩展和负载均衡
- ✅ 无需管理基础设施
- ✅ 集成 CloudWatch 监控和日志
- ✅ 高可用性和容错能力

#### 前置要求

1. **AgentCore CLI 已安装**

```bash
# 安装 AgentCore CLI
pip install bedrock-agentcore-cli

# 验证安装
agentcore --version
```

2. **AWS CLI 已配置**

```bash
# 配置 AWS CLI（如果尚未配置）
aws configure

# 验证配置
aws sts get-caller-identity
```

3. **IAM 权限配置**

确保您的 AWS 凭证具有部署权限。详细的 IAM 策略请参考 [IAM 权限配置](#iam-权限配置-云端部署)。

4. **AgentCore 资源已创建**

```bash
# 创建 Memory 资源（如果尚未创建）
python setup_memory.py
export MEMORY_ID=your_memory_id

# 创建 Gateway 资源（如果尚未创建）
python setup_gateway.py
```

#### 部署方式

##### 方式 1：使用部署脚本（推荐）

项目提供了自动化部署脚本 `deploy.sh`，它会：
- ✓ 检查所有前置条件
- ✓ 验证 AWS 凭证和权限
- ✓ 检查必需文件和资源
- ✓ 配置和部署代理
- ✓ 提供后续操作指南

```bash
# 运行部署脚本
./deploy.sh
```

部署脚本会自动执行以下步骤：
1. 检查 Python、AWS CLI、AgentCore CLI
2. 验证 AWS 凭证
3. 检查必需文件（agent.py、requirements.txt）
4. 检查 AgentCore 资源（Memory、Gateway）
5. 配置代理（agentcore configure）
6. 部署到云端（agentcore deploy）

##### 方式 2：手动部署

如果您想手动控制每个步骤：

**步骤 1：配置代理**

```bash
# 配置代理入口点
agentcore configure -e agent.py

# 这会创建 .agentcore 配置目录
```

**步骤 2：（可选）自定义配置**

编辑 `.agentcore/config.yaml` 文件以自定义配置：

```yaml
agent_name: agentcore-strands-demo
runtime:
  python_version: "3.10"
  entry_point: agent.py
  handler: invoke
environment:
  MEMORY_ID: ${MEMORY_ID}
  AWS_REGION: us-west-2
resources:
  memory: 2048
  timeout: 900
```

**步骤 3：部署到 AWS**

```bash
# 部署到 AgentCore Runtime
agentcore deploy

# 部署到特定区域
agentcore deploy --region us-west-2

# 部署并指定代理名称
agentcore deploy --name my-agent
```

部署过程会：
- 打包代理代码和依赖
- 上传到 AWS
- 创建 AgentCore Runtime 资源
- 配置 IAM 执行角色
- 返回代理端点 URL

**步骤 4：验证部署**

```bash
# 查看代理信息
agentcore describe

# 输出示例：
# Agent Name: agentcore-strands-demo
# Status: ACTIVE
# Region: us-west-2
# Endpoint: https://xxx.execute-api.us-west-2.amazonaws.com/prod
# Created: 2024-01-15 10:30:00
```

#### 调用云端代理

部署成功后，您可以通过多种方式调用云端代理：

##### 方式 1：使用 AgentCore CLI

```bash
# 基本调用
agentcore invoke '{"prompt": "你好，请介绍一下你自己"}'

# 指定会话 ID（用于保持对话上下文）
agentcore invoke '{"prompt": "我的名字是张三"}' --session-id user-123

# 继续同一会话
agentcore invoke '{"prompt": "我的名字是什么？"}' --session-id user-123

# 从文件读取输入
agentcore invoke --input-file request.json --session-id user-123
```

##### 方式 2：使用 AWS SDK（Python）

```python
import boto3
import json

# 创建 AgentCore Runtime 客户端
client = boto3.client('bedrock-agentcore-runtime', region_name='us-west-2')

# 调用代理
response = client.invoke_agent(
    agentId='your-agent-id',
    sessionId='user-123',
    inputText='你好，请介绍一下你自己'
)

# 处理响应
for event in response['completion']:
    if 'chunk' in event:
        print(event['chunk']['bytes'].decode('utf-8'))
```

##### 方式 3：使用 HTTP API

```bash
# 获取代理端点
AGENT_ENDPOINT=$(agentcore describe --query endpoint --output text)

# 调用代理
curl -X POST $AGENT_ENDPOINT \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(aws sts get-session-token --query Credentials.SessionToken --output text)" \
  -d '{
    "prompt": "你好，请介绍一下你自己",
    "session_id": "user-123"
  }'
```

#### 查看日志和监控

##### 查看实时日志

```bash
# 查看最新日志
agentcore logs --tail

# 查看最近 100 行日志
agentcore logs --tail 100

# 持续监控日志（类似 tail -f）
agentcore logs --follow

# 查看特定时间范围的日志
agentcore logs --start-time "2024-01-15 10:00:00" --end-time "2024-01-15 11:00:00"
```

##### 使用 CloudWatch 查看日志

```bash
# 获取日志组名称
LOG_GROUP="/aws/bedrock-agentcore/runtime/agentcore-strands-demo"

# 使用 AWS CLI 查看日志
aws logs tail $LOG_GROUP --follow --region us-west-2

# 查询特定日志
aws logs filter-log-events \
  --log-group-name $LOG_GROUP \
  --filter-pattern "ERROR" \
  --region us-west-2
```

##### 查看性能指标

```bash
# 查看代理指标
agentcore metrics

# 查看特定指标
agentcore metrics --metric-name Invocations --start-time "1 hour ago"
```

在 AWS 控制台中查看：
1. 打开 CloudWatch 控制台
2. 选择"指标" → "所有指标"
3. 选择"BedrockAgentCore"命名空间
4. 查看以下指标：
   - Invocations（调用次数）
   - Duration（执行时间）
   - Errors（错误数）
   - Throttles（限流次数）

#### 更新部署

修改代码后重新部署：

```bash
# 方式 1：使用部署脚本
./deploy.sh

# 方式 2：直接部署
agentcore deploy

# 部署完成后测试
agentcore invoke '{"prompt": "测试更新后的功能"}'
```

**注意**：
- 更新部署会创建新版本
- 旧版本会自动停用
- 部署过程中可能有短暂的服务中断（通常 < 1 分钟）

#### 管理部署

##### 列出所有部署

```bash
# 列出当前账户的所有代理
agentcore list

# 列出特定区域的代理
agentcore list --region us-west-2
```

##### 删除部署

```bash
# 删除代理（会提示确认）
agentcore delete

# 强制删除（不提示确认）
agentcore delete --force

# 删除特定代理
agentcore delete --name agentcore-strands-demo
```

**警告**：删除部署会：
- 删除 AgentCore Runtime 资源
- 删除 IAM 执行角色
- 删除 CloudWatch 日志（根据保留策略）
- **不会**删除 Memory、Gateway 等 AgentCore 服务资源

##### 回滚部署

```bash
# 查看部署历史
agentcore history

# 回滚到上一个版本
agentcore rollback

# 回滚到特定版本
agentcore rollback --version v2
```

#### 环境变量管理

##### 设置环境变量

```bash
# 在部署时设置环境变量
agentcore deploy --env MEMORY_ID=your_memory_id --env LOG_LEVEL=DEBUG

# 更新现有部署的环境变量
agentcore update-env --env MEMORY_ID=new_memory_id
```

##### 从文件加载环境变量

创建 `.env` 文件：

```bash
MEMORY_ID=your_memory_id
AWS_REGION=us-west-2
LOG_LEVEL=INFO
```

部署时加载：

```bash
agentcore deploy --env-file .env
```

#### 故障排除

##### 部署失败

**问题**：`agentcore deploy` 失败

**解决方案**：

1. 检查 AWS 凭证：
```bash
aws sts get-caller-identity
```

2. 检查 IAM 权限：
```bash
# 验证是否有 bedrock-agentcore 权限
aws iam get-user-policy --user-name your-user --policy-name AgentCorePolicy
```

3. 检查日志：
```bash
agentcore logs --tail 50
```

4. 验证配置文件：
```bash
cat .agentcore/config.yaml
```

##### 调用失败

**问题**：`agentcore invoke` 返回错误

**解决方案**：

1. 检查代理状态：
```bash
agentcore describe
# 确保 Status 为 ACTIVE
```

2. 检查会话 ID：
```bash
# 使用新的会话 ID
agentcore invoke '{"prompt": "测试"}' --session-id new-session-$(date +%s)
```

3. 查看详细错误：
```bash
agentcore invoke '{"prompt": "测试"}' --debug
```

##### 性能问题

**问题**：响应时间过长

**解决方案**：

1. 检查冷启动：
```bash
# 第一次调用可能需要 10-15 秒（冷启动）
# 后续调用应该在 2-5 秒内完成
```

2. 增加资源配置：
```yaml
# 编辑 .agentcore/config.yaml
resources:
  memory: 4096  # 增加内存
  timeout: 900
```

3. 启用预热：
```bash
# 定期调用以保持实例活跃
agentcore invoke '{"prompt": "ping"}' --session-id warmup
```

#### IAM 权限配置（云端部署）

云端部署需要两组 IAM 权限：

##### 1. 部署用户权限

用于执行 `agentcore deploy` 的用户需要以下权限：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AgentCoreDeployment",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:CreateAgent",
        "bedrock-agentcore:UpdateAgent",
        "bedrock-agentcore:DeleteAgent",
        "bedrock-agentcore:GetAgent",
        "bedrock-agentcore:ListAgents"
      ],
      "Resource": "*"
    },
    {
      "Sid": "IAMRoleManagement",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole",
        "iam:AttachRolePolicy",
        "iam:GetRole",
        "iam:PassRole",
        "iam:PutRolePolicy"
      ],
      "Resource": "arn:aws:iam::*:role/AgentCore*"
    },
    {
      "Sid": "S3ForCodePackage",
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket",
        "s3:PutObject",
        "s3:GetObject"
      ],
      "Resource": "arn:aws:s3:::agentcore-*"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:DescribeLogGroups"
      ],
      "Resource": "*"
    }
  ]
}
```

**应用方法**：
1. 登录 AWS 控制台
2. 进入 IAM → 用户 → 选择您的用户
3. 添加权限 → 创建内联策略
4. 粘贴上述 JSON
5. 命名为 `AgentCoreDeploymentPolicy`

##### 2. 代理执行角色权限

AgentCore Runtime 中运行的代理需要以下权限（自动创建）：

项目提供了完整的 IAM 策略文件：`iam_policy_cloud_deployment.json`

```bash
# 查看策略文件
cat iam_policy_cloud_deployment.json
```

这个策略包含：
- Bedrock 模型调用权限
- AgentCore Memory 访问权限
- AgentCore Gateway 访问权限
- AgentCore Code Interpreter 访问权限
- AgentCore Browser 访问权限
- CloudWatch 日志写入权限

**注意**：执行角色通常由 `agentcore deploy` 自动创建，无需手动配置。

#### 部署配置文件

项目提供了部署配置模板：`deployment_config.json`

```bash
# 查看配置模板
cat deployment_config.json
```

您可以根据需要自定义：
- 代理名称和描述
- Python 版本和入口点
- 环境变量
- 资源配置（内存、超时）
- 权限和服务访问
- 自动扩展配置
- 监控和日志配置

#### 验证部署

部署完成后，使用测试脚本验证所有功能是否正常工作：

##### 使用部署测试脚本（推荐）

项目提供了专门的部署测试脚本 `test_deployment.py`，用于全面验证云端部署：

```bash
# 运行所有测试
python test_deployment.py

# 运行所有测试并显示日志
python test_deployment.py --logs

# 只运行特定测试
python test_deployment.py --test basic      # 基本调用
python test_deployment.py --test memory     # Memory 服务
python test_deployment.py --test gateway    # Gateway 工具
python test_deployment.py --test code       # Code Interpreter
python test_deployment.py --test browser    # Browser Tool
python test_deployment.py --test error      # 错误处理

# 指定代理名称
python test_deployment.py --agent-name my-agent

# 指定会话 ID
python test_deployment.py --session-id my-test-session
```

**测试脚本会验证**：
- ✓ AgentCore CLI 是否已安装
- ✓ 代理是否已部署且状态为 ACTIVE
- ✓ 基本调用功能是否正常
- ✓ Memory 服务是否能记住对话历史
- ✓ Gateway 工具是否能正确调用（天气查询）
- ✓ Code Interpreter 是否能执行代码
- ✓ Browser Tool 是否能访问网页
- ✓ 错误处理机制是否正常工作

**测试输出示例**：

```
======================================================================
云端部署测试结果
======================================================================

【基本调用】
✓ 基本调用测试通过
  响应: 你好！我是一个由 AWS Bedrock AgentCore 提供支持的智能助手...

【Memory 服务】
✓ Memory 服务测试通过
  代理记住了: 测试用户1234567890

【Gateway 工具】
✓ Gateway 服务测试通过
  响应: 北京今天晴天，温度 20°C，湿度 87%...

【Code Interpreter】
✓ Code Interpreter 测试通过
  响应: 斐波那契数列的前 10 个数是：1, 1, 2, 3, 5, 8, 13, 21, 34, 55

【Browser Tool】
✓ Browser Tool 测试通过
  响应: 页面标题是 "Example Domain"...

【错误处理】
✓ 错误处理测试通过
  代理正确处理了错误

======================================================================
测试总结: 6/6 通过
======================================================================
```

##### 手动验证步骤

如果您想手动验证每个功能：

**1. 验证基本调用**

```bash
agentcore invoke '{"prompt": "你好，请介绍一下你自己"}' --session-id test-1
```

预期：代理应该返回自我介绍

**2. 验证 Memory 功能**

```bash
# 第一次调用：告诉代理信息
agentcore invoke '{"prompt": "我的名字是张三"}' --session-id test-2

# 第二次调用：询问代理
agentcore invoke '{"prompt": "我的名字是什么？"}' --session-id test-2
```

预期：代理应该记住并回答"张三"

**3. 验证 Gateway 工具**

```bash
agentcore invoke '{"prompt": "北京今天天气怎么样？"}' --session-id test-3
```

预期：代理应该调用天气工具并返回天气信息

**4. 验证 Code Interpreter**

```bash
agentcore invoke '{"prompt": "请用 Python 计算斐波那契数列的前 10 个数"}' --session-id test-4
```

预期：代理应该执行代码并返回结果

**5. 验证 Browser Tool**

```bash
agentcore invoke '{"prompt": "请访问 https://example.com 并告诉我页面标题"}' --session-id test-5
```

预期：代理应该访问网页并返回标题

**6. 查看日志验证**

```bash
# 查看最新日志
agentcore logs --tail 50

# 持续监控日志
agentcore logs --follow
```

预期：日志中应该显示所有服务调用的详细信息

##### 验证检查清单

使用以下检查清单确保部署完全正常：

- [ ] AgentCore CLI 已安装且可用
- [ ] 代理状态为 ACTIVE
- [ ] 基本调用返回正常响应
- [ ] Memory 能够跨调用保持对话历史
- [ ] Gateway 工具能够正确调用外部 API
- [ ] Code Interpreter 能够执行 Python 代码
- [ ] Browser Tool 能够访问网页
- [ ] 错误处理机制正常工作
- [ ] CloudWatch 日志正常记录
- [ ] 所有环境变量正确配置

##### 常见验证问题

**问题 1：测试脚本报告"未找到已部署的代理"**

解决方案：
```bash
# 检查部署状态
agentcore describe

# 如果未部署，运行部署
./deploy.sh
```

**问题 2：Memory 测试失败**

解决方案：
```bash
# 检查 MEMORY_ID 是否配置
echo $MEMORY_ID

# 如果未配置，创建 Memory 资源
python setup_memory.py
export MEMORY_ID=your_memory_id

# 重新部署
agentcore deploy
```

**问题 3：Gateway 测试失败**

解决方案：
```bash
# 检查 Gateway 配置
cat gateway_config.json

# 如果不存在，创建 Gateway
python setup_gateway.py

# 重新部署
agentcore deploy
```

**问题 4：测试超时**

解决方案：
```bash
# 增加超时时间
python test_deployment.py --test basic  # 单个测试更快

# 检查网络连接
ping bedrock-agentcore.us-west-2.amazonaws.com

# 查看日志了解详情
agentcore logs --tail 100
```

#### 成本估算

云端部署的成本包括：

1. **AgentCore Runtime**：
   - 按调用次数计费
   - 按执行时间计费（GB-秒）
   - 免费套餐：每月 100 万次调用

2. **Bedrock 模型调用**：
   - 按输入/输出 token 计费
   - Claude Sonnet 4.5：约 $3/百万输入 token，$15/百万输出 token

3. **AgentCore 服务**：
   - Memory：按存储和查询计费
   - Gateway：按调用次数计费
   - Code Interpreter：按执行时间计费
   - Browser：按会话时间计费

4. **其他 AWS 服务**：
   - CloudWatch 日志：按存储和查询计费
   - S3：按存储计费（代码包）

**估算示例**（每月 10,000 次调用）：
- Runtime：~$5
- Bedrock：~$20-50（取决于对话长度）
- AgentCore 服务：~$10-30
- 其他：~$5
- **总计：~$40-90/月**

#### 最佳实践

1. **使用会话 ID**：
   - 为每个用户使用唯一的会话 ID
   - 保持会话 ID 一致以维护对话上下文

2. **监控和告警**：
   - 设置 CloudWatch 告警监控错误率
   - 监控响应时间和成本

3. **版本管理**：
   - 使用 Git 标签标记每次部署
   - 保留部署历史以便回滚

4. **环境隔离**：
   - 使用不同的 AWS 账户或区域隔离开发/生产环境
   - 使用不同的代理名称区分环境

5. **安全性**：
   - 定期审查 IAM 权限
   - 启用 CloudTrail 审计日志
   - 使用 VPC 端点保护网络流量（可选）

6. **成本优化**：
   - 设置合理的超时时间
   - 使用缓存减少重复调用
   - 监控和优化 token 使用

## 项目结构

```
.
├── .venv/                      # 虚拟环境目录（不提交到 Git）
├── agent.py                    # 主代理实现 ✓
├── auth_utils.py               # 认证工具 ✓
├── error_handlers.py           # 错误处理器 ✓
├── setup_memory.py             # Memory 资源创建脚本 ✓
├── setup_gateway.py            # Gateway 资源创建脚本 ✓
├── test_gateway_integration.py # Gateway 集成测试脚本 ✓
├── weather_mcp_server.py       # 天气查询 MCP 服务器（Demo）✓
├── test_weather_mcp.py         # 天气 MCP 服务器测试脚本 ✓
├── README_WEATHER_MCP.md       # 天气 MCP 服务器说明文档 ✓
├── run_local.py                # 本地运行和测试脚本 ✓
├── test_deployment.py          # 云端部署测试脚本 ✓
├── deploy.sh                   # 自动化部署脚本 ✓
├── deployment_config.json      # 部署配置模板 ✓
├── iam_policy_cloud_deployment.json  # IAM 策略文件 ✓
├── requirements.txt            # Python 依赖 ✓
├── gateway_config.json         # Gateway 配置（自动生成）
├── .env.example                # 环境变量配置示例
├── .gitignore                  # Git 忽略文件配置 ✓
├── docs/                       # 组件使用说明文档 ✓
│   ├── runtime.md              ✓
│   ├── memory.md               ✓
│   ├── gateway.md              ✓
│   ├── code_interpreter.md     ✓
│   ├── browser.md              ✓
│   ├── identity.md             ✓
│   ├── error_handling.md       ✓
│   └── deployment.md           ✓ (云端部署详细指南)
└── tests/                      # 测试文件
    ├── test_agent_structure.py ✓
    ├── test_memory_integration.py ✓
    ├── test_authentication.py  ✓
    ├── test_authentication_property.py ✓
    ├── test_error_handling.py  ✓
    ├── test_error_handling_property.py ✓
    ├── test_gateway_property.py ✓
    ├── test_code_interpreter_property.py ✓
    └── test_browser_property.py ✓
```

## 功能演示

### 1. 对话记忆

代理会记住之前的对话内容：

```
用户：我的名字是张三
代理：你好，张三！很高兴认识你。

用户：我的名字是什么？
代理：你的名字是张三。
```

### 2. 天气查询（通过 Gateway）

本项目包含一个天气查询 MCP 服务器作为演示。详细说明请参考 [README_WEATHER_MCP.md](README_WEATHER_MCP.md)。

测试天气 MCP 服务器：
```bash
# 自动测试
python test_weather_mcp.py

# 交互式测试
python test_weather_mcp.py --interactive
```

示例对话：
```
用户：北京今天天气怎么样？
代理：[调用 get_weather("北京")]
代理：北京今天晴天，温度 20°C，湿度 87%，风速 9 km/h。
```

### 3. 代码执行（Code Interpreter）

```
用户：计算斐波那契数列的前 10 个数
代理：[执行 Python 代码]
代理：斐波那契数列的前 10 个数是：1, 1, 2, 3, 5, 8, 13, 21, 34, 55
```

### 4. 网页访问（Browser Tool）

```
用户：访问 https://example.com 并告诉我页面标题
代理：[使用 Browser Tool 访问网页]
代理：页面标题是 "Example Domain"
```

## 组件说明

详细的组件使用说明请参考 `docs/` 目录：

- [Runtime 使用说明](docs/runtime.md)
- [Memory 使用说明](docs/memory.md)
- [Gateway 使用说明](docs/gateway.md)
- [Code Interpreter 使用说明](docs/code_interpreter.md)
- [Browser Tool 使用说明](docs/browser.md)
- [Identity 认证说明](docs/identity.md) ✓
- [错误处理机制](docs/error_handling.md) ✓
- [云端部署指南](docs/deployment.md) ✓

## 认证和安全

### 凭证验证工具

项目提供了 `auth_utils.py` 工具用于凭证验证和管理：

```bash
# 运行认证工具测试
python auth_utils.py
```

这将验证：
- AWS 凭证是否有效
- IAM 权限是否满足要求
- Gateway 配置和令牌状态

### 错误处理

项目实现了全面的错误处理机制，涵盖所有 AgentCore 服务：

- ✓ 认证错误处理
- ✓ 服务调用错误处理
- ✓ 代码执行错误处理
- ✓ 网页访问错误处理
- ✓ Memory 服务错误处理
- ✓ Gateway 连接错误处理

详细的错误处理说明请参考 [错误处理机制](docs/error_handling.md)。

### 安全最佳实践

- ✅ 不要在代码中硬编码凭证
- ✅ 不要将凭证提交到版本控制系统
- ✅ 使用 AWS CLI 配置或环境变量
- ✅ 定期轮换访问密钥
- ✅ 使用最小权限原则配置 IAM 策略
- ✅ 在生产环境使用 IAM 角色而非长期凭证

详细的认证配置和安全指南请参考 [Identity 认证说明](docs/identity.md)。

## 常见问题

### Q: 本地运行时提示 "NoCredentialsError"

A: 请确保已配置 AWS 凭证：
```bash
aws configure
```

### Q: 调用 AgentCore 服务时提示权限错误

A: 请检查 IAM 权限，确保包含所有必需的 `bedrock-agentcore:*` 权限。

### Q: Memory 功能不工作

A: 请确保已设置 `MEMORY_ID` 环境变量：
```bash
export MEMORY_ID=your_memory_id
```

### Q: Gateway 连接失败

A: 请检查：
1. Gateway 是否已创建（运行 `python setup_gateway.py`）
2. gateway_config.json 文件是否存在
3. OAuth 令牌是否有效（可能需要重新生成）
4. MCP 服务器目标是否已添加
5. 网络连接是否正常

可以运行测试脚本诊断问题：
```bash
python test_gateway_integration.py
```

### Q: Code Interpreter 执行超时

A: Code Interpreter 会话默认超时 15 分钟，请确保代码能在此时间内完成。

### Q: Browser Tool 无法访问某些网站

A: 某些网站可能有反爬虫机制，请尝试其他网站或调整访问策略。

## 故障排除

### 1. 检查 AWS 凭证

```bash
aws sts get-caller-identity
```

### 2. 检查 AgentCore 服务状态

```bash
# 列出 Memory 资源
aws bedrock-agentcore list-memories --region us-west-2

# 列出 Gateway 资源
aws bedrock-agentcore list-gateways --region us-west-2
```

### 3. 查看详细日志

在代码中启用详细日志：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 4. 测试单个组件

使用测试脚本单独测试每个组件：

```bash
# 测试 Memory
python -c "from bedrock_agentcore.memory import MemoryClient; print(MemoryClient('us-west-2').list_memories())"

# 测试 Code Interpreter
python -c "from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter; c = CodeInterpreter('us-west-2'); c.start(); print(c.invoke('executeCode', {'language': 'python', 'code': 'print(1+1)'})); c.stop()"
```

## 贡献

这是一个演示项目，欢迎提出改进建议和问题。

## 许可证

MIT License

## 相关资源

- [Strands Agent 文档](https://github.com/awslabs/strands-agents)
- [AWS Bedrock AgentCore 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [AgentCore CLI 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-cli.html)
