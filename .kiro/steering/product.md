# Product Overview

AgentCore Strands Demo - 一个演示性的 Agentic 应用，展示如何使用 Strands Agent 框架开发智能代理，并通过 AWS Bedrock AgentCore 平台部署和运行。

## Core Capabilities

- **Conversational AI**: 使用 Claude Sonnet 4.5 模型进行自然对话
- **Memory**: 短期和长期记忆能力，存储对话历史和知识
- **Gateway**: 通过 MCP 协议将外部 API 转换为代理工具
- **Code Interpreter**: 在隔离沙箱中执行 Python 代码
- **Browser Tool**: 与网页进行交互
- **Identity**: 身份认证和访问控制（通过 Cognito）

## Deployment Modes

- **本地开发**: 代理逻辑在本地运行，通过 boto3 调用云端 AgentCore 服务（快速迭代、方便调试）
- **云端部署**: 代理逻辑在 AgentCore Runtime 托管容器中运行（生产级、自动扩展）

## Key Features

- 对话记忆管理（跨会话保持上下文）
- 天气查询演示（通过 Gateway 和 MCP 服务器）
- 代码执行能力（斐波那契数列等计算任务）
- 网页访问和内容提取
- 全面的错误处理机制
- 属性测试覆盖（使用 Hypothesis）
