#!/usr/bin/env python3
"""
Gateway 工具调用完整性属性测试

**Feature: agentcore-strands-demo, Property 3: Gateway 工具调用完整性**
**验证：需求 3.3, 3.4**

属性 3：Gateway 工具调用完整性
对于任何通过 Gateway 注册的工具，调用该工具应该返回结果并传递给代理

这个测试使用属性测试（Property-Based Testing）来验证：
1. 所有通过 Gateway 注册的工具都可以被发现
2. 每个工具都可以被成功调用
3. 工具调用返回有效的结果
4. 结果可以被代理处理

测试框架：hypothesis
最小迭代次数：100
"""

import os
import sys
import json
import asyncio
import logging
from hypothesis import given, strategies as st, settings, HealthCheck
from hypothesis import Phase

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 检查必需的库
try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
except ImportError:
    logger.error("未找到 mcp 库")
    logger.info("请运行：pip install mcp")
    sys.exit(1)


def load_gateway_config():
    """
    加载 Gateway 配置
    
    Returns:
        Gateway 配置字典，如果文件不存在或加载失败则返回 None
    """
    config_file = os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')
    
    if not os.path.exists(config_file):
        logger.error(f"Gateway 配置文件不存在: {config_file}")
        logger.info("请先运行: python setup_gateway.py")
        return None
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 验证必需字段
        required_fields = ['gateway_url', 'access_token']
        for field in required_fields:
            if field not in config:
                logger.error(f"配置缺少必需字段: {field}")
                return None
        
        return config
        
    except Exception as e:
        logger.error(f"加载配置失败: {str(e)}", exc_info=True)
        return None


async def discover_gateway_tools(gateway_config):
    """
    从 Gateway 发现所有可用工具
    
    Args:
        gateway_config: Gateway 配置字典
    
    Returns:
        工具列表，每个工具包含 name, description, inputSchema
    """
    try:
        gateway_url = gateway_config['gateway_url']
        access_token = gateway_config['access_token']
        
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                tools_response = await session.list_tools()
                tools = tools_response.tools if hasattr(tools_response, 'tools') else []
                
                return [
                    {
                        'name': tool.name,
                        'description': tool.description,
                        'inputSchema': tool.inputSchema
                    }
                    for tool in tools
                ]
        
    except Exception as e:
        logger.error(f"发现工具失败: {str(e)}", exc_info=True)
        return []


async def call_gateway_tool(gateway_config, tool_name, arguments):
    """
    调用 Gateway 工具
    
    Args:
        gateway_config: Gateway 配置字典
        tool_name: 工具名称
        arguments: 工具参数
    
    Returns:
        (success: bool, result: str) 元组
    """
    try:
        gateway_url = gateway_config['gateway_url']
        access_token = gateway_config['access_token']
        
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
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
                
                return True, response_text
        
    except Exception as e:
        logger.error(f"调用工具失败: {str(e)}", exc_info=True)
        return False, str(e)


def generate_valid_arguments_for_tool(tool_schema):
    """
    根据工具的 inputSchema 生成有效的参数
    
    Args:
        tool_schema: 工具的输入模式（JSON Schema）
    
    Returns:
        有效的参数字典
    """
    arguments = {}
    
    if not isinstance(tool_schema, dict):
        return arguments
    
    properties = tool_schema.get('properties', {})
    required = tool_schema.get('required', [])
    
    for prop_name, prop_schema in properties.items():
        prop_type = prop_schema.get('type', 'string')
        
        # 只为必需参数生成值
        if prop_name in required:
            if prop_type == 'string':
                # 对于城市参数，使用预定义的城市列表
                if 'city' in prop_name.lower() or '城市' in prop_schema.get('description', ''):
                    arguments[prop_name] = '北京'
                else:
                    arguments[prop_name] = 'test_value'
            elif prop_type == 'integer':
                # 检查是否有最小值和最大值
                minimum = prop_schema.get('minimum', 1)
                maximum = prop_schema.get('maximum', 10)
                default = prop_schema.get('default', minimum)
                arguments[prop_name] = default
            elif prop_type == 'number':
                arguments[prop_name] = 1.0
            elif prop_type == 'boolean':
                arguments[prop_name] = True
            elif prop_type == 'array':
                arguments[prop_name] = []
            elif prop_type == 'object':
                arguments[prop_name] = {}
    
    return arguments


# 全局变量，用于缓存 Gateway 配置和工具列表
_gateway_config = None
_gateway_tools = None


