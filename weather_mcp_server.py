#!/usr/bin/env python3
"""
天气查询 MCP 服务器

这是一个简单的 MCP (Model Context Protocol) 服务器，提供天气查询功能。
用于演示如何通过 AgentCore Gateway 将外部 API 暴露为代理工具。

提供的工具：
1. get_weather - 获取指定城市的当前天气
2. get_forecast - 获取指定城市的未来天气预报

注意：这个服务器使用模拟数据，不调用真实的天气 API。
在生产环境中，可以替换为真实的天气 API（如 OpenWeatherMap）。
"""

import asyncio
import logging
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建 MCP 服务器实例
app = Server("weather-mcp-server")

# 模拟天气数据
# 在真实场景中，这些数据应该从天气 API 获取
WEATHER_CONDITIONS = [
    "晴天", "多云", "阴天", "小雨", "中雨", "大雨", 
    "雷阵雨", "小雪", "中雪", "大雪", "雾", "霾"
]

CITIES_DATA = {
    "北京": {"lat": 39.9, "lon": 116.4, "timezone": "Asia/Shanghai"},
    "上海": {"lat": 31.2, "lon": 121.5, "timezone": "Asia/Shanghai"},
    "广州": {"lat": 23.1, "lon": 113.3, "timezone": "Asia/Shanghai"},
    "深圳": {"lat": 22.5, "lon": 114.1, "timezone": "Asia/Shanghai"},
    "成都": {"lat": 30.7, "lon": 104.1, "timezone": "Asia/Shanghai"},
    "杭州": {"lat": 30.3, "lon": 120.2, "timezone": "Asia/Shanghai"},
    "西安": {"lat": 34.3, "lon": 108.9, "timezone": "Asia/Shanghai"},
    "重庆": {"lat": 29.6, "lon": 106.5, "timezone": "Asia/Shanghai"},
    "武汉": {"lat": 30.6, "lon": 114.3, "timezone": "Asia/Shanghai"},
    "南京": {"lat": 32.1, "lon": 118.8, "timezone": "Asia/Shanghai"},
}


def generate_mock_weather(city: str) -> Dict[str, Any]:
    """
    生成模拟的天气数据
    
    Args:
        city: 城市名称
    
    Returns:
        包含天气信息的字典
    """
    # 使用城市名称作为随机种子，确保同一城市在短时间内返回相同的天气
    # 这样可以模拟真实天气 API 的行为
    seed = hash(city + datetime.now().strftime("%Y%m%d%H"))
    random.seed(seed)
    
    # 生成随机天气数据
    temperature = random.randint(-10, 35)  # 温度范围：-10°C 到 35°C
    humidity = random.randint(30, 90)  # 湿度范围：30% 到 90%
    condition = random.choice(WEATHER_CONDITIONS)
    wind_speed = random.randint(0, 30)  # 风速：0-30 km/h
    
    return {
        "city": city,
        "temperature": temperature,
        "condition": condition,
        "humidity": humidity,
        "wind_speed": wind_speed,
        "timestamp": datetime.now().isoformat()
    }


def generate_mock_forecast(city: str, days: int = 3) -> List[Dict[str, Any]]:
    """
    生成模拟的天气预报数据
    
    Args:
        city: 城市名称
        days: 预报天数（默认 3 天）
    
    Returns:
        包含未来天气预报的列表
    """
    forecast = []
    
    for i in range(1, days + 1):
        # 使用日期作为随机种子
        date = datetime.now() + timedelta(days=i)
        seed = hash(city + date.strftime("%Y%m%d"))
        random.seed(seed)
        
        # 生成随机天气数据
        temp_high = random.randint(15, 35)
        temp_low = random.randint(-5, temp_high - 5)
        condition = random.choice(WEATHER_CONDITIONS)
        
        forecast.append({
            "date": date.strftime("%Y-%m-%d"),
            "day_of_week": date.strftime("%A"),
            "condition": condition,
            "temperature_high": temp_high,
            "temperature_low": temp_low,
            "precipitation_chance": random.randint(0, 100)
        })
    
    return forecast


