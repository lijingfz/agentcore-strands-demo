#!/usr/bin/env python3
"""
测试 Cognito 响应格式

这个脚本帮助理解正确的 authorizer_config 格式。
"""

import json
import logging
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def test_cognito_format():
    """测试 Cognito 格式"""
    try:
        client = GatewayClient(region_name='us-west-2')
        
        # 创建 OAuth 配置
        logger.info("创建 OAuth 配置...")
        cognito_response = client.create_oauth_authorizer_with_cognito(
            gateway_name="TestFormatGateway"
        )
        
        logger.info("\n" + "=" * 60)
        logger.info("Cognito Response:")
        logger.info("=" * 60)
        logger.info(json.dumps(cognito_response, indent=2, default=str))
        logger.info("=" * 60)
        
        # 检查是否有 customJWTAuthorizer
        if 'customJWTAuthorizer' in cognito_response:
            logger.info("\n✓ 找到 customJWTAuthorizer")
            logger.info(json.dumps(cognito_response['customJWTAuthorizer'], indent=2, default=str))
        else:
            logger.info("\n✗ 未找到 customJWTAuthorizer")
            logger.info("可用的键: " + ", ".join(cognito_response.keys()))
        
    except Exception as e:
        logger.error(f"测试失败: {str(e)}", exc_info=True)


if __name__ == "__main__":
    test_cognito_format()
