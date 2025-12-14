# Technology Stack

## Core Frameworks

- **Strands Agent Framework**: 主要的 agent 开发框架
- **AWS Bedrock AgentCore**: 云端 agent 平台和服务
- **Python 3.10+**: 主要编程语言

## Key Libraries

- `strands-agents`: Agent 框架核心
- `bedrock-agentcore`: AgentCore SDK
- `bedrock-agentcore-starter-toolkit`: AgentCore 工具包
- `strands-agents-tools`: AgentCore 集成工具（Code Interpreter, Browser）
- `boto3/botocore`: AWS SDK
- `playwright`: 浏览器自动化
- `mcp`: Model Context Protocol（Gateway 通信）
- `hypothesis`: 属性测试框架
- `pytest`: 测试框架

## AWS Services

- **Bedrock**: Claude 模型调用
- **AgentCore Runtime**: 云端代理托管
- **AgentCore Memory**: 对话历史和知识存储
- **AgentCore Gateway**: MCP 服务器集成
- **AgentCore Code Interpreter**: 代码执行沙箱
- **AgentCore Browser**: 托管浏览器服务
- **Cognito**: OAuth 认证（用于 Gateway）
- **IAM**: 权限管理
- **CloudWatch**: 日志和监控

## Common Commands

### Environment Setup
```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
source .venv/bin/activate  # macOS/Linux
.venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt

# 安装浏览器（用于 Browser Tool）
playwright install chromium
```

### Local Development
```bash
# 配置 AWS 凭证
aws configure

# 创建 Memory 资源
python setup_memory.py

# 创建 Gateway 资源
python setup_gateway.py

# 本地运行（交互式）
python agent.py

# 本地运行（HTTP 服务器模式）
RUN_SERVER=true python agent.py

# 运行测试脚本
python run_local.py
python run_local.py --interactive
```

### Testing
```bash
# 运行所有测试
pytest

# 运行特定测试
pytest test_agent_structure.py
pytest test_authentication.py
pytest test_memory_integration.py

# 运行属性测试
pytest test_authentication_property.py
pytest test_error_handling_property.py
pytest test_gateway_property.py

# 运行部署测试
python test_deployment.py
python test_deployment.py --logs
```

### Cloud Deployment
```bash
# 配置代理
agentcore configure -e agent.py

# 部署到云端
agentcore deploy

# 使用部署脚本（推荐）
./deploy.sh

# 调用云端代理
agentcore invoke '{"prompt": "你好"}' --session-id test

# 查看日志
agentcore logs --tail
agentcore logs --follow

# 查看代理信息
agentcore describe

# 删除部署
agentcore delete
```

### Configuration
```bash
# 设置环境变量
export AWS_REGION=us-west-2
export MEMORY_ID=your_memory_id
export GATEWAY_CONFIG_FILE=gateway_config.json

# 验证 AWS 凭证
aws sts get-caller-identity

# 检查 AgentCore 资源
aws bedrock-agentcore list-memories --region us-west-2
aws bedrock-agentcore list-gateways --region us-west-2
```

## Build System

- 使用标准 Python 虚拟环境（venv）
- 依赖管理通过 requirements.txt
- 测试配置在 pytest.ini
- 部署配置在 deployment_config.json
- Gateway 配置在 gateway_config.json（自动生成）