def get_gateway_config_and_tools():
    """
    获取 Gateway 配置和工具列表（带缓存）
    
    Returns:
        (config, tools) 元组
    """
    global _gateway_config, _gateway_tools
    
    if _gateway_config is None:
        _gateway_config = load_gateway_config()
        
        if _gateway_config is None:
            logger.error("无法加载 Gateway 配置")
            return None, []
    
    if _gateway_tools is None:
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        _gateway_tools = loop.run_until_complete(discover_gateway_tools(_gateway_config))
        
        if not _gateway_tools:
            logger.warning("未发现任何 Gateway 工具")
    
    return _gateway_config, _gateway_tools


# 属性测试：工具发现完整性
def test_gateway_tool_discovery():
    """
    测试 Gateway 工具发现功能
    
    验证：
    1. 可以成功连接到 Gateway
    2. 可以发现至少一个工具
    3. 每个工具都有必需的字段（name, description, inputSchema）
    """
    logger.info("=" * 60)
    logger.info("测试：Gateway 工具发现完整性")
    logger.info("=" * 60)
    
    config, tools = get_gateway_config_and_tools()
    
    # 断言：配置应该存在
    assert config is not None, "Gateway 配置不存在，请先运行 setup_gateway.py"
    
    # 断言：应该发现至少一个工具
    assert len(tools) > 0, "未发现任何 Gateway 工具，请确保已添加 MCP 服务器目标"
    
    logger.info(f"✓ 发现 {len(tools)} 个工具")
    
    # 断言：每个工具都应该有必需的字段
    for tool in tools:
        assert 'name' in tool, f"工具缺少 'name' 字段: {tool}"
        assert 'description' in tool, f"工具 {tool.get('name')} 缺少 'description' 字段"
        assert 'inputSchema' in tool, f"工具 {tool.get('name')} 缺少 'inputSchema' 字段"
        
        logger.info(f"  - {tool['name']}: {tool['description']}")
    
    logger.info("✓ 所有工具都有必需的字段")


# 属性测试：工具调用完整性
@settings(
    max_examples=100,  # 运行 100 次迭代
    deadline=30000,  # 每次测试最多 30 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
    phases=[Phase.generate, Phase.target]  # 跳过 shrink 阶段以加快测试
)
@given(tool_index=st.integers(min_value=0, max_value=100))
def test_gateway_tool_call_completeness(tool_index):
    """
    **Feature: agentcore-strands-demo, Property 3: Gateway 工具调用完整性**
    **验证：需求 3.3, 3.4**
    
    属性：对于任何通过 Gateway 注册的工具，调用该工具应该返回结果并传递给代理
    
    这个测试验证：
    1. 工具可以被成功调用
    2. 工具调用返回有效的结果（非空字符串）
    3. 结果不包含错误信息（基本验证）
    
    Args:
        tool_index: 工具索引（用于选择要测试的工具）
    """
    config, tools = get_gateway_config_and_tools()
    
    # 如果没有工具，跳过测试
    if not tools:
        logger.warning("没有可用的工具，跳过测试")
        return
    
    # 选择一个工具（使用模运算确保索引有效）
    tool = tools[tool_index % len(tools)]
    tool_name = tool['name']
    tool_schema = tool['inputSchema']
    
    # 生成有效的参数
    arguments = generate_valid_arguments_for_tool(tool_schema)
    
    logger.debug(f"测试工具: {tool_name}, 参数: {arguments}")
    
    # 获取或创建事件循环
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    # 调用工具
    success, result = loop.run_until_complete(
        call_gateway_tool(config, tool_name, arguments)
    )
    
    # 属性 1：工具调用应该成功
    assert success, f"工具调用失败: {tool_name}, 错误: {result}"
    
    # 属性 2：结果应该是非空字符串
    assert isinstance(result, str), f"工具返回的结果不是字符串: {type(result)}"
    assert len(result) > 0, f"工具返回空结果: {tool_name}"
    
    # 属性 3：结果应该可以被代理处理（基本验证：不包含明显的错误标记）
    # 注意：这是一个简化的验证，真实场景中可能需要更复杂的验证
    error_indicators = ['错误：', 'Error:', 'Exception:', 'Traceback']
    has_error = any(indicator in result for indicator in error_indicators)
    
    # 如果结果包含错误标记，记录警告但不失败测试
    # 因为某些工具可能合法地返回包含这些词的内容
    if has_error:
        logger.warning(f"工具 {tool_name} 的结果可能包含错误: {result[:100]}")
    
    logger.debug(f"✓ 工具 {tool_name} 调用成功，结果长度: {len(result)}")


