#!/usr/bin/env python3
"""
调试脚本：检查 cognito_response 的结构

这个脚本帮助理解 create_oauth_authorizer_with_cognito 返回的数据结构。
"""

import json
import logging
from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def debug_cognito_response():
    """调试 Cognito 响应结构"""
    try:
        client = GatewayClient(region_name='us-west-2')
        
        # 创建一个测试 Gateway 名称
        test_gateway_name = "DebugTestGateway"
        
        logger.info(f"创建测试 OAuth 配置: {test_gateway_name}")
        cognito_response = client.create_oauth_authorizer_with_cognito(
            gateway_name=test_gateway_name
        )
        
        logger.info("=" * 60)
        logger.info("Cognito Response 结构:")
        logger.info("=" * 60)
        logger.info(json.dumps(cognito_response, indent=2, default=str))
        logger.info("=" * 60)
        
        logger.info("\n可用的键:")
        for key in cognito_response.keys():
            logger.info(f"  - {key}: {type(cognito_response[key])}")
        
        # 尝试访问不同的键
        logger.info("\n尝试访问常见键:")
        
        keys_to_try = [
            'user_pool_id', 'userPoolId', 'UserPoolId',
            'client_info', 'clientInfo', 'ClientInfo',
            'domain', 'Domain',
        ]
        
        for key in keys_to_try:
            if key in cognito_response:
                logger.info(f"  ✓ 找到键: {key}")
                value = cognito_response[key]
                if isinstance(value, dict):
                    logger.info(f"    子键: {list(value.keys())}")
            else:
                logger.info(f"  ✗ 未找到键: {key}")
        
        return cognito_response
        
    except Exception as e:
        logger.error(f"调试失败: {str(e)}", exc_info=True)
        return None


if __name__ == "__main__":
    debug_cognito_response()
