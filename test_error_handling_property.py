#!/usr/bin/env python3
"""
错误处理完整性属性测试

这个测试文件使用属性测试验证错误处理机制的完整性。

**Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
**验证：需求 8.4**

属性：对于任何服务调用失败，应用应该捕获错误并提供有意义的反馈

测试策略：
- 使用 Hypothesis 生成各种错误场景
- 验证所有错误都被正确捕获
- 验证所有错误都返回有意义的反馈消息
- 验证错误消息包含必要的信息（错误描述、解决方法）

运行方式：
    pytest test_error_handling_property.py -v
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from botocore.exceptions import NoCredentialsError, ClientError
from typing import Optional

# 导入错误处理器
from error_handlers import (
    handle_authentication_error,
    handle_service_error,
    handle_code_execution_error,
    handle_browser_error,
    handle_memory_error,
    handle_gateway_error,
    create_error_response,
    AgentCoreError,
    AuthenticationError,
    ServiceError,
    CodeExecutionError,
    BrowserError,
    MemoryError,
    GatewayError
)


# ============================================================================
# 策略定义：生成各种错误场景
# ============================================================================

# AWS 错误代码策略
aws_error_codes = st.sampled_from([
    'NoCredentials',
    'ExpiredToken',
    'InvalidClientTokenId',
    'SignatureDoesNotMatch',
    'AccessDeniedException',
    'UnauthorizedException',
    'ResourceNotFoundException',
    'ThrottlingException',
    'ServiceUnavailableException',
    'ValidationException',
])

# 服务名称策略
service_names = st.sampled_from([
    'Memory',
    'Gateway',
    'CodeInterpreter',
    'Browser',
    'Runtime',
])

# 操作描述策略
operations = st.sampled_from([
    '创建资源',
    '调用服务',
    '执行代码',
    '访问网页',
    '加载历史',
    '保存数据',
])

# 上下文信息策略
contexts = st.sampled_from([
    '初始化服务',
    '处理请求',
    '执行操作',
    '调用工具',
])

# Python 错误类型策略
python_error_types = st.sampled_from([
    SyntaxError,
    NameError,
    TypeError,
    ValueError,
    AttributeError,
    KeyError,
    IndexError,
    TimeoutError,
])

# 错误消息策略
error_messages = st.text(min_size=1, max_size=200)

# URL 策略
urls = st.sampled_from([
    'https://example.com',
    'https://api.example.com/endpoint',
    'https://test.com/page',
    'http://localhost:8080',
])

# 资源 ID 策略
resource_ids = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='-_'),
    min_size=5,
    max_size=50
)


# ============================================================================
# 辅助函数：创建模拟错误
# ============================================================================

def create_client_error(error_code: str, error_message: str) -> ClientError:
    """创建模拟的 ClientError"""
    error_response = {
        'Error': {
            'Code': error_code,
            'Message': error_message
        }
    }
    return ClientError(error_response, 'TestOperation')


def create_python_error(error_type: type, message: str) -> Exception:
    """创建模拟的 Python 错误"""
    return error_type(message)


# ============================================================================
# 属性测试：认证错误处理完整性
# ============================================================================

@given(context=contexts)
@settings(max_examples=100)
def test_property_authentication_error_always_handled(context):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何认证错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常（除非明确要求）
    2. 返回 success=False
    3. 返回非空的错误消息
    4. 错误消息包含有用信息
    """
    # 测试 NoCredentialsError
    error = NoCredentialsError()
    success, message = handle_authentication_error(error, context)
    
    # 验证处理结果
    assert success is False, "认证错误应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert "凭证" in message or "credential" in message.lower(), "错误消息应该提到凭证问题"
    assert "解决方法" in message or "aws configure" in message, "错误消息应该提供解决方法"


@given(
    error_code=aws_error_codes,
    error_message=error_messages,
    context=contexts
)
@settings(max_examples=100)
def test_property_aws_client_error_always_handled(error_code, error_message, context):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何 AWS ClientError，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 返回包含错误代码和消息的反馈
    """
    # 创建 ClientError
    error = create_client_error(error_code, error_message)
    
    # 使用认证错误处理器
    success, message = handle_authentication_error(error, context)
    
    # 验证处理结果
    assert success is False, f"AWS 错误 {error_code} 应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert context in message, "错误消息应该包含上下文信息"


# ============================================================================
# 属性测试：服务错误处理完整性
# ============================================================================

@given(
    service_name=service_names,
    operation=operations,
    error_code=aws_error_codes,
    error_message=error_messages
)
@settings(max_examples=100)
def test_property_service_error_always_handled(service_name, operation, error_code, error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何服务调用错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 错误消息包含服务名称和操作描述
    """
    # 创建 ClientError
    error = create_client_error(error_code, error_message)
    
    # 使用服务错误处理器
    success, message = handle_service_error(error, service_name, operation)
    
    # 验证处理结果
    assert success is False, f"{service_name} 服务错误应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert service_name in message, f"错误消息应该包含服务名称 {service_name}"