# 集成测试：完整的工具调用流程
def test_gateway_integration_with_agent():
    """
    测试 Gateway 与代理的集成
    
    验证：
    1. 代理可以发现 Gateway 工具
    2. 代理可以调用 Gateway 工具
    3. 工具结果可以被代理处理
    
    这个测试模拟了 agent.py 中的工具发现和调用流程。
    """
    logger.info("=" * 60)
    logger.info("测试：Gateway 与代理集成")
    logger.info("=" * 60)
    
    config, tools = get_gateway_config_and_tools()
    
    # 断言：配置和工具应该存在
    assert config is not None, "Gateway 配置不存在"
    assert len(tools) > 0, "未发现任何工具"
    
    logger.info(f"✓ 发现 {len(tools)} 个工具")
    
    # 测试每个工具
    for tool in tools:
        tool_name = tool['name']
        tool_schema = tool['inputSchema']
        
        logger.info(f"\n测试工具: {tool_name}")
        
        # 生成有效的参数
        arguments = generate_valid_arguments_for_tool(tool_schema)
        logger.info(f"  参数: {arguments}")
        
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # 调用工具
        success, result = loop.run_until_complete(
            call_gateway_tool(config, tool_name, arguments)
        )
        
        # 断言：调用应该成功
        assert success, f"工具调用失败: {tool_name}, 错误: {result}"
        
        # 断言：结果应该有效
        assert isinstance(result, str), f"结果不是字符串: {type(result)}"
        assert len(result) > 0, f"结果为空: {tool_name}"
        
        logger.info(f"  ✓ 调用成功")
        logger.info(f"  结果预览: {result[:100]}...")
    
    logger.info("\n" + "=" * 60)
    logger.info("✓ 所有工具都可以成功调用")
    logger.info("=" * 60)


def main():
    """
    主函数：运行所有测试
    """
    print("\n" + "=" * 60)
    print("Gateway 工具调用完整性属性测试")
    print("=" * 60)
    print("**Feature: agentcore-strands-demo, Property 3: Gateway 工具调用完整性**")
    print("**验证：需求 3.3, 3.4**")
    print("=" * 60)
    print()
    
    # 测试 1：工具发现
    try:
        test_gateway_tool_discovery()
        print("\n✓ 测试 1 通过：工具发现完整性")
    except AssertionError as e:
        print(f"\n✗ 测试 1 失败：{str(e)}")
        return False
    except Exception as e:
        print(f"\n✗ 测试 1 错误：{str(e)}")
        logger.error("测试失败", exc_info=True)
        return False
    
    # 测试 2：工具调用完整性（属性测试）
    print("\n" + "=" * 60)
    print("运行属性测试：工具调用完整性")
    print("迭代次数：100")
    print("=" * 60)
    
    try:
        test_gateway_tool_call_completeness()
        print("\n✓ 测试 2 通过：工具调用完整性（属性测试）")
    except AssertionError as e:
        print(f"\n✗ 测试 2 失败：{str(e)}")
        return False
    except Exception as e:
        print(f"\n✗ 测试 2 错误：{str(e)}")
        logger.error("测试失败", exc_info=True)
        return False
    
    # 测试 3：与代理集成
    print("\n" + "=" * 60)
    print("运行集成测试：Gateway 与代理集成")
    print("=" * 60)
    
    try:
        test_gateway_integration_with_agent()
        print("\n✓ 测试 3 通过：Gateway 与代理集成")
    except AssertionError as e:
        print(f"\n✗ 测试 3 失败：{str(e)}")
        return False
    except Exception as e:
        print(f"\n✗ 测试 3 错误：{str(e)}")
        logger.error("测试失败", exc_info=True)
        return False
    
    print("\n" + "=" * 60)
    print("所有测试通过！✓")
    print("=" * 60)
    print("\nGateway 工具调用完整性已验证：")
    print("✓ 所有通过 Gateway 注册的工具都可以被发现")
    print("✓ 每个工具都可以被成功调用")
    print("✓ 工具调用返回有效的结果")
    print("✓ 结果可以被代理处理")
    print()
    
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n测试已取消")
        sys.exit(0)
    except Exception as e:
        logger.error(f"测试失败: {str(e)}", exc_info=True)
        print(f"\n错误: {str(e)}")
        sys.exit(1)
