#!/usr/bin/env python3
"""
简单的 Gateway 创建测试

测试 Gateway 创建的最小流程。
"""

import logging
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_gateway_creation():
    """测试 Gateway 创建"""
    try:
        client = GatewayClient(region_name='us-west-2')
        
        # 步骤 1: 创建 OAuth 配置
        logger.info("步骤 1: 创建 OAuth 配置...")
        cognito_response = client.create_oauth_authorizer_with_cognito(
            gateway_name="SimpleTestGateway"
        )
        
        logger.info("✓ OAuth 配置创建成功")
        logger.info(f"  可用的键: {list(cognito_response.keys())}")
        
        # 步骤 2: 提取 authorizer_config
        logger.info("\n步骤 2: 提取 authorizer_config...")
        authorizer_config = cognito_response.get('authorizer_config')
        
        if authorizer_config:
            logger.info("✓ 找到 authorizer_config")
            logger.info(f"  包含的键: {list(authorizer_config.keys())}")
        else:
            logger.error("✗ 未找到 authorizer_config")
            return False
        
        # 步骤 3: 创建 Gateway
        logger.info("\n步骤 3: 创建 Gateway...")
        gateway = client.create_mcp_gateway(
            name="SimpleTestGateway",
            role_arn=None,
            authorizer_config=authorizer_config,
            enable_semantic_search=True
        )
        
        logger.info("✓ Gateway 创建成功")
        logger.info(f"  Gateway ID: {gateway.get('gateway_id')}")
        logger.info(f"  Gateway URL: {gateway.get('gateway_url')}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ 测试失败: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    success = test_gateway_creation()
    
    if success:
        print("\n✓ Gateway 创建测试通过")
    else:
        print("\n✗ Gateway 创建测试失败")