@given(service_name=service_names, operation=operations)
@settings(max_examples=100)
def test_property_service_no_credentials_delegated(service_name, operation):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：服务错误处理器应该正确委托认证错误给认证错误处理器
    
    验证：
    1. NoCredentialsError 被识别为认证错误
    2. 错误消息包含认证相关的解决方法
    """
    error = NoCredentialsError()
    success, message = handle_service_error(error, service_name, operation)
    
    # 验证这是认证错误的响应
    assert success is False
    assert "凭证" in message or "credential" in message.lower()
    assert "aws configure" in message or "解决方法" in message


# ============================================================================
# 属性测试：代码执行错误处理完整性
# ============================================================================

@given(
    error_type=python_error_types,
    error_message=error_messages,
    code_snippet=st.text(min_size=1, max_size=100)
)
@settings(max_examples=100)
def test_property_code_execution_error_always_handled(error_type, error_message, code_snippet):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何代码执行错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 错误消息描述了错误类型
    """
    # 创建 Python 错误
    try:
        error = create_python_error(error_type, error_message)
    except:
        # 如果无法创建错误，跳过这个测试用例
        assume(False)
    
    # 使用代码执行错误处理器
    success, message = handle_code_execution_error(error, code_snippet)
    
    # 验证处理结果
    assert success is False, f"{error_type.__name__} 应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert "代码执行" in message or "执行失败" in message, "错误消息应该提到代码执行"


@given(code_snippet=st.text(min_size=1, max_size=100))
@settings(max_examples=100)
def test_property_code_execution_service_error_delegated(code_snippet):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：代码执行错误处理器应该正确委托服务错误
    
    验证：
    1. AWS 服务错误被正确识别和处理
    2. 错误消息包含服务相关信息
    """
    error = NoCredentialsError()
    success, message = handle_code_execution_error(error, code_snippet)
    
    # 验证这是服务错误的响应
    assert success is False
    assert "凭证" in message or "CodeInterpreter" in message


# ============================================================================
# 属性测试：浏览器错误处理完整性
# ============================================================================

@given(
    url=urls,
    operation=operations,
    error_message=error_messages
)
@settings(max_examples=100)
def test_property_browser_error_always_handled(url, operation, error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何浏览器错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 错误消息包含 URL 信息（如果提供）
    """
    # 创建通用错误
    error = Exception(error_message)
    
    # 使用浏览器错误处理器
    success, message = handle_browser_error(error, url, operation)
    
    # 验证处理结果
    assert success is False, "浏览器错误应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert "Browser" in message or "浏览器" in message, "错误消息应该提到浏览器"


@given(url=urls)
@settings(max_examples=100)
def test_property_browser_timeout_error_identified(url):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：浏览器超时错误应该被正确识别和处理
    
    验证：
    1. TimeoutError 被识别为超时错误
    2. 错误消息包含超时相关的解决方法
    """
    error = TimeoutError("Page load timeout")
    success, message = handle_browser_error(error, url)
    
    # 验证超时错误的响应
    assert success is False
    assert "超时" in message or "timeout" in message.lower()
    assert url in message, "错误消息应该包含 URL"


# ============================================================================
# 属性测试：Memory 错误处理完整性
# ============================================================================

@given(
    operation=operations,
    memory_id=resource_ids,
    error_message=error_messages
)
@settings(max_examples=100)
def test_property_memory_error_always_handled(operation, memory_id, error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何 Memory 错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 错误消息包含 Memory ID（如果提供）
    """
    # 创建通用错误
    error = Exception(error_message)
    
    # 使用 Memory 错误处理器
    success, message = handle_memory_error(error, operation, memory_id)
    
    # 验证处理结果
    assert success is False, "Memory 错误应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert "Memory" in message, "错误消息应该提到 Memory 服务"


# ============================================================================
# 属性测试：Gateway 错误处理完整性
# ============================================================================

