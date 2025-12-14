# AgentCore Identity 认证说明

## 概述

AgentCore Identity 服务提供安全的身份认证和访问控制功能。本文档说明如何配置和使用 Identity 服务进行认证。

## 认证方式

### 1. AWS 凭证认证

AgentCore 服务使用 AWS IAM 进行身份认证。有三种主要的凭证配置方式：

#### 方式 1：AWS CLI 配置（推荐用于本地开发）

```bash
# 安装 AWS CLI
# macOS: brew install awscli
# Linux: pip install awscli
# Windows: 下载安装程序

# 配置凭证
aws configure

# 输入以下信息：
# AWS Access Key ID: 您的访问密钥 ID
# AWS Secret Access Key: 您的秘密访问密钥
# Default region name: us-west-2
# Default output format: json

# 验证配置
aws sts get-caller-identity
```

凭证将保存在 `~/.aws/credentials` 文件中：

```ini
[default]
aws_access_key_id = YOUR_ACCESS_KEY_ID
aws_secret_access_key = YOUR_SECRET_ACCESS_KEY
```

#### 方式 2：环境变量（推荐用于 CI/CD）

```bash
# 设置凭证环境变量
export AWS_ACCESS_KEY_ID=your_access_key_id
export AWS_SECRET_ACCESS_KEY=your_secret_access_key
export AWS_REGION=us-west-2

# 验证凭证
aws sts get-caller-identity
```

在 Python 代码中，boto3 会自动读取这些环境变量。

#### 方式 3：IAM 角色（推荐用于生产环境）

在 AWS 环境中运行（如 EC2、ECS、Lambda）时，使用 IAM 角色：

```python
# 无需配置凭证，SDK 会自动使用实例角色
import boto3

# 客户端会自动使用实例角色凭证
client = boto3.client('bedrock-runtime', region_name='us-west-2')
```

### 2. Gateway OAuth 认证

Gateway 使用 OAuth 2.0 进行认证，通过 AWS Cognito 实现。

#### 创建 OAuth 配置

```python
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

# 初始化客户端
client = GatewayClient(region_name='us-west-2')

# 创建 OAuth 认证配置
cognito_response = client.create_oauth_authorizer_with_cognito(
    gateway_name="MyGateway"
)

# 提取客户端信息
client_info = cognito_response['client_info']
user_pool_id = client_info['user_pool_id']
client_id = client_info['client_id']
client_secret = client_info['client_secret']
```

#### 获取访问令牌

```python
# 使用客户端凭证获取访问令牌
access_token = client.get_access_token_for_cognito(client_info)

# 使用令牌调用 Gateway
headers = {
    "Authorization": f"Bearer {access_token}"
}
```

#### 令牌刷新

OAuth 访问令牌通常在 1 小时后过期。使用 `auth_utils` 模块自动刷新：

```python
from auth_utils import refresh_gateway_token, is_token_expired

# 检查令牌是否过期
if is_token_expired(gateway_config):
    # 刷新令牌
    new_token = refresh_gateway_token(gateway_config)
    
    if new_token:
        gateway_config['access_token'] = new_token
        # 保存更新后的配置
        save_config(gateway_config)
```

## IAM 权限配置

### 最小权限策略

