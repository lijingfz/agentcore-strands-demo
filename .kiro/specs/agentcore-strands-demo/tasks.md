# 实现计划

- [x] 1. 设置项目结构和依赖
  - 创建项目目录结构
  - 创建 Python 虚拟环境（使用 venv）以隔离运行环境
  - 创建 requirements.txt 文件，包含所有必需的依赖包
  - 创建 .gitignore 文件，排除虚拟环境目录（.venv）和其他临时文件
  - 创建 README.md 文件，包含项目概述、虚拟环境设置和快速开始指南
  - 添加虚拟环境激活和依赖安装的说明
  - _需求：1.1, 1.4_

- [x] 2. 实现基础 Strands Agent
  - 创建 agent.py 文件，实现基础代理逻辑
  - 配置 Bedrock Claude 模型 (global.anthropic.claude-sonnet-4-5-20250929-v1:0)
  - 实现基本的用户输入处理和响应生成
  - 添加 BedrockAgentCoreApp 入口点函数
  - _需求：1.1, 1.2, 1.3_

- [ ]* 2.1 编写属性测试：代理响应生成
  - **属性 1：代理响应生成**
  - **验证：需求 1.3**

- [x] 3. 集成 AgentCore Memory 服务
  - 创建 setup_memory.py 脚本，用于创建 Memory 资源
  - 实现 MemoryHook 类，处理对话历史的加载和保存
  - 在 agent.py 中集成 Memory Hook
  - 添加环境变量配置支持 (MEMORY_ID)
  - _需求：2.1, 2.2, 2.3, 2.4, 2.5_

- [ ]* 3.1 编写属性测试：Memory 往返一致性
  - **属性 2：Memory 往返一致性**
  - **验证：需求 2.2, 2.3, 2.4, 2.5**

- [x] 4. 创建天气查询 MCP 服务器
  - 创建 weather_mcp_server.py，实现简单的天气查询 MCP 服务器
  - 实现 get_weather 工具：获取指定城市的当前天气（使用模拟数据或免费 API）
  - 实现 get_forecast 工具：获取指定城市的未来天气预报
  - 使用 mcp 库创建 MCP 服务器，暴露这两个工具
  - 添加本地运行脚本，用于测试 MCP 服务器
  - _需求：3.1_

- [x] 5. 集成 AgentCore Gateway 服务
  - 创建 setup_gateway.py 脚本，用于创建 Gateway
  - 将天气查询 MCP 服务器注册到 Gateway（使用 Lambda 或 OpenAPI 目标）
  - 实现 Gateway 工具发现逻辑（使用 MCP 协议）
  - 在 agent.py 中集成 Gateway 工具调用
  - 保存 Gateway 配置到 gateway_config.json
  - _需求：3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 5.1 编写属性测试：Gateway 工具调用完整性
  - **属性 3：Gateway 工具调用完整性**
  - **验证：需求 3.3, 3.4**

- [x] 6. 集成 Code Interpreter 工具
  - 在 agent.py 中导入并初始化 AgentCoreCodeInterpreter
  - 将 Code Interpreter 添加到代理的工具列表
  - 实现代码执行结果的处理逻辑
  - 添加错误处理（语法错误、运行时错误）
  - _需求：4.1, 4.2, 4.3, 4.4, 4.5_

- [x] 6.1 编写属性测试：Code Interpreter 执行往返
  - **属性 4：Code Interpreter 执行往返**
  - **验证：需求 4.2, 4.3, 4.4**

- [x] 7. 集成 Browser Tool
  - 在 agent.py 中导入并初始化 AgentCoreBrowser
  - 将 Browser Tool 添加到代理的工具列表
  - 实现网页内容提取和处理逻辑
  - 添加错误处理（网络超时、连接失败）
  - _需求：5.1, 5.2, 5.3, 5.4, 5.5_

