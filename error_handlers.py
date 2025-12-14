#!/usr/bin/env python3
"""
AgentCore 错误处理模块

这个模块提供统一的错误处理机制，用于处理所有 AgentCore 服务的错误。

功能：
- 认证错误处理
- 服务调用错误处理
- Code Interpreter 错误处理
- Browser Tool 错误处理
- Memory 服务错误处理
- Gateway 连接错误处理

使用方法：
    from error_handlers import (
        handle_authentication_error,
        handle_service_error,
        handle_code_execution_error,
        handle_browser_error,
        handle_memory_error,
        handle_gateway_error
    )
"""

import logging
from typing import Optional, Dict, Any, Tuple
from botocore.exceptions import NoCredentialsError, ClientError

logger = logging.getLogger(__name__)


class AgentCoreError(Exception):
    """AgentCore 服务错误基类"""
    
    def __init__(self, message: str, service: str, error_code: Optional[str] = None):
        self.message = message
        self.service = service
        self.error_code = error_code
        super().__init__(self.message)
    
    def __str__(self):
        if self.error_code:
            return f"[{self.service}] {self.error_code}: {self.message}"
        return f"[{self.service}] {self.message}"


class AuthenticationError(AgentCoreError):
    """认证错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "Authentication", error_code)


class ServiceError(AgentCoreError):
    """服务调用错误"""
    pass


class CodeExecutionError(AgentCoreError):
    """代码执行错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "CodeInterpreter", error_code)


class BrowserError(AgentCoreError):
    """浏览器工具错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "Browser", error_code)


class MemoryError(AgentCoreError):
    """Memory 服务错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "Memory", error_code)


class GatewayError(AgentCoreError):
    """Gateway 服务错误"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message, "Gateway", error_code)


def handle_authentication_error(
    error: Exception,
    context: str = "",
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理认证错误
    
    Args:
        error: 异常对象
        context: 错误上下文描述
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        AuthenticationError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     # AWS API 调用
        ...     pass
        ... except Exception as e:
        ...     success, msg = handle_authentication_error(e, "初始化服务")
        ...     if not success:
        ...         print(msg)
    """
    context_prefix = f"{context}: " if context else ""
    
    if isinstance(error, NoCredentialsError):
        message = (
            f"{context_prefix}未找到 AWS 凭证\n"
            "解决方法：\n"
            "  1. 运行 'aws configure' 配置凭证\n"
            "  2. 或设置环境变量 AWS_ACCESS_KEY_ID 和 AWS_SECRET_ACCESS_KEY\n"
            "  3. 或在 AWS 环境中使用 IAM 角色"
        )
        error_code = "NoCredentials"
        
    elif isinstance(error, ClientError):
        error_code = error.response.get('Error', {}).get('Code', 'Unknown')
        error_message = error.response.get('Error', {}).get('Message', str(error))
        
        if error_code == 'ExpiredToken':
            message = (
                f"{context_prefix}AWS 令牌已过期\n"
                "解决方法：\n"
                "  1. 刷新您的 AWS 凭证\n"
                "  2. 如果使用临时凭证，请重新获取"
            )
            
        elif error_code == 'InvalidClientTokenId':
            message = (
                f"{context_prefix}AWS 访问密钥 ID 无效\n"
                "解决方法：\n"
                "  1. 检查 AWS_ACCESS_KEY_ID 是否正确\n"
                "  2. 运行 'aws configure' 重新配置凭证"
            )
            
        elif error_code == 'SignatureDoesNotMatch':
            message = (
                f"{context_prefix}AWS 秘密访问密钥不匹配\n"
                "解决方法：\n"
                "  1. 检查 AWS_SECRET_ACCESS_KEY 是否正确\n"
                "  2. 运行 'aws configure' 重新配置凭证"
            )
            
        elif error_code in ['AccessDeniedException', 'UnauthorizedException']:
            message = (
                f"{context_prefix}权限不足\n"
                f"错误详情: {error_message}\n"
                "解决方法：\n"
                "  1. 检查 IAM 策略是否包含必需的权限\n"
                "  2. 参考 README.md 中的 IAM 策略示例"
            )
            
        else:
            message = f"{context_prefix}认证失败 [{error_code}]: {error_message}"
            
    else:
        message = f"{context_prefix}认证错误: {str(error)}"
        error_code = "Unknown"
    
    logger.error(message)
    
    if raise_exception:
        raise AuthenticationError(message, error_code)
    
    return False, message


