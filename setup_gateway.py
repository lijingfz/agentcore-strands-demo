#!/usr/bin/env python3
"""
AgentCore Gateway 设置脚本

这个脚本用于创建和配置 AgentCore Gateway，将天气查询 MCP 服务器注册为代理工具。

Gateway 的作用：
- 将外部 API 或 MCP 服务器转换为代理工具
- 提供 OAuth 认证和访问控制
- 支持工具发现和调用

使用方法：
    python setup_gateway.py

环境变量：
    AWS_REGION: AWS 区域（默认：us-west-2）
    GATEWAY_NAME: Gateway 名称（默认：WeatherGateway）
"""

import os
import sys
import json
import logging
from typing import Dict, Any

try:
    from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient
except ImportError:
    print("错误：未找到 bedrock-agentcore-starter-toolkit 库")
    print("请运行：pip install bedrock-agentcore-starter-toolkit")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')
GATEWAY_NAME = os.getenv('GATEWAY_NAME', 'WeatherGateway')
CONFIG_FILE = 'gateway_config.json'


def create_gateway() -> Dict[str, Any]:
    """
    创建 AgentCore Gateway
    
    Gateway 将 MCP 服务器暴露为代理工具。
    
    Returns:
        Gateway 配置信息
    """
    logger.info(f"创建 Gateway: {GATEWAY_NAME}")
    logger.info(f"AWS 区域: {AWS_REGION}")
    
    try:
        # 初始化 Gateway 客户端
        client = GatewayClient(region_name=AWS_REGION)
        
        # 创建 OAuth 认证配置（使用 Cognito）
        logger.info("创建 OAuth 认证配置...")
        cognito_response = client.create_oauth_authorizer_with_cognito(
            gateway_name=GATEWAY_NAME
        )
        
        logger.info("OAuth 认证配置创建成功")
        
        # 提取 client_info
        # cognito_response 结构：
        # {
        #   "authorizer_config": { "customJWTAuthorizer": {...} },
        #   "client_info": { "client_id", "client_secret", "user_pool_id", ... }
        # }
        client_info = cognito_response.get('client_info', {})
        
        user_pool_id = client_info.get('user_pool_id')
        client_id = client_info.get('client_id')
        
        if user_pool_id:
            logger.info(f"User Pool ID: {user_pool_id}")
        if client_id:
            logger.info(f"Client ID: {client_id}")
        
        # 创建 MCP Gateway
        logger.info("创建 MCP Gateway...")
        
        # 从 cognito_response 中提取正确的 authorizer_config
        # cognito_response 包含两个键：
        # - authorizer_config: 包含 customJWTAuthorizer 的配置
        # - client_info: 包含客户端凭证
        
        # 提取 authorizer_config（包含 customJWTAuthorizer）
        authorizer_config = cognito_response.get('authorizer_config', cognito_response)
        
        gateway = client.create_mcp_gateway(
            name=GATEWAY_NAME,
            role_arn=None,  # 自动创建 IAM 角色
            authorizer_config=authorizer_config,
            enable_semantic_search=True  # 启用语义搜索
        )
        
        logger.info("Gateway 创建成功")
        logger.info(f"Gateway ID: {gateway.get('gateway_id', 'N/A')}")
        logger.info(f"Gateway URL: {gateway.get('gateway_url', 'N/A')}")
        
        # 获取访问令牌
        logger.info("获取访问令牌...")
        
        # 提取 client_info
        client_info = cognito_response.get('client_info', {})
        
        access_token = client.get_access_token_for_cognito(client_info)
        
        logger.info("访问令牌获取成功")
        
        # 提取配置信息
        # cognito_response 结构：
        # {
        #   "authorizer_config": { "customJWTAuthorizer": {...} },
        #   "client_info": { "client_id", "client_secret", "user_pool_id", ... }
        # }
        
        user_pool_id = client_info.get('user_pool_id', 'N/A')
        client_id = client_info.get('client_id', 'N/A')
        client_secret = client_info.get('client_secret', 'N/A')
        
        # 构造配置信息
        config = {
            "gateway_name": GATEWAY_NAME,
            "gateway_id": gateway.get('gateway_id'),
            "gateway_url": gateway.get('gateway_url'),
            "region": AWS_REGION,
            "cognito": {
                "user_pool_id": user_pool_id,
                "client_id": client_id,
                "client_secret": client_secret
            },
            "access_token": access_token,
            "targets": []
        }
        
        return config
        
    except Exception as e:
        logger.error(f"创建 Gateway 失败: {str(e)}", exc_info=True)
        raise


