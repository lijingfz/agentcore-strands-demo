#!/usr/bin/env python3
"""
错误处理机制测试

这个测试文件验证所有 AgentCore 服务的错误处理功能。

测试范围：
- 认证错误处理
- 服务调用错误处理
- Code Interpreter 错误处理
- Browser Tool 错误处理
- Memory 服务错误处理
- Gateway 连接错误处理

运行方式：
    pytest test_error_handling.py -v
"""

import pytest
import logging
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import NoCredentialsError, ClientError

# 导入错误处理器
from error_handlers import (
    handle_authentication_error,
    handle_service_error,
    handle_code_execution_error,
    handle_browser_error,
    handle_memory_error,
    handle_gateway_error,
    create_error_response,
    log_error_with_context,
    AgentCoreError,
    AuthenticationError,
    ServiceError,
    CodeExecutionError,
    BrowserError,
    MemoryError,
    GatewayError
)

# 配置日志
logging.basicConfig(level=logging.INFO)


class TestAuthenticationErrorHandling:
    """测试认证错误处理"""
    
    def test_handle_no_credentials_error(self):
        """测试处理 NoCredentialsError"""
        error = NoCredentialsError()
        success, message = handle_authentication_error(error, "测试操作")
        
        assert success is False
        assert "未找到 AWS 凭证" in message
        assert "aws configure" in message
    
    def test_handle_expired_token_error(self):
        """测试处理过期令牌错误"""
        error_response = {
            'Error': {
                'Code': 'ExpiredToken',
                'Message': 'Token has expired'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_authentication_error(error, "测试操作")
        
        assert success is False
        assert "令牌已过期" in message
    
    def test_handle_invalid_access_key_error(self):
        """测试处理无效访问密钥错误"""
        error_response = {
            'Error': {
                'Code': 'InvalidClientTokenId',
                'Message': 'Invalid access key'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_authentication_error(error, "测试操作")
        
        assert success is False
        assert "访问密钥 ID 无效" in message
    
    def test_handle_access_denied_error(self):
        """测试处理权限不足错误"""
        error_response = {
            'Error': {
                'Code': 'AccessDeniedException',
                'Message': 'User is not authorized'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_authentication_error(error, "测试操作")
        
        assert success is False
        assert "权限不足" in message
        assert "IAM 策略" in message
    
    def test_raise_authentication_exception(self):
        """测试抛出 AuthenticationError 异常"""
        error = NoCredentialsError()
        
        with pytest.raises(AuthenticationError) as exc_info:
            handle_authentication_error(error, "测试操作", raise_exception=True)
        
        assert "未找到 AWS 凭证" in str(exc_info.value)


class TestServiceErrorHandling:
    """测试服务调用错误处理"""
    
    def test_handle_resource_not_found_error(self):
        """测试处理资源不存在错误"""
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': 'Resource not found'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_service_error(error, "Memory", "创建事件")
        
        assert success is False
        assert "资源不存在" in message
    
    def test_handle_throttling_error(self):
        """测试处理限流错误"""
        error_response = {
            'Error': {
                'Code': 'ThrottlingException',
                'Message': 'Rate exceeded'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_service_error(error, "Gateway", "调用工具")
        
        assert success is False
        assert "限流" in message
    
    def test_handle_service_unavailable_error(self):
        """测试处理服务不可用错误"""
        error_response = {
            'Error': {
                'Code': 'ServiceUnavailableException',
                'Message': 'Service is unavailable'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_service_error(error, "CodeInterpreter", "执行代码")
        
        assert success is False
        assert "服务暂时不可用" in message
    
    def test_handle_validation_error(self):
        """测试处理参数验证错误"""
        error_response = {
            'Error': {
                'Code': 'ValidationException',
                'Message': 'Invalid parameter'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_service_error(error, "Browser", "访问网页")
        
        assert success is False
        assert "参数验证失败" in message
    
    def test_authentication_error_delegated_to_auth_handler(self):
        """测试认证错误被委托给认证错误处理器"""
        error = NoCredentialsError()
        success, message = handle_service_error(error, "Memory", "创建事件")
        
        assert success is False
        assert "未找到 AWS 凭证" in message


class TestCodeExecutionErrorHandling:
    """测试代码执行错误处理"""
    
    def test_handle_syntax_error(self):
        """测试处理语法错误"""
        error = SyntaxError("invalid syntax")
        success, message = handle_code_execution_error(error, "print('hello'")
        
        assert success is False
        assert "语法错误" in message
    
    def test_handle_runtime_error(self):
        """测试处理运行时错误"""
        error = NameError("name 'x' is not defined")
        success, message = handle_code_execution_error(error, "print(x)")
        
        assert success is False
        assert "运行时错误" in message
    
    def test_handle_timeout_error(self):
        """测试处理超时错误"""
        error = TimeoutError("Execution timeout")
        success, message = handle_code_execution_error(error)
        
        assert success is False
        assert "超时" in message
    
    def test_handle_generic_execution_error(self):
        """测试处理通用执行错误"""
        error = Exception("Unknown error")
        success, message = handle_code_execution_error(error)
        
        assert success is False
        assert "代码执行失败" in message
    
    def test_service_error_delegated(self):
        """测试服务错误被委托给服务错误处理器"""
        error = NoCredentialsError()
        success, message = handle_code_execution_error(error)
        
        assert success is False
        assert "未找到 AWS 凭证" in message


class TestBrowserErrorHandling:
    """测试浏览器工具错误处理"""
    
    def test_handle_timeout_error(self):
        """测试处理超时错误"""
        error = TimeoutError("Page load timeout")
        success, message = handle_browser_error(error, "https://example.com")
        
        assert success is False
        assert "超时" in message
        assert "example.com" in message
    
    def test_handle_connection_error(self):
        """测试处理连接错误"""
        error = Exception("Connection refused")
        success, message = handle_browser_error(error, "https://example.com", "访问网页")
        
        assert success is False
        assert "连接失败" in message
    
    def test_handle_http_error(self):
        """测试处理 HTTP 错误"""
        error = Exception("HTTP 404 Not Found")
        success, message = handle_browser_error(error, "https://example.com/notfound")
        
        assert success is False
        assert "HTTP 错误" in message
    
    def test_handle_session_error(self):
        """测试处理会话错误"""
        error = Exception("Browser session closed")
        success, message = handle_browser_error(error)
        
        assert success is False
        assert "会话错误" in message
    
    def test_service_error_delegated(self):
        """测试服务错误被委托给服务错误处理器"""
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': 'Browser session not found'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_browser_error(error)
        
        assert success is False
        assert "资源不存在" in message


class TestMemoryErrorHandling:
    """测试 Memory 服务错误处理"""
    
    def test_handle_memory_error(self):
        """测试处理 Memory 错误"""
        error = Exception("Memory operation failed")
        success, message = handle_memory_error(error, "创建事件", "test-memory-id")
        
        assert success is False
        assert "Memory 服务" in message
        assert "创建事件" in message
        assert "test-memory-id" in message
    
    def test_service_error_delegated(self):
        """测试服务错误被委托给服务错误处理器"""
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': 'Memory not found'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        success, message = handle_memory_error(error, "加载历史", "test-memory-id")
        
        assert success is False
        assert "资源不存在" in message


class TestGatewayErrorHandling:
    """测试 Gateway 错误处理"""
    
    def test_handle_connection_error(self):
        """测试处理连接错误"""
        error = Exception("Connection timeout")
        success, message = handle_gateway_error(
            error, 
            "连接", 
            "TestGateway", 
            "test_tool"
        )
        
        assert success is False
        assert "连接失败" in message
        assert "TestGateway" in message
    
    def test_handle_authentication_error(self):
        """测试处理认证错误"""
        error = Exception("Unauthorized: Invalid token")
        success, message = handle_gateway_error(
            error, 
            "调用工具", 
            "TestGateway", 
            "test_tool"
        )
        
        assert success is False
        assert "认证失败" in message
    
    def test_handle_tool_not_found_error(self):
        """测试处理工具不存在错误"""
        error = Exception("Tool not found")
        success, message = handle_gateway_error(
            error, 
            "调用工具", 
            "TestGateway", 
            "unknown_tool"
        )
        
        assert success is False
        assert "工具不存在" in message
    
    def test_service_error_delegated(self):
        """测试服务错误被委托给服务错误处理器"""
        error = NoCredentialsError()
        success, message = handle_gateway_error(error, "创建 Gateway")
        
        assert success is False
        assert "未找到 AWS 凭证" in message


class TestErrorResponseCreation:
    """测试错误响应创建"""
    
    def test_create_response_from_custom_error(self):
        """测试从自定义错误创建响应"""
        error = AuthenticationError("凭证无效", "ExpiredToken")
        response = create_error_response(error, "处理请求")
        
        assert "抱歉" in response
        assert "处理请求" in response
        assert "凭证无效" in response
    
    def test_create_response_from_generic_error(self):
        """测试从通用错误创建响应"""
        error = Exception("Something went wrong")
        response = create_error_response(error, "执行操作")
        
        assert "抱歉" in response
        assert "执行操作" in response
        assert "Something went wrong" in response
    
    def test_create_response_without_context(self):
        """测试创建没有上下文的响应"""
        error = Exception("Error occurred")
        response = create_error_response(error)
        
        assert "抱歉" in response
        assert "Error occurred" in response


class TestErrorLogging:
    """测试错误日志记录"""
    
    def test_log_error_with_context(self, caplog):
        """测试记录带上下文的错误"""
        with caplog.at_level(logging.ERROR):
            error = Exception("Test error")
            log_error_with_context(
                error, 
                "测试操作", 
                {"param1": "value1", "param2": "value2"}
            )
        
        assert "测试操作" in caplog.text
        assert "Test error" in caplog.text
        assert "param1=value1" in caplog.text
        assert "param2=value2" in caplog.text
    
    def test_log_error_without_additional_info(self, caplog):
        """测试记录没有额外信息的错误"""
        with caplog.at_level(logging.ERROR):
            error = Exception("Test error")
            log_error_with_context(error, "测试操作")
        
        assert "测试操作" in caplog.text
        assert "Test error" in caplog.text


class TestCustomExceptions:
    """测试自定义异常类"""
    
    def test_agentcore_error(self):
        """测试 AgentCoreError 基类"""
        error = AgentCoreError("测试错误", "TestService", "TestCode")
        
        assert error.message == "测试错误"
        assert error.service == "TestService"
        assert error.error_code == "TestCode"
        assert "TestService" in str(error)
        assert "TestCode" in str(error)
        assert "测试错误" in str(error)
    
    def test_authentication_error(self):
        """测试 AuthenticationError"""
        error = AuthenticationError("认证失败", "ExpiredToken")
        
        assert error.service == "Authentication"
        assert error.error_code == "ExpiredToken"
        assert "Authentication" in str(error)
    
    def test_service_error(self):
        """测试 ServiceError"""
        error = ServiceError("服务错误", "Memory", "ResourceNotFound")
        
        assert error.service == "Memory"
        assert error.error_code == "ResourceNotFound"
    
    def test_code_execution_error(self):
        """测试 CodeExecutionError"""
        error = CodeExecutionError("执行错误", "SyntaxError")
        
        assert error.service == "CodeInterpreter"
        assert error.error_code == "SyntaxError"
    
    def test_browser_error(self):
        """测试 BrowserError"""
        error = BrowserError("浏览器错误", "TimeoutError")
        
        assert error.service == "Browser"
        assert error.error_code == "TimeoutError"
    
    def test_memory_error(self):
        """测试 MemoryError"""
        error = MemoryError("记忆错误", "MemoryError")
        
        assert error.service == "Memory"
        assert error.error_code == "MemoryError"
    
    def test_gateway_error(self):
        """测试 GatewayError"""
        error = GatewayError("网关错误", "ConnectionError")
        
        assert error.service == "Gateway"
        assert error.error_code == "ConnectionError"


class TestIntegration:
    """集成测试"""
    
    def test_error_handling_chain(self):
        """测试错误处理链"""
        # 模拟一个服务调用错误
        error_response = {
            'Error': {
                'Code': 'AccessDeniedException',
                'Message': 'User is not authorized'
            }
        }
        error = ClientError(error_response, 'TestOperation')
        
        # 服务错误处理器应该识别这是认证错误并委托给认证错误处理器
        success, message = handle_service_error(error, "Memory", "创建事件")
        
        assert success is False
        assert "权限不足" in message
        assert "IAM 策略" in message
    
    def test_error_response_creation_chain(self):
        """测试错误响应创建链"""
        # 创建一个自定义错误
        error = CodeExecutionError("代码执行失败", "SyntaxError")
        
        # 创建用户友好的响应
        response = create_error_response(error, "执行您的代码")
        
        assert "抱歉" in response
        assert "执行您的代码" in response
        assert "代码执行失败" in response


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
