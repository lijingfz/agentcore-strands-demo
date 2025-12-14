#!/bin/bash

# AgentCore Strands Demo 云端部署脚本
# 此脚本用于将代理应用部署到 AWS Bedrock AgentCore Runtime

set -e  # 遇到错误立即退出

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 步骤 1: 检查前置条件
print_info "步骤 1/6: 检查前置条件..."

# 检查 Python
if ! command_exists python3; then
    print_error "Python 3 未安装。请先安装 Python 3.10 或更高版本。"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
print_info "Python 版本: $PYTHON_VERSION"

# 检查 AWS CLI
if ! command_exists aws; then
    print_error "AWS CLI 未安装。请先安装 AWS CLI。"
    print_info "安装方法: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
    exit 1
fi

AWS_CLI_VERSION=$(aws --version | cut -d' ' -f1 | cut -d'/' -f2)
print_info "AWS CLI 版本: $AWS_CLI_VERSION"

# 检查 AgentCore CLI
if ! command_exists agentcore; then
    print_error "AgentCore CLI 未安装。请先安装 AgentCore CLI。"
    print_info "安装方法: pip install bedrock-agentcore-cli"
    exit 1
fi

print_info "AgentCore CLI 已安装"

# 步骤 2: 验证 AWS 凭证
print_info "步骤 2/6: 验证 AWS 凭证..."

if ! aws sts get-caller-identity >/dev/null 2>&1; then
    print_error "AWS 凭证无效或未配置。"
    print_info "请运行: aws configure"
    exit 1
fi

AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region)
if [ -z "$AWS_REGION" ]; then
    AWS_REGION="us-west-2"
    print_warning "未配置 AWS 区域，使用默认区域: $AWS_REGION"
fi

print_info "AWS 账户 ID: $AWS_ACCOUNT_ID"
print_info "AWS 区域: $AWS_REGION"

# 步骤 3: 检查必需文件
print_info "步骤 3/6: 检查必需文件..."

if [ ! -f "agent.py" ]; then
    print_error "agent.py 文件不存在。"
    exit 1
fi

if [ ! -f "requirements.txt" ]; then
    print_error "requirements.txt 文件不存在。"
    exit 1
fi

print_info "所有必需文件已就绪"

# 步骤 4: 检查 AgentCore 资源
print_info "步骤 4/6: 检查 AgentCore 资源..."

# 检查 Memory 资源
if [ -z "$MEMORY_ID" ]; then
    print_warning "MEMORY_ID 环境变量未设置。"
    print_info "如果需要使用 Memory 功能，请先运行: python setup_memory.py"
    print_info "然后设置环境变量: export MEMORY_ID=your_memory_id"
else
    print_info "Memory ID: $MEMORY_ID"
fi

# 检查 Gateway 配置
if [ ! -f "gateway_config.json" ]; then
    print_warning "gateway_config.json 文件不存在。"
    print_info "如果需要使用 Gateway 功能，请先运行: python setup_gateway.py"
else
    print_info "Gateway 配置文件已找到"
fi

# 步骤 5: 配置代理
print_info "步骤 5/6: 配置代理..."

print_info "运行: agentcore configure -e agent.py"
if ! agentcore configure -e agent.py; then
    print_error "代理配置失败。"
    exit 1
fi

print_info "代理配置成功"

# 步骤 6: 部署到 AgentCore Runtime
print_info "步骤 6/6: 部署到 AgentCore Runtime..."

print_info "运行: agentcore deploy"
if ! agentcore deploy; then
    print_error "部署失败。"
    print_info "请检查错误信息并重试。"
    exit 1
fi

print_info "部署成功！"

# 显示后续步骤
echo ""
print_info "=========================================="
print_info "部署完成！后续步骤："
print_info "=========================================="
echo ""
print_info "1. 测试云端代理："
echo "   agentcore invoke '{\"prompt\": \"你好，请介绍一下你自己\"}' --session-id test-session"
echo ""
print_info "2. 查看日志："
echo "   agentcore logs --tail"
echo ""
print_info "3. 查看代理信息："
echo "   agentcore describe"
echo ""
print_info "4. 更新部署（修改代码后）："
echo "   agentcore deploy"
echo ""
print_info "5. 删除部署："
echo "   agentcore delete"
echo ""
print_info "=========================================="