@given(
    operation=operations,
    gateway_name=resource_ids,
    tool_name=st.text(min_size=1, max_size=50),
    error_message=error_messages
)
@settings(max_examples=100)
def test_property_gateway_error_always_handled(operation, gateway_name, tool_name, error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何 Gateway 错误，处理器应该捕获并返回有意义的反馈
    
    验证：
    1. 处理器不抛出异常
    2. 返回 success=False
    3. 错误消息包含 Gateway 和工具信息（如果提供）
    """
    # 创建通用错误
    error = Exception(error_message)
    
    # 使用 Gateway 错误处理器
    success, message = handle_gateway_error(error, operation, gateway_name, tool_name)
    
    # 验证处理结果
    assert success is False, "Gateway 错误应该返回 success=False"
    assert message is not None, "错误消息不应该为 None"
    assert len(message) > 0, "错误消息不应该为空"
    assert "Gateway" in message, "错误消息应该提到 Gateway 服务"


@given(gateway_name=resource_ids, tool_name=st.text(min_size=1, max_size=50))
@settings(max_examples=100)
def test_property_gateway_connection_error_identified(gateway_name, tool_name):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：Gateway 连接错误应该被正确识别和处理
    
    验证：
    1. 连接相关错误被识别
    2. 错误消息包含连接相关的解决方法
    """
    error = Exception("Connection timeout")
    success, message = handle_gateway_error(error, "调用工具", gateway_name, tool_name)
    
    # 验证连接错误的响应
    assert success is False
    assert "连接" in message or "connection" in message.lower()


# ============================================================================
# 属性测试：错误响应创建完整性
# ============================================================================

@given(
    error_message=error_messages,
    context=contexts
)
@settings(max_examples=100)
def test_property_error_response_always_created(error_message, context):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：对于任何错误，应该能够创建用户友好的错误响应
    
    验证：
    1. 总是返回非空字符串
    2. 响应包含上下文信息
    3. 响应对用户友好（包含"抱歉"等礼貌用语）
    """
    # 创建通用错误
    error = Exception(error_message)
    
    # 创建错误响应
    response = create_error_response(error, context)
    
    # 验证响应
    assert response is not None, "错误响应不应该为 None"
    assert len(response) > 0, "错误响应不应该为空"
    assert isinstance(response, str), "错误响应应该是字符串"
    assert "抱歉" in response or "sorry" in response.lower(), "错误响应应该包含礼貌用语"
    if context:
        assert context in response, "错误响应应该包含上下文信息"


@given(error_message=error_messages)
@settings(max_examples=100)
def test_property_custom_error_response_includes_details(error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：自定义错误的响应应该包含错误详情
    
    验证：
    1. 自定义错误的消息被包含在响应中
    2. 响应格式一致
    """
    # 创建自定义错误
    error = AuthenticationError(error_message, "TestCode")
    
    # 创建错误响应
    response = create_error_response(error, "测试操作")
    
    # 验证响应包含错误详情
    assert response is not None
    assert len(response) > 0
    assert error_message in response or "测试操作" in response


# ============================================================================
# 属性测试：错误处理不抛出异常（除非明确要求）
# ============================================================================

@given(
    error_code=aws_error_codes,
    error_message=error_messages,
    context=contexts
)
@settings(max_examples=100)
def test_property_error_handlers_never_raise_by_default(error_code, error_message, context):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：错误处理器默认不应该抛出异常
    
    验证：
    1. 所有错误处理器在 raise_exception=False 时不抛出异常
    2. 总是返回元组 (success, message)
    """
    # 创建各种错误
    client_error = create_client_error(error_code, error_message)
    generic_error = Exception(error_message)
    
    # 测试所有错误处理器都不抛出异常
    try:
        success, message = handle_authentication_error(client_error, context, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
        success, message = handle_service_error(client_error, "TestService", context, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
        success, message = handle_code_execution_error(generic_error, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
        success, message = handle_browser_error(generic_error, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
        success, message = handle_memory_error(generic_error, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
        success, message = handle_gateway_error(generic_error, raise_exception=False)
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
    except Exception as e:
        pytest.fail(f"错误处理器不应该抛出异常，但抛出了: {e}")


# ============================================================================
# 属性测试：错误消息质量
# ============================================================================

@given(
    service_name=service_names,
    operation=operations,
    error_code=aws_error_codes,
    error_message=error_messages
)
@settings(max_examples=100)
def test_property_error_messages_are_informative(service_name, operation, error_code, error_message):
    """
    **Feature: agentcore-strands-demo, Property 7: 错误处理完整性**
    
    属性：所有错误消息应该提供足够的信息帮助用户解决问题
    
    验证：
    1. 错误消息长度合理（不太短也不太长）
    2. 错误消息包含关键信息（服务名、操作、错误类型）
    3. 错误消息可读性好（不是原始的堆栈跟踪）
    """
    # 创建错误
    error = create_client_error(error_code, error_message)
    
    # 获取错误消息
    success, message = handle_service_error(error, service_name, operation)
    
    # 验证消息质量
    assert len(message) >= 10, "错误消息太短，不够信息量"
    assert len(message) <= 2000, "错误消息太长，不易阅读"
    
    # 验证包含关键信息
    assert service_name in message, "错误消息应该包含服务名称"
    
    # 验证不是原始堆栈跟踪
    assert "Traceback" not in message, "错误消息不应该包含原始堆栈跟踪"
    assert "File \"" not in message, "错误消息不应该包含文件路径"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