def handle_service_error(
    error: Exception,
    service_name: str,
    operation: str = "",
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理 AgentCore 服务调用错误
    
    Args:
        error: 异常对象
        service_name: 服务名称（Memory, Gateway, CodeInterpreter, Browser）
        operation: 操作描述
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        ServiceError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     memory_client.create_event(...)
        ... except Exception as e:
        ...     success, msg = handle_service_error(e, "Memory", "创建事件")
    """
    operation_desc = f"{operation} " if operation else ""
    
    # 首先检查是否是认证错误
    if isinstance(error, NoCredentialsError):
        # NoCredentialsError 总是认证错误
        return handle_authentication_error(
            error, 
            f"{service_name} 服务 - {operation_desc}",
            raise_exception=False
        )
    
    if isinstance(error, ClientError):
        error_code = error.response.get('Error', {}).get('Code', 'Unknown')
        if error_code in ['ExpiredToken', 'InvalidClientTokenId', 
                        'SignatureDoesNotMatch', 'AccessDeniedException', 
                        'UnauthorizedException']:
            # 这是认证错误，使用认证错误处理器
            return handle_authentication_error(
                error, 
                f"{service_name} 服务 - {operation_desc}",
                raise_exception=False
            )
    
    # 处理服务特定错误
    if isinstance(error, ClientError):
        error_code = error.response.get('Error', {}).get('Code', 'Unknown')
        error_message = error.response.get('Error', {}).get('Message', str(error))
        
        if error_code == 'ResourceNotFoundException':
            message = (
                f"{service_name} 服务 - {operation_desc}资源不存在\n"
                f"错误详情: {error_message}\n"
                "解决方法：\n"
                "  1. 检查资源 ID 是否正确\n"
                "  2. 确认资源已创建且在正确的区域"
            )
            
        elif error_code == 'ThrottlingException':
            message = (
                f"{service_name} 服务 - {operation_desc}请求被限流\n"
                "解决方法：\n"
                "  1. 减少请求频率\n"
                "  2. 实现指数退避重试机制"
            )
            
        elif error_code == 'ServiceUnavailableException':
            message = (
                f"{service_name} 服务 - {operation_desc}服务暂时不可用\n"
                "解决方法：\n"
                "  1. 稍后重试\n"
                "  2. 检查 AWS 服务状态"
            )
            
        elif error_code == 'ValidationException':
            message = (
                f"{service_name} 服务 - {operation_desc}请求参数验证失败\n"
                f"错误详情: {error_message}\n"
                "解决方法：\n"
                "  1. 检查请求参数是否符合 API 要求\n"
                "  2. 参考 API 文档"
            )
            
        else:
            message = f"{service_name} 服务 - {operation_desc}调用失败 [{error_code}]: {error_message}"
            
    else:
        error_code = "Unknown"
        message = f"{service_name} 服务 - {operation_desc}发生错误: {str(error)}"
    
    logger.error(message)
    
    if raise_exception:
        raise ServiceError(message, service_name, error_code)
    
    return False, message


def handle_code_execution_error(
    error: Exception,
    code_snippet: Optional[str] = None,
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理 Code Interpreter 代码执行错误
    
    Args:
        error: 异常对象
        code_snippet: 执行的代码片段（用于日志）
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        CodeExecutionError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     result = code_interpreter.invoke("executeCode", {...})
        ... except Exception as e:
        ...     success, msg = handle_code_execution_error(e, code)
    """
    # 首先检查是否是服务调用错误
    if isinstance(error, (NoCredentialsError, ClientError)):
        return handle_service_error(error, "CodeInterpreter", "执行代码", raise_exception=False)
    
    # 处理代码执行特定错误
    error_message = str(error)
    error_type = type(error).__name__
    
    # 检查是否是语法错误
    if error_type in ['SyntaxError', 'IndentationError'] or 'SyntaxError' in error_message or 'IndentationError' in error_message:
        message = (
            "代码执行失败 - 语法错误\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 检查代码语法是否正确\n"
            "  2. 确认缩进是否正确"
        )
        error_code = "SyntaxError"
        
    # 检查是否是运行时错误
    elif error_type in ['NameError', 'TypeError', 'ValueError', 'AttributeError', 'KeyError', 'IndexError'] or \
         any(err in error_message for err in ['NameError', 'TypeError', 'ValueError', 
                                               'AttributeError', 'KeyError', 'IndexError']):
        message = (
            "代码执行失败 - 运行时错误\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 检查变量是否已定义\n"
            "  2. 确认数据类型是否正确\n"
            "  3. 验证数组索引和字典键是否存在"
        )
        error_code = "RuntimeError"
        
    # 检查是否是超时错误
    elif 'timeout' in error_message.lower() or 'TimeoutError' in error_message:
        message = (
            "代码执行失败 - 执行超时\n"
            "解决方法：\n"
            "  1. 优化代码以减少执行时间\n"
            "  2. 避免无限循环\n"
            "  3. 减少计算复杂度"
        )
        error_code = "TimeoutError"
        
    else:
        message = f"代码执行失败: {error_message}"
        error_code = "ExecutionError"
    
    # 如果提供了代码片段，添加到日志中
    if code_snippet:
        logger.error(f"{message}\n执行的代码:\n{code_snippet[:200]}...")
    else:
        logger.error(message)
    
    if raise_exception:
        raise CodeExecutionError(message, error_code)
    
    return False, message


def handle_browser_error(
    error: Exception,
    url: Optional[str] = None,
    operation: str = "访问网页",
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理 Browser Tool 错误
    
    Args:
        error: 异常对象
        url: 访问的 URL（用于日志）
        operation: 操作描述
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        BrowserError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     await page.goto(url)
        ... except Exception as e:
        ...     success, msg = handle_browser_error(e, url)
    """
    # 首先检查是否是服务调用错误
    if isinstance(error, (NoCredentialsError, ClientError)):
        return handle_service_error(error, "Browser", operation, raise_exception=False)
    
    # 处理浏览器特定错误
    error_message = str(error)
    url_info = f" (URL: {url})" if url else ""
    
    # 检查是否是超时错误
    if 'timeout' in error_message.lower() or 'TimeoutError' in str(type(error)):
        message = (
            f"Browser Tool - {operation}超时{url_info}\n"
            "解决方法：\n"
            "  1. 检查网络连接\n"
            "  2. 增加超时时间\n"
            "  3. 确认目标网站是否可访问"
        )
        error_code = "TimeoutError"
        
    # 检查是否是连接错误
    elif any(err in error_message.lower() for err in ['connection', 'network', 'dns']):
        message = (
            f"Browser Tool - {operation}连接失败{url_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 检查网络连接\n"
            "  2. 确认 URL 是否正确\n"
            "  3. 检查防火墙设置"
        )
        error_code = "ConnectionError"
        
    # 检查是否是 HTTP 错误
    elif any(code in error_message for code in ['404', '403', '500', '502', '503']):
        message = (
            f"Browser Tool - {operation}HTTP 错误{url_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 确认 URL 是否正确\n"
            "  2. 检查是否需要认证\n"
            "  3. 确认目标网站是否正常运行"
        )
        error_code = "HTTPError"
        
    # 检查是否是浏览器会话错误
    elif 'session' in error_message.lower() or 'browser' in error_message.lower():
        message = (
            f"Browser Tool - {operation}会话错误{url_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 重新创建浏览器会话\n"
            "  2. 检查会话是否已过期"
        )
        error_code = "SessionError"
        
    else:
        message = f"Browser Tool - {operation}失败{url_info}: {error_message}"
        error_code = "BrowserError"
    
    logger.error(message)
    
    if raise_exception:
        raise BrowserError(message, error_code)
    
    return False, message


def handle_memory_error(
    error: Exception,
    operation: str = "",
    memory_id: Optional[str] = None,
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理 Memory 服务错误
    
    Args:
        error: 异常对象
        operation: 操作描述
        memory_id: Memory ID（用于日志）
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        MemoryError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     memory_client.create_event(...)
        ... except Exception as e:
        ...     success, msg = handle_memory_error(e, "创建事件", memory_id)
    """
    # 首先检查是否是服务调用错误
    if isinstance(error, (NoCredentialsError, ClientError)):
        return handle_service_error(error, "Memory", operation, raise_exception=False)
    
    # 处理 Memory 特定错误
    error_message = str(error)
    memory_info = f" (Memory ID: {memory_id})" if memory_id else ""
    
    message = f"Memory 服务 - {operation}失败{memory_info}: {error_message}"
    error_code = "MemoryError"
    
    logger.error(message)
    
    if raise_exception:
        raise MemoryError(message, error_code)
    
    return False, message


def handle_gateway_error(
    error: Exception,
    operation: str = "",
    gateway_name: Optional[str] = None,
    tool_name: Optional[str] = None,
    raise_exception: bool = False
) -> Tuple[bool, str]:
    """
    处理 Gateway 连接和工具调用错误
    
    Args:
        error: 异常对象
        operation: 操作描述
        gateway_name: Gateway 名称（用于日志）
        tool_name: 工具名称（用于日志）
        raise_exception: 是否抛出自定义异常
    
    Returns:
        (success, message): 处理结果和错误消息
    
    Raises:
        GatewayError: 如果 raise_exception=True
    
    示例:
        >>> try:
        ...     result = await session.call_tool(tool_name, args)
        ... except Exception as e:
        ...     success, msg = handle_gateway_error(e, "调用工具", gateway_name, tool_name)
    """
    # 首先检查是否是服务调用错误
    if isinstance(error, (NoCredentialsError, ClientError)):
        return handle_service_error(error, "Gateway", operation, raise_exception=False)
    
    # 处理 Gateway 特定错误
    error_message = str(error)
    gateway_info = f" (Gateway: {gateway_name})" if gateway_name else ""
    tool_info = f" (Tool: {tool_name})" if tool_name else ""
    
    # 检查是否是连接错误
    if any(err in error_message.lower() for err in ['connection', 'network', 'timeout']):
        message = (
            f"Gateway - {operation}连接失败{gateway_info}{tool_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 检查 Gateway URL 是否正确\n"
            "  2. 确认网络连接正常\n"
            "  3. 检查 Gateway 是否正在运行"
        )
        error_code = "ConnectionError"
        
    # 检查是否是认证错误
    elif any(err in error_message.lower() for err in ['unauthorized', 'forbidden', 'token', 'auth']):
        message = (
            f"Gateway - {operation}认证失败{gateway_info}{tool_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 检查访问令牌是否有效\n"
            "  2. 刷新 OAuth 令牌\n"
            "  3. 确认 Gateway 认证配置正确"
        )
        error_code = "AuthenticationError"
        
    # 检查是否是工具不存在错误
    elif 'not found' in error_message.lower() or 'unknown tool' in error_message.lower():
        message = (
            f"Gateway - {operation}工具不存在{gateway_info}{tool_info}\n"
            f"错误详情: {error_message}\n"
            "解决方法：\n"
            "  1. 确认工具名称是否正确\n"
            "  2. 检查 Gateway 目标是否已注册\n"
            "  3. 重新发现 Gateway 工具"
        )
        error_code = "ToolNotFound"
        
    else:
        message = f"Gateway - {operation}失败{gateway_info}{tool_info}: {error_message}"
        error_code = "GatewayError"
    
    logger.error(message)
    
    if raise_exception:
        raise GatewayError(message, error_code)
    
    return False, message


def create_error_response(error: Exception, context: str = "") -> str:
    """
    创建用户友好的错误响应消息
    
    这个函数用于生成返回给用户的错误消息。
    
    Args:
        error: 异常对象
        context: 错误上下文
    
    Returns:
        用户友好的错误消息
    
    示例:
        >>> try:
        ...     # 执行操作
        ...     pass
        ... except Exception as e:
        ...     return create_error_response(e, "处理您的请求")
    """
    if isinstance(error, AgentCoreError):
        # 使用自定义错误的消息
        return f"抱歉，{context}时发生了错误：\n{error.message}"
    
    # 对于其他错误，提供通用消息
    error_message = str(error)
    
    if context:
        return f"抱歉，{context}时发生了错误：{error_message}"
    else:
        return f"抱歉，发生了错误：{error_message}"


def log_error_with_context(
    error: Exception,
    context: str,
    additional_info: Optional[Dict[str, Any]] = None
) -> None:
    """
    记录带有上下文信息的错误日志
    
    Args:
        error: 异常对象
        context: 错误上下文
        additional_info: 额外的上下文信息
    
    示例:
        >>> try:
        ...     # 执行操作
        ...     pass
        ... except Exception as e:
        ...     log_error_with_context(e, "调用 Memory 服务", {
        ...         "memory_id": memory_id,
        ...         "session_id": session_id
        ...     })
    """
    log_message = f"{context}: {str(error)}"
    
    if additional_info:
        info_str = ", ".join([f"{k}={v}" for k, v in additional_info.items()])
        log_message += f" ({info_str})"
    
    logger.error(log_message, exc_info=True)


if __name__ == "__main__":
    """
    测试错误处理器
    """
    import sys
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("错误处理器测试")
    print("=" * 60)
    print()
    
    # 测试认证错误处理
    print("1. 测试认证错误处理...")
    try:
        raise NoCredentialsError()
    except Exception as e:
        success, msg = handle_authentication_error(e, "测试操作")
        print(f"   结果: {'✓' if not success else '✗'}")
        print(f"   消息:\n{msg}")
    print()
    
    # 测试服务错误处理
    print("2. 测试服务错误处理...")
    try:
        from botocore.exceptions import ClientError
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': '资源不存在'
            }
        }
        raise ClientError(error_response, 'TestOperation')
    except Exception as e:
        success, msg = handle_service_error(e, "Memory", "创建事件")
        print(f"   结果: {'✓' if not success else '✗'}")
        print(f"   消息:\n{msg}")
    print()
    
    # 测试代码执行错误处理
    print("3. 测试代码执行错误处理...")
    try:
        raise SyntaxError("invalid syntax")
    except Exception as e:
        success, msg = handle_code_execution_error(e, "print('hello'")
        print(f"   结果: {'✓' if not success else '✗'}")
        print(f"   消息:\n{msg}")
    print()
    
    # 测试浏览器错误处理
    print("4. 测试浏览器错误处理...")
    try:
        raise TimeoutError("Page load timeout")
    except Exception as e:
        success, msg = handle_browser_error(e, "https://example.com")
        print(f"   结果: {'✓' if not success else '✗'}")
        print(f"   消息:\n{msg}")
    print()
    
    print("=" * 60)
    print("测试完成")
    print("=" * 60)