- [x] 7.1 编写属性测试：Browser Tool 访问往返
  - **属性 5：Browser Tool 访问往返**
  - **验证：需求 5.2, 5.3, 5.4**

- [x] 8. 实现 Identity 和认证配置
  - 添加 AWS 凭证配置说明到 README.md
  - 实现 Gateway OAuth 令牌管理
  - 添加凭证验证和错误处理
  - 实现令牌刷新机制（可选）
  - _需求：6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 8.1 编写属性测试：认证凭证有效性
  - **属性 6：认证凭证有效性**
  - **验证：需求 6.2, 6.4**

- [x] 9. 实现错误处理机制
  - 添加认证错误处理
  - 添加服务调用错误处理
  - 添加代码执行错误处理
  - 添加网页访问错误处理
  - 添加 Memory 服务错误处理
  - 添加 Gateway 连接错误处理
  - _需求：8.4_

- [x] 9.1 编写属性测试：错误处理完整性
  - **属性 7：错误处理完整性**
  - **验证：需求 8.4**

- [x] 10. 创建组件使用说明文档
  - 创建 docs/runtime.md，说明 Runtime 的使用方法
  - 创建 docs/memory.md，说明 Memory 的使用方法和 API
  - 创建 docs/gateway.md，说明 Gateway 的配置和使用（包括 MCP 服务器创建）
  - 创建 docs/code_interpreter.md，说明 Code Interpreter 的调用方式
  - 创建 docs/browser.md，说明 Browser Tool 的使用方法
  - 创建 docs/identity.md，说明 Identity 的认证流程
  - 在每个文档中包含代码示例和调用说明
  - _需求：7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7_

- [x] 11. 实现本地运行和测试
  - 验证虚拟环境已激活（检查 Python 路径）
  - 创建本地运行脚本 run_local.py
  - 实现本地测试所有 AgentCore 服务的功能
  - 添加测试脚本验证 Memory、Gateway（天气查询）、Code Interpreter、Browser 功能
  - 重要说明：所有 AgentCore 服务（Memory、Gateway、Code Interpreter、Browser）都是 AWS 托管的云端服务
  - 本地开发时，代理逻辑在本地运行，但通过 boto3 客户端调用云端 AgentCore 服务 API
  - 确保 AWS 凭证配置正确，IAM 权限包含完整的 bedrock-agentcore 权限
  - 更新 README.md，添加虚拟环境设置、本地运行步骤、IAM 权限要求和服务调用说明
  - _需求：9.1, 9.2, 9.3, 9.4, 9.5_

- [x] 11.1 编写属性测试：本地服务集成
  - **属性 8：本地服务集成**
  - **验证：需求 9.2**

- [x] 12. 检查点 - 确保所有测试通过
  - 确保所有测试通过，如有问题请询问用户

- [x] 13. 实现云端部署配置
  - 创建部署配置文件和说明
  - 添加 AWS CLI 配置说明到 README.md
  - 创建 deploy.sh 脚本，包含部署步骤
  - 添加 IAM 权限配置说明
  - 更新 README.md，添加云端部署步骤
  - _需求：10.1, 10.2, 10.3, 10.4, 10.6_

- [x] 14. 创建云端部署测试脚本
  - 创建 test_deployment.py 脚本
  - 实现云端代理调用测试
  - 验证所有 AgentCore 服务在云端可用
  - 添加部署验证步骤到 README.md
  - _需求：10.5_

- [x] 14.1 编写属性测试：云端服务响应
  - **属性 9：云端服务响应**
  - **验证：需求 10.5**

- [x] 15. 最终检查点 - 确保所有测试通过
  - 确保所有测试通过，如有问题请询问用户

- [x] 16. 完善文档和代码注释
  - 在所有关键代码位置添加清晰的中文注释
  - 更新 README.md，确保所有步骤清晰完整
  - 添加常见问题解答 (FAQ) 部分
  - 添加故障排除指南
  - _需求：8.5_
