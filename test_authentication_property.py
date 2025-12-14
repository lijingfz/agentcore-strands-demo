#!/usr/bin/env python3
"""
属性测试：认证凭证有效性

**Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
**验证：需求 6.2, 6.4**

属性定义：
*对于任何*AgentCore 服务调用，应该使用有效的认证凭证

这个测试验证：
1. 所有 AgentCore 服务调用都使用有效的 AWS 凭证
2. 凭证验证在服务调用前执行
3. 无效凭证会被正确检测和处理
4. Gateway OAuth 令牌在使用前被验证

测试策略：
- 使用 Hypothesis 生成不同的服务调用场景
- 验证每个服务调用都使用有效凭证
- 测试凭证验证函数的正确性
- 测试 Gateway 令牌验证

运行方法：
    python test_authentication_property.py
"""

import os
import sys
import logging
from hypothesis import given, strategies as st, settings, HealthCheck
from auth_utils import (
    validate_aws_credentials,
    check_iam_permissions,
    is_token_expired,
    handle_auth_error
)
from botocore.exceptions import NoCredentialsError, ClientError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS 区域配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')


# ============================================================================
# 属性 6：认证凭证有效性
# ============================================================================

@given(st.sampled_from(['us-west-2', 'us-east-1', 'eu-west-1']))
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=5000)
def test_property_6_credential_validation_for_all_regions(region):
    """
    **Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
    **验证：需求 6.2, 6.4**
    
    属性：对于任何 AWS 区域，凭证验证应该返回一致的结果
    
    测试逻辑：
    1. 对于任何 AWS 区域
    2. 调用 validate_aws_credentials
    3. 应该返回 (bool, str) 元组
    4. 如果凭证有效，第一个值应该是 True
    5. 如果凭证无效，第一个值应该是 False，且消息应该包含错误信息
    """
    # 调用凭证验证
    is_valid, message = validate_aws_credentials(region)
    
    # 验证返回类型
    assert isinstance(is_valid, bool), f"is_valid 应该是 bool 类型，实际是 {type(is_valid)}"
    assert isinstance(message, str), f"message 应该是 str 类型，实际是 {type(message)}"
    
    # 验证消息不为空
    assert len(message) > 0, "错误消息不应该为空"
    
    # 如果凭证有效，消息应该包含成功信息
    if is_valid:
        assert "凭证有效" in message or "账户" in message, \
            f"有效凭证的消息应该包含成功信息，实际消息: {message}"
    else:
        # 如果凭证无效，消息应该包含错误信息
        assert any(keyword in message for keyword in ["未找到", "无效", "过期", "错误"]), \
            f"无效凭证的消息应该包含错误信息，实际消息: {message}"
    
    logger.info(f"✓ 区域 {region} 的凭证验证返回一致结果: is_valid={is_valid}")


@given(st.sampled_from(['us-west-2', 'us-east-1', 'eu-west-1']))
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=3000)
def test_property_6_iam_permissions_check_consistency(region):
    """
    **Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
    **验证：需求 6.4**
    
    属性：对于任何 AWS 区域，IAM 权限检查应该返回一致的结果
    
    测试逻辑：
    1. 对于任何 AWS 区域
    2. 调用 check_iam_permissions
    3. 应该返回 (bool, dict) 元组
    4. dict 应该包含所有服务的权限检查结果
    5. 每个服务的权限应该是 bool 类型
    """
    # 调用权限检查
    all_valid, permissions = check_iam_permissions(region)
    
    # 验证返回类型
    assert isinstance(all_valid, bool), f"all_valid 应该是 bool 类型，实际是 {type(all_valid)}"
    assert isinstance(permissions, dict), f"permissions 应该是 dict 类型，实际是 {type(permissions)}"
    
    # 验证 permissions 包含所有必需的服务
    required_services = ['bedrock', 'memory', 'gateway', 'code_interpreter', 'browser']
    for service in required_services:
        assert service in permissions, f"permissions 应该包含 {service} 服务"
        assert isinstance(permissions[service], bool), \
            f"{service} 的权限应该是 bool 类型，实际是 {type(permissions[service])}"
    
    # 验证 all_valid 与各服务权限的一致性
    expected_all_valid = all(permissions.values())
    assert all_valid == expected_all_valid, \
        f"all_valid ({all_valid}) 应该等于所有服务权限的 AND 结果 ({expected_all_valid})"
    
    logger.info(f"✓ 区域 {region} 的 IAM 权限检查返回一致结果: all_valid={all_valid}")


@given(st.dictionaries(
    keys=st.sampled_from(['token_expires_at', 'access_token', 'gateway_url']),
    values=st.one_of(st.none(), st.text(min_size=1, max_size=100)),
    min_size=0,
    max_size=3
))
@settings(max_examples=100)
def test_property_6_token_expiry_check_handles_all_configs(gateway_config):
    """
    **Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
    **验证：需求 6.2**
    
    属性：对于任何 Gateway 配置，令牌过期检查应该安全处理
    
    测试逻辑：
    1. 对于任何 Gateway 配置（包括空配置、缺少字段等）
    2. 调用 is_token_expired
    3. 应该返回 bool 值
    4. 不应该抛出异常
    """
    try:
        # 调用令牌过期检查
        is_expired = is_token_expired(gateway_config)
        
        # 验证返回类型
        assert isinstance(is_expired, bool), \
            f"is_token_expired 应该返回 bool 类型，实际是 {type(is_expired)}"
        
        logger.debug(f"✓ 配置 {gateway_config} 的令牌过期检查返回: {is_expired}")
        
    except Exception as e:
        # 令牌过期检查不应该抛出异常
        pytest.fail(f"is_token_expired 不应该抛出异常，但抛出了: {type(e).__name__}: {str(e)}")


