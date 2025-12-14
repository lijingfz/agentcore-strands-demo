#!/usr/bin/env python3
"""
检索现有的 AgentCore Gateway 并生成配置文件

这个脚本用于检索已存在的 Gateway 并生成 gateway_config.json 文件。
"""

import os
import sys
import json
import logging

try:
    import boto3
    from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient
except ImportError as e:
    print(f"错误：缺少必需的库: {e}")
    print("请运行：pip install boto3 bedrock-agentcore-starter-toolkit")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')
GATEWAY_NAME = os.getenv('GATEWAY_NAME', 'WeatherGateway')
CONFIG_FILE = 'gateway_config.json'


def get_gateway_by_name(name):
    """根据名称获取 Gateway（使用 GatewayClient）"""
    logger.info(f"查找 Gateway: {name}")
    
    try:
        client = GatewayClient(region_name=AWS_REGION)
        
        # 使用 GatewayClient 的 get_gateway 方法
        # 由于我们知道 Gateway 名称，直接尝试获取
        gateway_client = client.client
        
        # 尝试通过名称获取 Gateway
        # 注意：boto3 API 可能需要 gateway_id，但我们可以尝试列出所有 Gateway
        try:
            response = gateway_client.list_gateways()
            gateways = response.get('gateways', [])
            
            logger.info(f"找到 {len(gateways)} 个 Gateway")
            
            for gw in gateways:
                logger.info(f"  - {gw.get('name')} (ID: {gw.get('gatewayId')})")
                if gw.get('name') == name:
                    logger.info(f"找到 Gateway: {name}")
                    return gw
            
            logger.warning(f"未找到名为 '{name}' 的 Gateway")
            return None
            
        except AttributeError:
            # 如果 list_gateways 不存在，尝试直接使用 get_gateway
            logger.warning("list_gateways API 不可用，尝试直接获取...")
            # 假设 Gateway ID 可以从名称推导或已知
            # 这里我们返回 None，让用户手动提供 Gateway ID
            return None
        
    except Exception as e:
        logger.error(f"获取 Gateway 失败: {str(e)}")
        raise


def get_gateway_details(gateway_id):
    """获取 Gateway 详细信息"""
    logger.info(f"获取 Gateway 详细信息: {gateway_id}")
    
    try:
        client = GatewayClient(region_name=AWS_REGION)
        gateway_client = client.client
        
        response = gateway_client.get_gateway(gatewayId=gateway_id)
        gateway = response.get('gateway', {})
        
        logger.info("Gateway 详细信息获取成功")
        
        return gateway
        
    except Exception as e:
        logger.error(f"获取 Gateway 详细信息失败: {str(e)}")
        raise


def create_cognito_config_for_existing_gateway(gateway):
    """为现有 Gateway 创建新的 Cognito 配置"""
    logger.info("为现有 Gateway 创建新的 Cognito 配置...")
    
    try:
        client = GatewayClient(region_name=AWS_REGION)
        
        # 创建新的 OAuth 认证配置
        cognito_response = client.create_oauth_authorizer_with_cognito(
            gateway_name=GATEWAY_NAME
        )
        
        logger.info("Cognito 配置创建成功")
        
        # 提取 client_info
        client_info = cognito_response.get('client_info', {})
        
        # 获取访问令牌
        access_token = client.get_access_token_for_cognito(client_info)
        
        return {
            "client_info": client_info,
            "access_token": access_token
        }
        
    except Exception as e:
        logger.error(f"创建 Cognito 配置失败: {str(e)}")
        raise


def generate_config(gateway, cognito_config):
    """生成配置文件"""
    logger.info("生成配置文件...")
    
    try:
        client_info = cognito_config.get('client_info', {})
        
        config = {
            "gateway_name": gateway.get('name'),
            "gateway_id": gateway.get('gatewayId'),
            "gateway_url": gateway.get('gatewayUrl'),
            "region": AWS_REGION,
            "cognito": {
                "user_pool_id": client_info.get('user_pool_id', 'N/A'),
                "client_id": client_info.get('client_id', 'N/A'),
                "client_secret": client_info.get('client_secret', 'N/A')
            },
            "access_token": cognito_config.get('access_token'),
            "targets": []
        }
        
        # 保存配置
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info(f"配置文件已保存到: {CONFIG_FILE}")
        
        return config
        
    except Exception as e:
        logger.error(f"生成配置文件失败: {str(e)}")
        raise


def main():
    """主函数"""
    print("=" * 60)
    print("检索现有 AgentCore Gateway")
    print("=" * 60)
    print(f"AWS 区域: {AWS_REGION}")
    print(f"Gateway 名称: {GATEWAY_NAME}")
    print("=" * 60)
    print()
    
    try:
        # 查找 Gateway
        gateway_summary = get_gateway_by_name(GATEWAY_NAME)
        
        if not gateway_summary:
            print(f"\n错误：未找到名为 '{GATEWAY_NAME}' 的 Gateway")
            print("\n可用的 Gateway:")
            list_gateways()
            sys.exit(1)
        
        # 获取详细信息
        gateway = get_gateway_details(gateway_summary['gatewayId'])
        
        print(f"\n找到 Gateway:")
        print(f"  名称: {gateway.get('name')}")
        print(f"  ID: {gateway.get('gatewayId')}")
        print(f"  URL: {gateway.get('gatewayUrl')}")
        print(f"  状态: {gateway.get('status')}")
        print()
        
        # 创建 Cognito 配置
        print("创建新的 Cognito 认证配置...")
        cognito_config = create_cognito_config_for_existing_gateway(gateway)
        print("✓ Cognito 配置创建成功")
        print()
        
        # 生成配置文件
        config = generate_config(gateway, cognito_config)
        
        print("=" * 60)
        print("配置文件生成成功！")
        print("=" * 60)
        print(f"Gateway ID: {config['gateway_id']}")
        print(f"Gateway URL: {config['gateway_url']}")
        print(f"配置文件: {CONFIG_FILE}")
        print("=" * 60)
        print()
        print("下一步：")
        print("1. 查看配置文件：cat gateway_config.json")
        print("2. 运行测试：pytest test_gateway_property.py -v")
        print()
        
    except Exception as e:
        logger.error(f"操作失败: {str(e)}", exc_info=True)
        print(f"\n错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(0)
