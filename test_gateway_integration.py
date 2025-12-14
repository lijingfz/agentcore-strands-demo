#!/usr/bin/env python3
"""
Gateway 集成测试脚本

这个脚本测试 Gateway 工具发现和调用功能。

使用方法：
    python test_gateway_integration.py

前提条件：
    1. 已运行 setup_gateway.py 创建 Gateway
    2. gateway_config.json 文件存在
    3. MCP 服务器已配置为 Gateway 目标
"""

import os
import sys
import json
import asyncio
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_config_file_exists():
    """测试配置文件是否存在"""
    logger.info("测试 1: 检查配置文件")
    
    config_file = 'gateway_config.json'
    
    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        logger.info("请先运行: python setup_gateway.py")
        return False
    
    logger.info(f"✓ 配置文件存在: {config_file}")
    return True


def test_load_config():
    """测试加载配置"""
    logger.info("测试 2: 加载配置")
    
    try:
        with open('gateway_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 检查必需字段
        required_fields = ['gateway_id', 'gateway_url', 'access_token']
        
        for field in required_fields:
            if field not in config:
                logger.error(f"配置缺少必需字段: {field}")
                return False, None
        
        logger.info(f"✓ 配置加载成功")
        logger.info(f"  Gateway ID: {config['gateway_id']}")
        logger.info(f"  Gateway URL: {config['gateway_url']}")
        
        return True, config
        
    except Exception as e:
        logger.error(f"加载配置失败: {str(e)}", exc_info=True)
        return False, None


async def test_gateway_connection(config):
    """测试 Gateway 连接"""
    logger.info("测试 3: 连接到 Gateway")
    
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        
        gateway_url = config['gateway_url']
        access_token = config['access_token']
        
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        logger.info(f"连接到: {gateway_url}")
        
        async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                logger.info("✓ Gateway 连接成功")
                return True, session
        
    except ImportError:
        logger.error("未找到 mcp 库")
        logger.info("请运行: pip install mcp")
        return False, None
        
    except Exception as e:
        logger.error(f"连接 Gateway 失败: {str(e)}", exc_info=True)
        return False, None


async def test_list_tools(config):
    """测试工具列表"""
    logger.info("测试 4: 列出 Gateway 工具")
    
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        
        gateway_url = config['gateway_url']
        access_token = config['access_token']
        
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                tools_response = await session.list_tools()
                tools = tools_response.tools if hasattr(tools_response, 'tools') else []
                
                if not tools:
                    logger.warning("未发现任何工具")
                    logger.info("请确保已添加 MCP 服务器目标到 Gateway")
                    return False, []
                
                logger.info(f"✓ 发现 {len(tools)} 个工具:")
                
                for tool in tools:
                    logger.info(f"  - {tool.name}: {tool.description}")
                
                return True, tools
        
    except Exception as e:
        logger.error(f"列出工具失败: {str(e)}", exc_info=True)
        return False, []


async def test_call_tool(config, tool_name, arguments):
    """测试工具调用"""
    logger.info(f"测试 5: 调用工具 '{tool_name}'")
    
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        
        gateway_url = config['gateway_url']
        access_token = config['access_token']
        
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        logger.info(f"参数: {arguments}")
        
        async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                result = await session.call_tool(tool_name, arguments)
                
                # 提取结果文本
                if hasattr(result, 'content') and len(result.content) > 0:
                    content = result.content[0]
                    if hasattr(content, 'text'):
                        response_text = content.text
                    else:
                        response_text = str(content)
                else:
                    response_text = str(result)
                
                logger.info(f"✓ 工具调用成功")
                logger.info(f"结果:\n{response_text}")
                
                return True, response_text
        
    except Exception as e:
        logger.error(f"调用工具失败: {str(e)}", exc_info=True)
        return False, None


async def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("Gateway 集成测试")
    print("=" * 60)
    print()
    
    # 测试 1: 配置文件
    if not test_config_file_exists():
        print("\n测试失败：配置文件不存在")
        return False
    
    print()
    
    # 测试 2: 加载配置
    success, config = test_load_config()
    if not success:
        print("\n测试失败：无法加载配置")
        return False
    
    print()
    
    # 测试 3: 连接 Gateway
    success, _ = await test_gateway_connection(config)
    if not success:
        print("\n测试失败：无法连接到 Gateway")
        return False
    
    print()
    
    # 测试 4: 列出工具
    success, tools = await test_list_tools(config)
    if not success:
        print("\n测试失败：无法列出工具")
        return False
    
    print()
    
    # 测试 5: 调用工具（如果有工具）
    if tools:
        # 测试 get_weather 工具
        weather_tool = next((t for t in tools if t.name == 'get_weather'), None)
        
        if weather_tool:
            success, _ = await test_call_tool(
                config,
                'get_weather',
                {'city': '北京'}
            )
            
            if not success:
                print("\n测试失败：无法调用 get_weather 工具")
                return False
        else:
            logger.warning("未找到 get_weather 工具，跳过工具调用测试")
    
    print()
    print("=" * 60)
    print("所有测试通过！✓")
    print("=" * 60)
    print()
    print("Gateway 集成正常工作")
    print("现在可以在 agent.py 中使用 Gateway 工具")
    print()
    
    return True


def main():
    """主函数"""
    try:
        # 运行异步测试
        success = asyncio.run(run_tests())
        
        if success:
            sys.exit(0)
        else:
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n测试已取消")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"测试失败: {str(e)}", exc_info=True)
        print(f"\n错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
