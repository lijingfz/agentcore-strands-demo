# Project Structure

## Root Files

### Core Implementation
- `agent.py`: 主代理实现，包含 Strands Agent 配置、工具集成、Memory Hook、入口点函数
- `auth_utils.py`: 认证工具，AWS 凭证验证、Gateway 令牌刷新
- `error_handlers.py`: 统一错误处理模块，涵盖所有 AgentCore 服务

### Setup Scripts
- `setup_memory.py`: Memory 资源创建脚本
- `setup_gateway.py`: Gateway 资源创建和配置脚本
- `weather_mcp_server.py`: 天气查询 MCP 服务器（演示用）

### Deployment
- `deploy.sh`: 自动化云端部署脚本
- `deployment_config.json`: 部署配置模板
- `iam_policy_cloud_deployment.json`: IAM 策略文件
- `gateway_config.json`: Gateway 配置（自动生成，不提交到 Git）

### Local Development
- `run_local.py`: 本地运行和测试脚本（交互式）
- `retrieve_existing_gateway.py`: 检索现有 Gateway 配置

### Configuration
- `requirements.txt`: Python 依赖
- `pytest.ini`: pytest 配置
- `.env.example`: 环境变量示例
- `.gitignore`: Git 忽略文件配置

## Test Files

### Structure Tests
- `test_agent_structure.py`: 代理结构验证（不需要依赖安装）

### Integration Tests
- `test_authentication.py`: 认证功能测试
- `test_memory_integration.py`: Memory 服务集成测试
- `test_gateway_integration.py`: Gateway 集成测试
- `test_code_interpreter_integration.py`: Code Interpreter 集成测试
- `test_code_interpreter_execution.py`: 代码执行测试
- `test_browser_integration.py`: Browser Tool 集成测试
- `test_error_handling.py`: 错误处理测试
- `test_weather_mcp.py`: 天气 MCP 服务器测试

### Property Tests (Hypothesis)
- `test_authentication_property.py`: 认证属性测试
- `test_error_handling_property.py`: 错误处理属性测试
- `test_gateway_property.py`: Gateway 属性测试
- `test_code_interpreter_property.py`: Code Interpreter 属性测试
- `test_browser_property.py`: Browser 属性测试
- `test_cloud_deployment_property.py`: 云端部署属性测试
- `test_local_service_integration_property.py`: 本地服务集成属性测试

### Deployment Tests
- `test_deployment.py`: 云端部署验证测试
- `test_gateway_creation_simple.py`: Gateway 创建简单测试
- `test_cognito_format.py`: Cognito 响应格式测试

### Debug Scripts
- `debug_code_interpreter_response.py`: Code Interpreter 响应调试
- `debug_cognito_response.py`: Cognito 响应调试
- `check_gateway_test_prerequisites.py`: Gateway 测试前置条件检查

## Documentation

### Main Docs
- `README.md`: 主要文档（中文）
- `FAQ.md`: 常见问题
- `TROUBLESHOOTING.md`: 故障排除指南

### Component Docs (`docs/`)
- `runtime.md`: Runtime 使用说明
- `memory.md`: Memory 使用说明
- `gateway.md`: Gateway 使用说明
- `code_interpreter.md`: Code Interpreter 使用说明
- `browser.md`: Browser Tool 使用说明
- `identity.md`: Identity 认证说明
- `error_handling.md`: 错误处理机制
- `deployment.md`: 云端部署详细指南

### Implementation Summaries
- `AUTHENTICATION_IMPLEMENTATION.md`: 认证实现总结
- `ERROR_HANDLING_IMPLEMENTATION.md`: 错误处理实现总结
- `CODE_INTERPRETER_INTEGRATION.md`: Code Interpreter 集成总结
- `CLOUD_DEPLOYMENT_IMPLEMENTATION.md`: 云端部署实现总结
- `LOCAL_RUNNING_IMPLEMENTATION.md`: 本地运行实现总结
- `DEPLOYMENT_QUICKSTART.md`: 部署快速开始
- `DEPLOYMENT_TEST_IMPLEMENTATION.md`: 部署测试实现

### Test Summaries
- `AUTHENTICATION_PROPERTY_TEST_SUMMARY.md`: 认证属性测试总结
- `ERROR_HANDLING_PROPERTY_TEST_SUMMARY.md`: 错误处理属性测试总结
- `GATEWAY_PROPERTY_TEST_SUMMARY.md`: Gateway 属性测试总结
- `CODE_INTERPRETER_PROPERTY_TEST_SUMMARY.md`: Code Interpreter 属性测试总结
- `BROWSER_PROPERTY_TEST_SUMMARY.md`: Browser 属性测试总结
- `CLOUD_DEPLOYMENT_PROPERTY_TEST_SUMMARY.md`: 云端部署属性测试总结

### README Files
- `README_WEATHER_MCP.md`: 天气 MCP 服务器说明
- `README_GATEWAY_PROPERTY_TEST.md`: Gateway 属性测试说明
- `README_CLOUD_PROPERTY_TEST.md`: 云端部署属性测试说明

## Generated/Cache Directories

- `.venv/`: Python 虚拟环境（不提交到 Git）
- `__pycache__/`: Python 字节码缓存
- `.pytest_cache/`: pytest 缓存
- `.hypothesis/`: Hypothesis 测试数据缓存
- `.kiro/`: Kiro IDE 配置（包含 steering 规则）

## Key Patterns

### Entry Point
- `agent.py` 中的 `invoke(payload, context)` 函数是 AgentCore Runtime 的入口点
- 使用 `@app.entrypoint` 装饰器标记
- 本地运行时通过 `main()` 函数提供交互式界面

### Error Handling
- 所有错误处理集中在 `error_handlers.py`
- 使用自定义异常类（`AgentCoreError` 及其子类）
- 每个服务有专门的错误处理函数

### Configuration
- AWS 区域通过 `AWS_REGION` 环境变量配置
- Memory ID 通过 `MEMORY_ID` 环境变量配置
- Gateway 配置存储在 `gateway_config.json`
- 部署配置在 `deployment_config.json`

### Testing
- 结构测试不需要依赖安装（`test_agent_structure.py`）
- 集成测试需要 AWS 凭证和 AgentCore 资源
- 属性测试使用 Hypothesis 框架
- 部署测试验证云端功能
