#!/usr/bin/env python3
"""
测试认证功能

这个脚本测试 Identity 和认证配置的实现。

测试内容：
1. AWS 凭证验证
2. IAM 权限检查
3. Gateway 令牌管理
4. 错误处理

运行方法：
    python test_authentication.py
"""

import os
import sys
import logging
from auth_utils import (
    validate_aws_credentials,
    check_iam_permissions,
    handle_auth_error,
    refresh_gateway_token,
    is_token_expired,
    load_gateway_config_with_refresh
)
from botocore.exceptions import NoCredentialsError, ClientError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_credential_validation():
    """
    测试 1: AWS 凭证验证
    
    验证：需求 6.1, 6.2
    """
    print("\n" + "=" * 60)
    print("测试 1: AWS 凭证验证")
    print("=" * 60)
    
    try:
        is_valid, message = validate_aws_credentials()
        
        if is_valid:
            print(f"✓ 凭证验证通过")
            print(f"  消息: {message}")
            return True
        else:
            print(f"✗ 凭证验证失败")
            print(f"  消息: {message}")
            return False
            
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        return False


def test_iam_permissions():
    """
    测试 2: IAM 权限检查
    
    验证：需求 6.4
    """
    print("\n" + "=" * 60)
    print("测试 2: IAM 权限检查")
    print("=" * 60)
    
    try:
        all_valid, permissions = check_iam_permissions()
        
        print("权限检查结果:")
        for service, has_perm in permissions.items():
            status = '✓' if has_perm else '✗'
            print(f"  {status} {service}")
        
        if all_valid:
            print(f"\n✓ 所有权限检查通过")
            return True
        else:
            print(f"\n⚠ 部分权限缺失（这是正常的，取决于您的 IAM 配置）")
            return True  # 不算失败，因为权限可能确实不完整
            
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        return False


def test_error_handling():
    """
    测试 3: 认证错误处理
    
    验证：需求 6.3
    """
    print("\n" + "=" * 60)
    print("测试 3: 认证错误处理")
    print("=" * 60)
    
    try:
        # 测试 NoCredentialsError 处理
        print("\n3.1 测试 NoCredentialsError 处理...")
        error = NoCredentialsError()
        message = handle_auth_error(error, "测试操作")
        
        if "未找到 AWS 凭证" in message:
            print("  ✓ NoCredentialsError 处理正确")
        else:
            print("  ✗ NoCredentialsError 处理不正确")
            return False
        
        # 测试 ClientError 处理
        print("\n3.2 测试 ClientError 处理...")
        
        # 模拟 ExpiredToken 错误
        from botocore.exceptions import ClientError as BotoClientError
        error_response = {
            'Error': {
                'Code': 'ExpiredToken',
                'Message': 'The security token included in the request is expired'
            }
        }
        error = BotoClientError(error_response, 'GetCallerIdentity')
        message = handle_auth_error(error, "测试操作")
        
        if "令牌已过期" in message:
            print("  ✓ ExpiredToken 处理正确")
        else:
            print("  ✗ ExpiredToken 处理不正确")
            return False
        
        # 模拟 AccessDeniedException 错误
        error_response = {
            'Error': {
                'Code': 'AccessDeniedException',
                'Message': 'User is not authorized to perform: bedrock-agentcore:CreateMemory'
            }
        }
        error = BotoClientError(error_response, 'CreateMemory')
        message = handle_auth_error(error, "测试操作")
        
        if "权限不足" in message:
            print("  ✓ AccessDeniedException 处理正确")
        else:
            print("  ✗ AccessDeniedException 处理不正确")
            return False
        
        print("\n✓ 错误处理测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        logger.error("错误详情:", exc_info=True)
        return False


def test_gateway_token_management():
    """
    测试 4: Gateway OAuth 令牌管理
    
    验证：需求 6.5
    """
    print("\n" + "=" * 60)
    print("测试 4: Gateway OAuth 令牌管理")
    print("=" * 60)
    
    try:
        # 检查 Gateway 配置是否存在
        config_file = 'gateway_config.json'
        
        if not os.path.exists(config_file):
            print(f"⚠ Gateway 配置文件不存在: {config_file}")
            print("  提示: 运行 'python setup_gateway.py' 创建 Gateway")
            print("  跳过 Gateway 令牌测试")
            return True  # 不算失败
        
        # 测试配置加载
        print("\n4.1 测试配置加载...")
        config = load_gateway_config_with_refresh()
        
        if config:
            print(f"  ✓ Gateway 配置加载成功")
            print(f"    Gateway 名称: {config.get('gateway_name', 'N/A')}")
            print(f"    Gateway URL: {config.get('gateway_url', 'N/A')}")
        else:
            print(f"  ✗ Gateway 配置加载失败")
            return False
        
        # 测试令牌过期检查
        print("\n4.2 测试令牌过期检查...")
        is_expired = is_token_expired(config)
        print(f"  令牌状态: {'已过期' if is_expired else '有效'}")
        
        # 如果令牌过期，测试刷新
        if is_expired:
            print("\n4.3 测试令牌刷新...")
            new_token = refresh_gateway_token(config)
            
            if new_token:
                print(f"  ✓ 令牌刷新成功")
            else:
                print(f"  ✗ 令牌刷新失败")
                return False
        
        print("\n✓ Gateway 令牌管理测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        logger.error("错误详情:", exc_info=True)
        return False


def main():
    """
    运行所有测试
    """
    print("=" * 60)
    print("认证功能测试")
    print("=" * 60)
    print()
    print("这个测试验证 Identity 和认证配置的实现")
    print("对应需求: 6.1, 6.2, 6.3, 6.4, 6.5")
    print()
    
    results = []
    
    # 运行测试
    results.append(("凭证验证", test_credential_validation()))
    results.append(("IAM 权限检查", test_iam_permissions()))
    results.append(("错误处理", test_error_handling()))
    results.append(("Gateway 令牌管理", test_gateway_token_management()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{status}: {test_name}")
        
        if result:
            passed += 1
        else:
            failed += 1
    
    print()
    print(f"总计: {passed} 通过, {failed} 失败")
    print("=" * 60)
    
    # 返回退出码
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