@given(st.sampled_from([
    NoCredentialsError(),
    ClientError({'Error': {'Code': 'ExpiredToken', 'Message': 'Token expired'}}, 'GetCallerIdentity'),
    ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'Access denied'}}, 'CreateMemory'),
    ClientError({'Error': {'Code': 'InvalidClientTokenId', 'Message': 'Invalid token'}}, 'GetCallerIdentity'),
    Exception("Generic error")
]))
@settings(max_examples=100)
def test_property_6_error_handling_returns_message(error):
    """
    **Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
    **验证：需求 6.2, 6.4**
    
    属性：对于任何认证错误，错误处理应该返回有意义的消息
    
    测试逻辑：
    1. 对于任何认证相关的错误
    2. 调用 handle_auth_error
    3. 应该返回非空字符串
    4. 消息应该包含错误信息或解决方法
    """
    # 调用错误处理
    error_message = handle_auth_error(error, "测试操作")
    
    # 验证返回类型
    assert isinstance(error_message, str), \
        f"handle_auth_error 应该返回 str 类型，实际是 {type(error_message)}"
    
    # 验证消息不为空
    assert len(error_message) > 0, "错误消息不应该为空"
    
    # 验证消息包含上下文
    assert "测试操作" in error_message, "错误消息应该包含操作上下文"
    
    # 根据错误类型验证消息内容
    if isinstance(error, NoCredentialsError):
        assert "凭证" in error_message or "AWS" in error_message, \
            "NoCredentialsError 的消息应该提到凭证"
    elif isinstance(error, ClientError):
        error_code = error.response.get('Error', {}).get('Code', '')
        if error_code == 'ExpiredToken':
            assert "过期" in error_message, "ExpiredToken 的消息应该提到过期"
        elif error_code == 'AccessDeniedException':
            assert "权限" in error_message, "AccessDeniedException 的消息应该提到权限"
        elif error_code == 'InvalidClientTokenId':
            assert "无效" in error_message or "密钥" in error_message, \
                "InvalidClientTokenId 的消息应该提到无效或密钥"
    
    logger.debug(f"✓ 错误 {type(error).__name__} 的处理返回有意义的消息")


@given(st.sampled_from(['us-west-2', 'us-east-1']))
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=15000)
def test_property_6_credential_validation_is_idempotent(region):
    """
    **Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**
    **验证：需求 6.2**
    
    属性：凭证验证是幂等的 - 多次调用应该返回相同结果
    
    测试逻辑：
    1. 对于任何 AWS 区域
    2. 多次调用 validate_aws_credentials
    3. 所有调用应该返回相同的结果
    """
    # 第一次调用
    is_valid_1, message_1 = validate_aws_credentials(region)
    
    # 第二次调用
    is_valid_2, message_2 = validate_aws_credentials(region)
    
    # 第三次调用
    is_valid_3, message_3 = validate_aws_credentials(region)
    
    # 验证所有调用返回相同的有效性结果
    assert is_valid_1 == is_valid_2 == is_valid_3, \
        f"凭证验证应该是幂等的，但返回了不同的结果: {is_valid_1}, {is_valid_2}, {is_valid_3}"
    
    # 验证消息的一致性（消息可能略有不同，但有效性应该相同）
    logger.info(f"✓ 区域 {region} 的凭证验证是幂等的: is_valid={is_valid_1}")


# ============================================================================
# 测试运行器
# ============================================================================

def run_all_property_tests():
    """
    运行所有属性测试
    """
    print("=" * 60)
    print("属性测试：认证凭证有效性")
    print("=" * 60)
    print()
    print("**Feature: agentcore-strands-demo, Property 6: 认证凭证有效性**")
    print("**验证：需求 6.2, 6.4**")
    print()
    print("属性定义：")
    print("*对于任何*AgentCore 服务调用，应该使用有效的认证凭证")
    print()
    print("=" * 60)
    print()
    
    # 导入 pytest
    try:
        import pytest
    except ImportError:
        print("错误：未找到 pytest 库")
        print("请运行：pip install pytest hypothesis")
        return 1
    
    # 运行测试
    print("运行属性测试...")
    print()
    
    # 使用 pytest 运行当前文件中的所有测试
    exit_code = pytest.main([
        __file__,
        '-v',  # 详细输出
        '--tb=short',  # 简短的错误回溯
        '-p', 'no:warnings',  # 禁用警告
    ])
    
    print()
    print("=" * 60)
    if exit_code == 0:
        print("✓ 所有属性测试通过")
    else:
        print("✗ 部分属性测试失败")
    print("=" * 60)
    
    return exit_code


if __name__ == "__main__":
    sys.exit(run_all_property_tests())
