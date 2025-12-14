#!/usr/bin/env python3
"""
天气查询 MCP 服务器测试脚本

这个脚本用于测试天气查询 MCP 服务器的功能。
它会启动服务器并测试两个工具：get_weather 和 get_forecast。

使用方法：
    python test_weather_mcp.py
"""

import asyncio
import json
import logging
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp import ClientSession

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_weather_server():
    """
    测试天气查询 MCP 服务器
    
    这个函数会：
    1. 启动 MCP 服务器（作为子进程）
    2. 连接到服务器
    3. 列出可用工具
    4. 测试 get_weather 工具
    5. 测试 get_forecast 工具
    """
    logger.info("=" * 60)
    logger.info("开始测试天气查询 MCP 服务器")
    logger.info("=" * 60)
    
    # 启动 MCP 服务器作为子进程
    # stdio_client 会自动管理服务器进程的生命周期
    server_params = StdioServerParameters(
        command="python",
        args=["weather_mcp_server.py"]
    )
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                # 初始化会话
                logger.info("\n1. 初始化 MCP 会话...")
                await session.initialize()
                logger.info("✓ 会话初始化成功")
                
                # 列出可用工具
                logger.info("\n2. 列出可用工具...")
                tools = await session.list_tools()
                logger.info(f"✓ 找到 {len(tools.tools)} 个工具：")
                
                for tool in tools.tools:
                    logger.info(f"   - {tool.name}: {tool.description}")
                
                # 测试 get_weather 工具
                logger.info("\n3. 测试 get_weather 工具...")
                logger.info("   查询：北京的当前天气")
                
                weather_result = await session.call_tool(
                    "get_weather",
                    arguments={"city": "北京"}
                )
                
                logger.info("✓ get_weather 调用成功")
                logger.info("\n响应内容：")
                for content in weather_result.content:
                    if hasattr(content, 'text'):
                        print(content.text)
                
                # 测试 get_forecast 工具
                logger.info("\n4. 测试 get_forecast 工具...")
                logger.info("   查询：上海未来 5 天的天气预报")
                
                forecast_result = await session.call_tool(
                    "get_forecast",
                    arguments={"city": "上海", "days": 5}
                )
                
                logger.info("✓ get_forecast 调用成功")
                logger.info("\n响应内容：")
                for content in forecast_result.content:
                    if hasattr(content, 'text'):
                        print(content.text)
                
                # 测试错误处理：缺少必需参数
                logger.info("\n5. 测试错误处理（缺少必需参数）...")
                
                try:
                    error_result = await session.call_tool(
                        "get_weather",
                        arguments={}
                    )
                    
                    logger.info("✓ 错误处理正常")
                    logger.info("\n响应内容：")
                    for content in error_result.content:
                        if hasattr(content, 'text'):
                            print(content.text)
                except Exception as e:
                    logger.error(f"✗ 错误处理测试失败: {str(e)}")
                
                # 测试不在列表中的城市
                logger.info("\n6. 测试不在预定义列表中的城市...")
                logger.info("   查询：纽约的当前天气")
                
                unknown_city_result = await session.call_tool(
                    "get_weather",
                    arguments={"city": "纽约"}
                )
                
                logger.info("✓ 未知城市处理正常（使用模拟数据）")
                logger.info("\n响应内容：")
                for content in unknown_city_result.content:
                    if hasattr(content, 'text'):
                        print(content.text)
                
                logger.info("\n" + "=" * 60)
                logger.info("所有测试完成！")
                logger.info("=" * 60)
    
    except Exception as e:
        logger.error(f"\n测试过程中发生错误: {str(e)}", exc_info=True)
        raise


async def interactive_test():
    """
    交互式测试模式
    
    允许用户手动输入城市名称来测试服务器。
    """
    logger.info("=" * 60)
    logger.info("天气查询 MCP 服务器 - 交互式测试")
    logger.info("=" * 60)
    logger.info("输入 'quit' 退出\n")
    
    server_params = StdioServerParameters(
        command="python",
        args=["weather_mcp_server.py"]
    )
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                # 初始化会话
                await session.initialize()
                logger.info("✓ MCP 服务器已连接\n")
                
                while True:
                    try:
                        # 获取用户输入
                        print("\n选择操作：")
                        print("1. 查询当前天气")
                        print("2. 查询天气预报")
                        print("3. 退出")
                        
                        choice = input("\n请选择 (1-3): ").strip()
                        
                        if choice == "3" or choice.lower() == "quit":
                            print("\n再见！")
                            break
                        
                        elif choice == "1":
                            # 查询当前天气
                            city = input("请输入城市名称: ").strip()
                            
                            if not city:
                                print("城市名称不能为空")
                                continue
                            
                            result = await session.call_tool(
                                "get_weather",
                                arguments={"city": city}
                            )
                            
                            print("\n" + "=" * 40)
                            for content in result.content:
                                if hasattr(content, 'text'):
                                    print(content.text)
                            print("=" * 40)
                        
                        elif choice == "2":
                            # 查询天气预报
                            city = input("请输入城市名称: ").strip()
                            
                            if not city:
                                print("城市名称不能为空")
                                continue
                            
                            days_input = input("请输入预报天数 (1-7，默认 3): ").strip()
                            
                            try:
                                days = int(days_input) if days_input else 3
                            except ValueError:
                                days = 3
                                print("无效的天数，使用默认值 3")
                            
                            result = await session.call_tool(
                                "get_forecast",
                                arguments={"city": city, "days": days}
                            )
                            
                            print("\n" + "=" * 40)
                            for content in result.content:
                                if hasattr(content, 'text'):
                                    print(content.text)
                            print("=" * 40)
                        
                        else:
                            print("无效的选择，请输入 1-3")
                    
                    except KeyboardInterrupt:
                        print("\n\n再见！")
                        break
                    except Exception as e:
                        logger.error(f"操作失败: {str(e)}")
    
    except Exception as e:
        logger.error(f"连接服务器失败: {str(e)}", exc_info=True)
        raise


def main():
    """
    主函数：选择测试模式
    """
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        # 交互式模式
        asyncio.run(interactive_test())
    else:
        # 自动测试模式
        asyncio.run(test_weather_server())


if __name__ == "__main__":
    main()