def add_mcp_target(config: Dict[str, Any], target_type: str = "stdio") -> Dict[str, Any]:
    """
    添加 MCP 服务器目标到 Gateway
    
    Args:
        config: Gateway 配置
        target_type: 目标类型（stdio 或 lambda）
    
    Returns:
        更新后的配置
    """
    logger.info(f"添加 MCP 服务器目标，类型: {target_type}")
    
    try:
        client = GatewayClient(region_name=AWS_REGION)
        
        # 根据目标类型构造 payload
        if target_type == "stdio":
            # 使用 stdio 方式运行本地 MCP 服务器
            # 这适用于开发和测试
            target_payload = {
                "command": "python",
                "args": ["weather_mcp_server.py"],
                "env": {}
            }
            
            logger.info("使用 stdio 方式连接本地 MCP 服务器")
            logger.info(f"命令: python weather_mcp_server.py")
            
        elif target_type == "lambda":
            # 使用 Lambda 托管 MCP 服务器
            # 这适用于生产环境
            lambda_arn = os.getenv('WEATHER_MCP_LAMBDA_ARN')
            
            if not lambda_arn:
                logger.error("错误：未设置 WEATHER_MCP_LAMBDA_ARN 环境变量")
                logger.info("请先部署 MCP 服务器到 Lambda，然后设置环境变量")
                logger.info("或使用 stdio 模式进行本地测试")
                raise ValueError("缺少 WEATHER_MCP_LAMBDA_ARN 环境变量")
            
            target_payload = {
                "lambdaArn": lambda_arn
            }
            
            logger.info(f"使用 Lambda 托管 MCP 服务器: {lambda_arn}")
        
        else:
            raise ValueError(f"不支持的目标类型: {target_type}")
        
        # 添加目标到 Gateway
        # 注意：Gateway 客户端的 API 可能需要 gateway 对象
        # 这里我们使用配置中的信息重新构造
        gateway_info = {
            "gateway_id": config["gateway_id"],
            "gateway_url": config["gateway_url"],
            "name": config["gateway_name"]
        }
        
        logger.info("正在添加目标到 Gateway...")
        target = client.create_mcp_gateway_target(
            gateway=gateway_info,
            name="WeatherMCPServer",
            target_type=target_type,
            target_payload=target_payload
        )
        
        logger.info("MCP 服务器目标添加成功")
        logger.info(f"目标 ID: {target.get('target_id', 'N/A')}")
        
        # 更新配置
        config["targets"].append({
            "name": "WeatherMCPServer",
            "type": target_type,
            "target_id": target.get('target_id'),
            "payload": target_payload
        })
        
        return config
        
    except Exception as e:
        logger.error(f"添加 MCP 目标失败: {str(e)}", exc_info=True)
        raise


def save_config(config: Dict[str, Any]) -> None:
    """
    保存 Gateway 配置到文件
    
    Args:
        config: Gateway 配置
    """
    logger.info(f"保存配置到 {CONFIG_FILE}")
    
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info("配置保存成功")
        
    except Exception as e:
        logger.error(f"保存配置失败: {str(e)}", exc_info=True)
        raise


def load_config() -> Dict[str, Any]:
    """
    从文件加载 Gateway 配置
    
    Returns:
        Gateway 配置，如果文件不存在则返回 None
    """
    if not os.path.exists(CONFIG_FILE):
        return None
    
    logger.info(f"从 {CONFIG_FILE} 加载配置")
    
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        logger.info("配置加载成功")
        return config
        
    except Exception as e:
        logger.error(f"加载配置失败: {str(e)}", exc_info=True)
        return None


def main():
    """
    主函数
    """
    print("=" * 60)
    print("AgentCore Gateway 设置")
    print("=" * 60)
    print(f"AWS 区域: {AWS_REGION}")
    print(f"Gateway 名称: {GATEWAY_NAME}")
    print("=" * 60)
    print()
    
    # 检查是否已有配置
    existing_config = load_config()
    
    if existing_config:
        print(f"发现现有配置文件: {CONFIG_FILE}")
        print(f"Gateway ID: {existing_config.get('gateway_id', 'N/A')}")
        print(f"Gateway URL: {existing_config.get('gateway_url', 'N/A')}")
        print()
        
        response = input("是否使用现有配置？(y/n): ").strip().lower()
        
        if response == 'y':
            config = existing_config
            print("使用现有配置")
        else:
            print("创建新的 Gateway...")
            config = create_gateway()
            save_config(config)
    else:
        print("未找到现有配置，创建新的 Gateway...")
        config = create_gateway()
        save_config(config)
    
    print()
    print("=" * 60)
    print("Gateway 创建成功！")
    print("=" * 60)
    print(f"Gateway ID: {config['gateway_id']}")
    print(f"Gateway URL: {config['gateway_url']}")
    print(f"配置文件: {CONFIG_FILE}")
    print("=" * 60)
    print()
    
    # 询问是否添加 MCP 目标
    print("现在需要添加 MCP 服务器目标")
    print()
    print("选项：")
    print("1. stdio - 使用本地 MCP 服务器（推荐用于开发和测试）")
    print("2. lambda - 使用 Lambda 托管的 MCP 服务器（推荐用于生产）")
    print("3. 跳过 - 稍后手动添加")
    print()
    
    choice = input("请选择 (1/2/3): ").strip()
    
    if choice == '1':
        print("\n添加 stdio 目标...")
        config = add_mcp_target(config, target_type="stdio")
        save_config(config)
        print("stdio 目标添加成功！")
        
    elif choice == '2':
        print("\n添加 Lambda 目标...")
        print("请确保已设置 WEATHER_MCP_LAMBDA_ARN 环境变量")
        
        try:
            config = add_mcp_target(config, target_type="lambda")
            save_config(config)
            print("Lambda 目标添加成功！")
        except ValueError as e:
            print(f"\n错误: {str(e)}")
            print("请设置环境变量后重新运行此脚本")
            
    else:
        print("\n跳过添加目标")
        print("您可以稍后使用 GatewayClient.create_mcp_gateway_target() 手动添加")
    
    print()
    print("=" * 60)
    print("设置完成！")
    print("=" * 60)
    print()
    print("下一步：")
    print("1. 查看配置文件：cat gateway_config.json")
    print("2. 在 agent.py 中集成 Gateway 工具")
    print("3. 运行代理测试 Gateway 功能")
    print()
    print("环境变量设置：")
    print(f"export GATEWAY_ID={config['gateway_id']}")
    print(f"export GATEWAY_URL={config['gateway_url']}")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(0)
    except Exception as e:
        logger.error(f"设置失败: {str(e)}", exc_info=True)
        print(f"\n错误: {str(e)}")
        print("请查看日志了解详细信息")
        sys.exit(1)
