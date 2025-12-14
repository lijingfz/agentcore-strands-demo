# AgentCore 云端部署指南

本文档提供 AgentCore Strands Demo 应用云端部署的详细指南。

## 目录

- [部署概述](#部署概述)
- [前置要求](#前置要求)
- [部署流程](#部署流程)
- [配置说明](#配置说明)
- [IAM 权限](#iam-权限)
- [调用和测试](#调用和测试)
- [监控和日志](#监控和日志)
- [故障排除](#故障排除)
- [最佳实践](#最佳实践)

## 部署概述

### 本地开发 vs 云端部署

**关键区别**：

| 特性 | 本地开发 | 云端部署 |
|------|---------|---------|
| 代理逻辑运行位置 | 本地 Python 进程 | AgentCore Runtime 托管容器 |
| AgentCore 服务位置 | AWS 云端 | AWS 云端 |
| 调用方式 | 直接运行 Python 脚本 | HTTP API / AgentCore CLI |
| 扩展性 | 单实例 | 自动扩展 |
| 监控 | 本地日志 | CloudWatch 集成 |
| 适用场景 | 开发和测试 | 生产环境 |

**重要理解**：
- 无论本地还是云端，所有 AgentCore 服务（Memory、Gateway、Code Interpreter、Browser）都运行在 AWS 云端
- 区别仅在于代理逻辑的运行位置

### 部署架构

```
用户请求
    ↓
AgentCore Runtime API Gateway
    ↓
AgentCore Runtime (托管容器)
    ├── 代理逻辑 (agent.py)
    ├── Strands Agent 框架
    └── IAM 执行角色
    ↓
AWS API 调用
    ├── Bedrock (LLM 模型)
    ├── AgentCore Memory
    ├── AgentCore Gateway
    ├── AgentCore Code Interpreter
    └── AgentCore Browser
```

## 前置要求

### 1. 软件要求

- **Python 3.10+**
- **AWS CLI 2.x**
- **AgentCore CLI**

安装 AgentCore CLI：

```bash
pip install bedrock-agentcore-cli

# 验证安装
agentcore --version
```

### 2. AWS 账户配置

```bash
# 配置 AWS CLI
aws configure

# 输入：
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region name: us-west-2
# - Default output format: json

# 验证配置
aws sts get-caller-identity
```

### 3. IAM 权限

确保您的 AWS 用户具有以下权限：
- AgentCore 部署权限
- IAM 角色创建和管理权限
- S3 访问权限（用于代码包上传）
- CloudWatch 日志权限

详细的 IAM 策略请参考 [IAM 权限](#iam-权限) 部分。

### 4. AgentCore 资源

在部署前，确保已创建必要的 AgentCore 资源：

```bash
# 创建 Memory 资源
python setup_memory.py
export MEMORY_ID=your_memory_id

# 创建 Gateway 资源
python setup_gateway.py

# 验证资源
aws bedrock-agentcore list-memories --region us-west-2
aws bedrock-agentcore list-gateways --region us-west-2
```

## 部署流程

### 方式 1：使用自动化脚本（推荐）

项目提供了 `deploy.sh` 脚本，自动化整个部署流程：

```bash
# 运行部署脚本
./deploy.sh
```

脚本会执行以下步骤：
1. ✓ 检查 Python、AWS CLI、AgentCore CLI
2. ✓ 验证 AWS 凭证
3. ✓ 检查必需文件（agent.py、requirements.txt）
4. ✓ 检查 AgentCore 资源（Memory、Gateway）
5. ✓ 配置代理（agentcore configure）
6. ✓ 部署到云端（agentcore deploy）

### 方式 2：手动部署

#### 步骤 1：配置代理

```bash
# 配置代理入口点
agentcore configure -e agent.py

# 这会创建 .agentcore 配置目录和 config.yaml 文件
```

#### 步骤 2：自定义配置（可选）

编辑 `.agentcore/config.yaml`：

```yaml
agent_name: agentcore-strands-demo
description: AgentCore Strands Demo Application

runtime:
  python_version: "3.10"
  entry_point: agent.py
  handler: invoke

environment:
  MEMORY_ID: ${MEMORY_ID}
  AWS_REGION: us-west-2
  LOG_LEVEL: INFO

resources:
  memory: 2048        # MB
  timeout: 900        # 秒
  ephemeral_storage: 512  # MB

deployment:
  region: us-west-2
  auto_scaling:
    min_instances: 0
    max_instances: 10
```

#### 步骤 3：部署

```bash
# 基本部署
agentcore deploy

# 部署到特定区域
agentcore deploy --region us-west-2

# 部署并指定名称
agentcore deploy --name my-custom-agent

# 部署并设置环境变量
agentcore deploy --env MEMORY_ID=your_memory_id --env LOG_LEVEL=DEBUG
```

#### 步骤 4：验证部署

```bash
# 查看代理信息
agentcore describe

# 输出示例：
# Agent Name: agentcore-strands-demo
# Status: ACTIVE
# Region: us-west-2
# Endpoint: https://xxx.execute-api.us-west-2.amazonaws.com/prod
# Runtime: Python 3.10
# Memory: 2048 MB
# Timeout: 900 seconds
# Created: 2024-01-15 10:30:00
# Last Updated: 2024-01-15 10:30:00
```

## 配置说明

### 部署配置文件

项目提供了 `deployment_config.json` 配置模板：

```json
{
  "agent_name": "agentcore-strands-demo",
  "description": "AgentCore Strands Demo",
  "runtime": {
    "python_version": "3.10",
    "entry_point": "agent.py",
    "handler": "invoke"
  },
  "environment": {
    "AWS_REGION": "us-west-2",
    "MEMORY_ID": "${MEMORY_ID}",
    "LOG_LEVEL": "INFO"
  },
  "resources": {
    "memory": 2048,
    "timeout": 900,
    "ephemeral_storage": 512
  }
}
```

### 配置参数说明

#### Runtime 配置

- **python_version**: Python 运行时版本（支持 3.10, 3.11, 3.12）
- **entry_point**: 代理入口文件（agent.py）
- **handler**: 入口函数名称（invoke）

#### Environment 配置

- **AWS_REGION**: AWS 区域
- **MEMORY_ID**: AgentCore Memory 资源 ID
- **LOG_LEVEL**: 日志级别（DEBUG, INFO, WARNING, ERROR）

#### Resources 配置

- **memory**: 内存大小（MB），范围：128-10240
- **timeout**: 超时时间（秒），范围：1-900
- **ephemeral_storage**: 临时存储（MB），范围：512-10240

#### Deployment 配置

- **region**: 部署区域
- **auto_scaling**: 自动扩展配置
  - **min_instances**: 最小实例数（0 表示按需启动）
  - **max_instances**: 最大实例数

### 环境变量管理

#### 在部署时设置

```bash
# 单个环境变量
agentcore deploy --env MEMORY_ID=your_memory_id

# 多个环境变量
agentcore deploy --env MEMORY_ID=your_memory_id --env LOG_LEVEL=DEBUG

# 从文件加载
agentcore deploy --env-file .env
```

#### 更新现有部署的环境变量

```bash
# 更新环境变量
agentcore update-env --env MEMORY_ID=new_memory_id

# 删除环境变量
agentcore update-env --unset MEMORY_ID
```

## IAM 权限

### 1. 部署用户权限

执行 `agentcore deploy` 的用户需要以下权限：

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

### 2. 代理执行角色权限

AgentCore Runtime 中运行的代理需要以下权限（通常自动创建）：

项目提供了完整的策略文件：`iam_policy_cloud_deployment.json`

主要权限包括：
- Bedrock 模型调用
- AgentCore Memory 访问
- AgentCore Gateway 访问
- AgentCore Code Interpreter 访问
- AgentCore Browser 访问
- CloudWatch 日志写入

### 应用 IAM 策略

#### 方式 1：通过 AWS 控制台

1. 登录 AWS 控制台
2. 进入 IAM 服务
3. 选择"用户" → 选择您的用户
4. 点击"添加权限" → "创建内联策略"
5. 选择 JSON 标签
6. 粘贴策略 JSON
7. 命名策略（如 `AgentCoreDeploymentPolicy`）
8. 保存

#### 方式 2：通过 AWS CLI

```bash
# 创建策略文件
cat > deployment-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [...]
}
EOF

# 应用策略
aws iam put-user-policy \
  --user-name your-username \
  --policy-name AgentCoreDeploymentPolicy \
  --policy-document file://deployment-policy.json
```

## 调用和测试

### 使用 AgentCore CLI

```bash
# 基本调用
agentcore invoke '{"prompt": "你好，请介绍一下你自己"}'

# 指定会话 ID
agentcore invoke '{"prompt": "我的名字是张三"}' --session-id user-123

# 继续同一会话
agentcore invoke '{"prompt": "我的名字是什么？"}' --session-id user-123

# 从文件读取输入
echo '{"prompt": "测试"}' > request.json
agentcore invoke --input-file request.json

# 启用调试模式
agentcore invoke '{"prompt": "测试"}' --debug
```

### 使用 Python SDK

```python
import boto3
import json

# 创建客户端
client = boto3.client('bedrock-agentcore-runtime', region_name='us-west-2')

# 调用代理
response = client.invoke_agent(
    agentId='your-agent-id',
    sessionId='user-123',
    inputText='你好，请介绍一下你自己'
)

# 处理流式响应
for event in response['completion']:
    if 'chunk' in event:
        chunk = event['chunk']['bytes'].decode('utf-8')
        print(chunk, end='', flush=True)
```

### 使用 HTTP API

```bash
# 获取代理端点
AGENT_ENDPOINT=$(agentcore describe --query endpoint --output text)

# 获取访问令牌
ACCESS_TOKEN=$(aws sts get-session-token --query Credentials.SessionToken --output text)

# 调用代理
curl -X POST $AGENT_ENDPOINT \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{
    "prompt": "你好，请介绍一下你自己",
    "session_id": "user-123"
  }'
```

### 测试脚本

创建 `test_deployment.py` 测试云端部署：

```python
import boto3
import json
import time

def test_cloud_agent():
    """测试云端部署的代理"""
    client = boto3.client('bedrock-agentcore-runtime', region_name='us-west-2')
    
    # 测试用例
    test_cases = [
        "你好，请介绍一下你自己",
        "北京今天天气怎么样？",
        "计算 1+1",
        "访问 https://example.com"
    ]
    
    session_id = f"test-{int(time.time())}"
    
    for prompt in test_cases:
        print(f"\n测试: {prompt}")
        response = client.invoke_agent(
            agentId='your-agent-id',
            sessionId=session_id,
            inputText=prompt
        )
        
        # 处理响应
        for event in response['completion']:
            if 'chunk' in event:
                print(event['chunk']['bytes'].decode('utf-8'), end='')
        print()

if __name__ == "__main__":
    test_cloud_agent()
```

## 监控和日志

### 查看实时日志

```bash
# 查看最新日志
agentcore logs --tail

# 查看最近 100 行
agentcore logs --tail 100

# 持续监控（类似 tail -f）
agentcore logs --follow

# 查看特定时间范围
agentcore logs --start-time "2024-01-15 10:00:00" --end-time "2024-01-15 11:00:00"

# 过滤错误日志
agentcore logs --filter-pattern "ERROR"
```

### 使用 CloudWatch

```bash
# 获取日志组名称
LOG_GROUP="/aws/bedrock-agentcore/runtime/agentcore-strands-demo"

# 查看日志流
aws logs describe-log-streams \
  --log-group-name $LOG_GROUP \
  --region us-west-2

# 实时查看日志
aws logs tail $LOG_GROUP --follow --region us-west-2

# 查询特定日志
aws logs filter-log-events \
  --log-group-name $LOG_GROUP \
  --filter-pattern "ERROR" \
  --region us-west-2
```

### 查看性能指标

```bash
# 查看代理指标
agentcore metrics

# 查看特定指标
agentcore metrics --metric-name Invocations --start-time "1 hour ago"

# 查看所有可用指标
agentcore metrics --list
```

### CloudWatch 指标

在 AWS 控制台中查看：

1. 打开 CloudWatch 控制台
2. 选择"指标" → "所有指标"
3. 选择"BedrockAgentCore"命名空间

关键指标：
- **Invocations**: 调用次数
- **Duration**: 执行时间（毫秒）
- **Errors**: 错误数
- **Throttles**: 限流次数
- **ConcurrentExecutions**: 并发执行数

### 设置告警

```bash
# 创建错误率告警
aws cloudwatch put-metric-alarm \
  --alarm-name agentcore-high-error-rate \
  --alarm-description "AgentCore error rate > 5%" \
  --metric-name Errors \
  --namespace BedrockAgentCore \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --region us-west-2
```

## 故障排除

### 部署失败

#### 问题：`agentcore deploy` 失败

**可能原因**：
1. AWS 凭证无效或过期
2. IAM 权限不足
3. 配置文件错误
4. 网络连接问题

**解决方案**：

```bash
# 1. 验证 AWS 凭证
aws sts get-caller-identity

# 2. 检查 IAM 权限
aws iam get-user-policy --user-name your-user --policy-name AgentCorePolicy

# 3. 验证配置文件
cat .agentcore/config.yaml

# 4. 查看详细错误
agentcore deploy --debug

# 5. 清理并重试
rm -rf .agentcore
agentcore configure -e agent.py
agentcore deploy
```

### 调用失败

#### 问题：`agentcore invoke` 返回错误

**可能原因**：
1. 代理状态不是 ACTIVE
2. 会话 ID 冲突
3. 输入格式错误
4. 超时

**解决方案**：

```bash
# 1. 检查代理状态
agentcore describe
# 确保 Status: ACTIVE

# 2. 使用新会话 ID
agentcore invoke '{"prompt": "测试"}' --session-id new-$(date +%s)

# 3. 验证输入格式
echo '{"prompt": "测试"}' | jq .

# 4. 增加超时时间
agentcore invoke '{"prompt": "测试"}' --timeout 60

# 5. 查看详细错误
agentcore invoke '{"prompt": "测试"}' --debug
```

### 性能问题

#### 问题：响应时间过长

**可能原因**：
1. 冷启动（第一次调用）
2. 资源配置不足
3. 复杂的工具调用
4. 网络延迟

**解决方案**：

```bash
# 1. 预热实例
agentcore invoke '{"prompt": "ping"}' --session-id warmup

# 2. 增加内存配置
# 编辑 .agentcore/config.yaml
resources:
  memory: 4096  # 增加到 4GB

# 重新部署
agentcore deploy

# 3. 启用并发预留
agentcore update --provisioned-concurrency 1

# 4. 监控性能
agentcore metrics --metric-name Duration
```

### Memory 服务错误

#### 问题：Memory 功能不工作

**可能原因**：
1. MEMORY_ID 未设置
2. Memory 资源不存在
3. IAM 权限不足

**解决方案**：

```bash
# 1. 检查环境变量
agentcore describe --show-env | grep MEMORY_ID

# 2. 验证 Memory 资源
aws bedrock-agentcore get-memory --memory-id $MEMORY_ID --region us-west-2

# 3. 重新创建 Memory
python setup_memory.py

# 4. 更新环境变量
agentcore update-env --env MEMORY_ID=new_memory_id

# 5. 重新部署
agentcore deploy
```

### Gateway 连接错误

#### 问题：Gateway 工具调用失败

**可能原因**：
1. Gateway 配置文件缺失
2. OAuth 令牌过期
3. MCP 服务器不可用

**解决方案**：

```bash
# 1. 检查 Gateway 配置
cat gateway_config.json

# 2. 重新创建 Gateway
python setup_gateway.py

# 3. 测试 Gateway 连接
python test_gateway_integration.py

# 4. 重新部署
agentcore deploy
```

## 最佳实践

### 1. 版本管理

```bash
# 使用 Git 标签标记每次部署
git tag -a v1.0.0 -m "Initial deployment"
git push origin v1.0.0

# 部署时记录版本
agentcore deploy --tags version=v1.0.0,environment=production
```

### 2. 环境隔离

```bash
# 开发环境
agentcore deploy --name demo-dev --env ENVIRONMENT=development

# 生产环境
agentcore deploy --name demo-prod --env ENVIRONMENT=production
```

### 3. 监控和告警

```bash
# 设置关键指标告警
# - 错误率 > 5%
# - 响应时间 > 10 秒
# - 并发数 > 80% 最大值

# 定期检查日志
agentcore logs --filter-pattern "ERROR" --tail 100
```

### 4. 成本优化

```bash
# 1. 设置合理的超时时间
resources:
  timeout: 300  # 5 分钟足够大多数请求

# 2. 使用最小实例数为 0（按需启动）
auto_scaling:
  min_instances: 0

# 3. 监控成本
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics BlendedCost \
  --filter file://cost-filter.json
```

### 5. 安全性

```bash
# 1. 定期审查 IAM 权限
aws iam get-user-policy --user-name your-user --policy-name AgentCorePolicy

# 2. 启用 CloudTrail 审计
aws cloudtrail create-trail \
  --name agentcore-audit \
  --s3-bucket-name your-audit-bucket

# 3. 使用 VPC 端点（可选）
# 编辑 .agentcore/config.yaml
deployment:
  vpc_config:
    enabled: true
    subnet_ids:
      - subnet-xxx
      - subnet-yyy
    security_group_ids:
      - sg-xxx
```

### 6. 测试策略

```bash
# 1. 本地测试
python run_local.py --interactive

# 2. 部署到开发环境
agentcore deploy --name demo-dev

# 3. 运行集成测试
python test_deployment.py

# 4. 部署到生产环境
agentcore deploy --name demo-prod
```

## 相关资源

- [AgentCore CLI 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-cli.html)
- [AgentCore Runtime 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-runtime.html)
- [IAM 最佳实践](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [CloudWatch 监控](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/)

## 总结

本指南涵盖了 AgentCore Strands Demo 应用的完整云端部署流程，包括：

- ✓ 部署前的准备和配置
- ✓ 自动化和手动部署方法
- ✓ IAM 权限配置
- ✓ 调用和测试方法
- ✓ 监控和日志管理
- ✓ 常见问题排除
- ✓ 最佳实践建议

如有问题，请参考故障排除部分或查阅 AWS 官方文档。