以下是运行 AgentCore Demo 所需的最小 IAM 权限：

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
      "Sid": "AgentCoreMemory",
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
      "Sid": "AgentCoreGateway",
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
      "Sid": "AgentCoreCodeInterpreter",
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:StartCodeInterpreterSession",
        "bedrock-agentcore:InvokeCodeInterpreter",
        "bedrock-agentcore:StopCodeInterpreterSession"
      ],
      "Resource": "*"
    },
    {
      "Sid": "AgentCoreBrowser",
      "Effect": "Allow",
      "Action": [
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

### 应用 IAM 策略

#### 方式 1：通过 AWS 控制台

1. 登录 AWS 控制台
2. 进入 IAM 服务
3. 选择"用户"或"角色"
4. 点击您的用户/角色
5. 点击"添加权限" → "创建内联策略"
6. 选择 JSON 标签
7. 粘贴上述策略
8. 点击"审核策略"
9. 输入策略名称（如 `AgentCoreAccess`）
10. 点击"创建策略"

#### 方式 2：通过 AWS CLI

```bash
# 创建策略文件
cat > agentcore-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    // ... 上述策略内容
  ]
}
EOF

# 创建策略
aws iam create-policy \
  --policy-name AgentCoreAccess \
  --policy-document file://agentcore-policy.json

# 附加策略到用户
aws iam attach-user-policy \
  --user-name YOUR_USERNAME \
  --policy-arn arn:aws:iam::YOUR_ACCOUNT_ID:policy/AgentCoreAccess
```

## 凭证验证

### 使用 auth_utils 模块

项目提供了 `auth_utils.py` 模块用于凭证验证和管理：

```python
from auth_utils import validate_aws_credentials, check_iam_permissions

# 验证 AWS 凭证
is_valid, message = validate_aws_credentials()
if is_valid:
    print(f"✓ 凭证有效: {message}")
else:
    print(f"✗ 凭证无效: {message}")

# 检查 IAM 权限
all_valid, permissions = check_iam_permissions()
for service, has_perm in permissions.items():
    status = '✓' if has_perm else '✗'
    print(f"{status} {service}")
```

### 命令行验证

```bash
# 运行认证工具测试
python auth_utils.py

# 输出示例：
# ============================================================
# 认证工具测试
# ============================================================
# 
# 1. 验证 AWS 凭证...
#    结果: ✓ 通过
#    消息: 凭证有效 - 账户: 123456789012, 用户: AIDAI...
# 
# 2. 检查 IAM 权限...
#    ✓ bedrock
#    ✓ memory
#    ✓ gateway
#    ✓ code_interpreter
#    ✓ browser
```

## 错误处理

### 常见认证错误

#### 1. NoCredentialsError

**错误消息**：
```
botocore.exceptions.NoCredentialsError: Unable to locate credentials
```

**原因**：未配置 AWS 凭证

**解决方法**：
```bash
# 方式 1：配置 AWS CLI
aws configure

# 方式 2：设置环境变量
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
```

#### 2. ExpiredToken

**错误消息**：
```
ClientError: An error occurred (ExpiredToken) when calling the operation: The security token included in the request is expired
```

**原因**：临时凭证已过期

**解决方法**：
```bash
# 刷新临时凭证
# 如果使用 AWS SSO：
aws sso login

# 如果使用 STS：
# 重新获取临时凭证
```

#### 3. InvalidClientTokenId

**错误消息**：
```
ClientError: An error occurred (InvalidClientTokenId) when calling the operation: The security token included in the request is invalid
```

**原因**：访问密钥 ID 无效

**解决方法**：
```bash
# 检查并重新配置凭证
aws configure
```

#### 4. AccessDeniedException

**错误消息**：
```
ClientError: An error occurred (AccessDeniedException) when calling the operation: User is not authorized to perform: bedrock-agentcore:CreateMemory
```

**原因**：IAM 权限不足

**解决方法**：
1. 检查 IAM 策略是否包含必需的权限
2. 参考上述"最小权限策略"添加缺失的权限
3. 等待几分钟让权限更改生效

### 使用 handle_auth_error

项目提供了统一的错误处理函数：

```python
from auth_utils import handle_auth_error
from botocore.exceptions import ClientError

try:
    # 调用 AWS API
    memory_client.create_event(...)
except Exception as e:
    # 获取用户友好的错误消息
    error_msg = handle_auth_error(e, "创建 Memory 事件")
    print(error_msg)
    
    # 输出示例：
    # 创建 Memory 事件: 权限不足。
    # 错误详情: User is not authorized to perform: bedrock-agentcore:CreateEvent
    # 解决方法：
    # 1. 检查 IAM 策略是否包含必需的权限
    # 2. 参考 README.md 中的 IAM 策略示例
```

## 安全最佳实践

### 1. 凭证管理

- ✅ **不要**在代码中硬编码凭证
- ✅ **不要**将凭证提交到版本控制系统
- ✅ 使用 `.gitignore` 排除凭证文件
- ✅ 使用环境变量或 AWS CLI 配置
- ✅ 定期轮换访问密钥（建议每 90 天）

### 2. 权限管理

- ✅ 遵循最小权限原则
- ✅ 只授予必需的权限
- ✅ 使用资源级权限限制访问范围
- ✅ 定期审查和更新 IAM 策略

### 3. 生产环境

- ✅ 使用 IAM 角色而非长期凭证
- ✅ 启用 CloudTrail 记录 API 调用
- ✅ 使用 AWS Secrets Manager 管理敏感信息
- ✅ 启用 MFA（多因素认证）

### 4. 令牌管理

- ✅ 定期刷新 OAuth 令牌
- ✅ 安全存储令牌（不要记录到日志）
- ✅ 使用 HTTPS 传输令牌
- ✅ 实现令牌过期检测和自动刷新

## 代码示例

### 完整的认证流程

```python
#!/usr/bin/env python3
"""
完整的认证流程示例
"""

import os
import sys
from auth_utils import (
    validate_aws_credentials,
    check_iam_permissions,
    load_gateway_config_with_refresh,
    handle_auth_error
)
from bedrock_agentcore.memory import MemoryClient
from botocore.exceptions import ClientError

def main():
    # 1. 验证 AWS 凭证
    print("1. 验证 AWS 凭证...")
    is_valid, message = validate_aws_credentials()
    
    if not is_valid:
        print(f"✗ {message}")
        sys.exit(1)
    
    print(f"✓ {message}")
    
    # 2. 检查 IAM 权限
    print("\n2. 检查 IAM 权限...")
    all_valid, permissions = check_iam_permissions()
    
    for service, has_perm in permissions.items():
        status = '✓' if has_perm else '✗'
        print(f"   {status} {service}")
    
    # 3. 初始化 Memory 客户端（带错误处理）
    print("\n3. 初始化 Memory 客户端...")
    try:
        memory_client = MemoryClient(region_name='us-west-2')
        print("✓ Memory 客户端初始化成功")
    except Exception as e:
        error_msg = handle_auth_error(e, "初始化 Memory 客户端")
        print(f"✗ {error_msg}")
        sys.exit(1)
    
    # 4. 加载 Gateway 配置（带自动令牌刷新）
    print("\n4. 加载 Gateway 配置...")
    gateway_config = load_gateway_config_with_refresh()
    
    if gateway_config:
        print(f"✓ Gateway 配置加载成功")
        print(f"   Gateway: {gateway_config['gateway_name']}")
    else:
        print("✗ Gateway 配置加载失败")
        print("   提示: 运行 'python setup_gateway.py' 创建 Gateway")
    
    print("\n✓ 认证流程完成")

if __name__ == "__main__":
    main()
```

### 在 Agent 中集成认证

```python
from auth_utils import validate_aws_credentials, handle_auth_error
from botocore.exceptions import NoCredentialsError, ClientError

# 启动时验证凭证
is_valid, message = validate_aws_credentials()
if not is_valid:
    logger.error(f"凭证验证失败: {message}")
    sys.exit(1)

# 初始化服务时处理认证错误
try:
    memory_client = MemoryClient(region_name='us-west-2')
except NoCredentialsError as e:
    error_msg = handle_auth_error(e, "初始化 Memory")
    logger.error(error_msg)
    memory_client = None
except ClientError as e:
    error_msg = handle_auth_error(e, "初始化 Memory")
    logger.error(error_msg)
    memory_client = None
```

## 故障排除

### 问题：凭证验证失败

**症状**：
```
NoCredentialsError: Unable to locate credentials
```

**诊断步骤**：
```bash
# 1. 检查环境变量
echo $AWS_ACCESS_KEY_ID
echo $AWS_SECRET_ACCESS_KEY

# 2. 检查 AWS 配置文件
cat ~/.aws/credentials

# 3. 测试凭证
aws sts get-caller-identity
```

### 问题：权限不足

**症状**：
```
AccessDeniedException: User is not authorized to perform: bedrock-agentcore:CreateMemory
```

**诊断步骤**：
```bash
# 1. 检查当前用户
aws sts get-caller-identity

# 2. 列出用户策略
aws iam list-attached-user-policies --user-name YOUR_USERNAME

# 3. 查看策略内容
aws iam get-policy-version \
  --policy-arn POLICY_ARN \
  --version-id v1
```

### 问题：Gateway 令牌过期

**症状**：
```
401 Unauthorized
```

**解决方法**：
```python
from auth_utils import refresh_gateway_token

# 刷新令牌
config = load_gateway_config()
new_token = refresh_gateway_token(config)

if new_token:
    config['access_token'] = new_token
    save_config(config)
```

## 相关资源

- [AWS IAM 文档](https://docs.aws.amazon.com/iam/)
- [AWS Cognito 文档](https://docs.aws.amazon.com/cognito/)
- [Boto3 凭证配置](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html)
- [AgentCore 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