@app.list_tools()
async def list_tools() -> List[Tool]:
    """
    列出 MCP 服务器提供的所有工具
    
    这个函数由 MCP 协议调用，返回工具定义列表。
    AgentCore Gateway 会使用这些定义来暴露工具给代理。
    
    Returns:
        工具定义列表
    """
    logger.info("列出可用工具")
    
    return [
        Tool(
            name="get_weather",
            description="获取指定城市的当前天气信息，包括温度、天气状况、湿度和风速",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称（例如：北京、上海、广州）"
                    }
                },
                "required": ["city"]
            }
        ),
        Tool(
            name="get_forecast",
            description="获取指定城市的未来天气预报，包括未来几天的天气状况和温度范围",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称（例如：北京、上海、广州）"
                    },
                    "days": {
                        "type": "integer",
                        "description": "预报天数（1-7 天，默认 3 天）",
                        "minimum": 1,
                        "maximum": 7,
                        "default": 3
                    }
                },
                "required": ["city"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> List[TextContent]:
    """
    调用指定的工具
    
    这个函数由 MCP 协议调用，执行工具逻辑并返回结果。
    
    Args:
        name: 工具名称
        arguments: 工具参数（字典）
    
    Returns:
        工具执行结果（文本内容列表）
    """
    logger.info(f"调用工具: {name}, 参数: {arguments}")
    
    try:
        if name == "get_weather":
            # 获取当前天气
            city = arguments.get("city")
            
            if not city:
                return [TextContent(
                    type="text",
                    text="错误：缺少必需参数 'city'"
                )]
            
            # 检查城市是否在支持列表中
            if city not in CITIES_DATA:
                # 即使不在列表中，也生成模拟数据
                logger.warning(f"城市 '{city}' 不在预定义列表中，使用模拟数据")
            
            # 生成天气数据
            weather = generate_mock_weather(city)
            
            # 格式化响应
            response = f"""
{weather['city']} 当前天气：

🌡️ 温度：{weather['temperature']}°C
☁️ 天气：{weather['condition']}
💧 湿度：{weather['humidity']}%
💨 风速：{weather['wind_speed']} km/h

更新时间：{weather['timestamp']}
            """.strip()
            
            logger.info(f"成功获取 {city} 的天气信息")
            
            return [TextContent(
                type="text",
                text=response
            )]
        
        elif name == "get_forecast":
            # 获取天气预报
            city = arguments.get("city")
            days = arguments.get("days", 3)
            
            if not city:
                return [TextContent(
                    type="text",
                    text="错误：缺少必需参数 'city'"
                )]
            
            # 验证天数范围
            if not isinstance(days, int) or days < 1 or days > 7:
                days = 3
                logger.warning(f"天数参数无效，使用默认值 3")
            
            # 检查城市是否在支持列表中
            if city not in CITIES_DATA:
                logger.warning(f"城市 '{city}' 不在预定义列表中，使用模拟数据")
            
            # 生成预报数据
            forecast = generate_mock_forecast(city, days)
            
            # 格式化响应
            response_lines = [f"{city} 未来 {days} 天天气预报：\n"]
            
            for day_forecast in forecast:
                response_lines.append(
                    f"📅 {day_forecast['date']} ({day_forecast['day_of_week']})\n"
                    f"   天气：{day_forecast['condition']}\n"
                    f"   温度：{day_forecast['temperature_low']}°C - {day_forecast['temperature_high']}°C\n"
                    f"   降水概率：{day_forecast['precipitation_chance']}%\n"
                )
            
            response = "\n".join(response_lines)
            
            logger.info(f"成功获取 {city} 的 {days} 天天气预报")
            
            return [TextContent(
                type="text",
                text=response
            )]
        
        else:
            # 未知工具
            error_msg = f"错误：未知工具 '{name}'"
            logger.error(error_msg)
            
            return [TextContent(
                type="text",
                text=error_msg
            )]
    
    except Exception as e:
        # 错误处理
        error_msg = f"执行工具 '{name}' 时发生错误：{str(e)}"
        logger.error(error_msg, exc_info=True)
        
        return [TextContent(
            type="text",
            text=error_msg
        )]


async def main():
    """
    主函数：启动 MCP 服务器
    
    服务器通过标准输入/输出（stdio）与客户端通信。
    这是 MCP 协议的标准通信方式。
    """
    logger.info("启动天气查询 MCP 服务器")
    logger.info("服务器通过 stdio 通信")
    
    # 使用 stdio 传输启动服务器
    async with stdio_server() as (read_stream, write_stream):
        logger.info("MCP 服务器已启动，等待连接...")
        
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    # 运行服务器
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("服务器已停止")
    except Exception as e:
        logger.error(f"服务器运行时发生错误: {str(e)}", exc_info=True)
        raise
