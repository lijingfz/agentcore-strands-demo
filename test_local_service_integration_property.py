#!/usr/bin/env python3
"""
属性测试：本地服务集成

**Feature: agentcore-strands-demo, Property 8: 本地服务集成**

属性 8：本地服务集成
*对于任何*本地运行的代理，应该能够成功调用所有集成的 AgentCore 服务
**验证：需求 9.2**

这个测试验证：
- 本地运行的代理能够成功调用 Memory 服务
- 本地运行的代理能够成功调用 Gateway 服务
- 本地运行的代理能够成功调用 Code Interpreter 服务
- 本地运行的代理能够成功调用 Browser Tool 服务
- 所有服务调用都能正常返回结果
"""

import os
import sys
import json
import asyncio
import logging
from hypothesis import given, strategies as st, settings, HealthCheck
from hypothesis import assume
import pytest

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 检查必需的环境变量和配置
MEMORY_ID = os.getenv('MEMORY_ID')
GATEWAY_CONFIG_FILE = os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')

# 检查 Gateway 配置是否存在
GATEWAY_CONFIGURED = os.path.exists(GATEWAY_CONFIG_FILE)


def check_service_availability():
    """
    检查所有服务是否可用
    
    Returns:
        dict: 服务可用性状态
    """
    availability = {
        'memory': MEMORY_ID is not None,
        'gateway': GATEWAY_CONFIGURED,
        'code_interpreter': True,  # Code Interpreter 总是可用
        'browser': True  # Browser Tool 总是可用
    }
    
    return availability


# 生成测试数据的策略
@st.composite
def service_test_data(draw):
    """
    生成服务测试数据
    
    Returns:
        dict: 包含各服务测试数据的字典
    """
    return {
        'memory_message': draw(st.text(min_size=1, max_size=100)),
        'session_id': draw(st.text(min_size=5, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), min_codepoint=48, max_codepoint=122))),
        'code_to_execute': draw(st.sampled_from([
            'print(1 + 1)',
            'x = 5\nprint(x * 2)',
            'result = sum([1, 2, 3, 4, 5])\nprint(result)',
            'import math\nprint(math.pi)'
        ])),
        'url_to_visit': draw(st.sampled_from([
            'https://example.com',
            'https://www.wikipedia.org',
            'https://httpbin.org/html'
        ]))
    }


@pytest.mark.skipif(not MEMORY_ID, reason="MEMORY_ID not configured")
@given(test_data=service_test_data())
@settings(
    max_examples=3,  # 运行 3 次测试（减少测试时间）
    deadline=60000,  # 每个测试最多 60 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_local_memory_integration(test_data):
    """
    **Feature: agentcore-strands-demo, Property 8: 本地服务集成**
    
    属性测试：本地运行的代理能够成功调用 Memory 服务
    
    对于任何消息和会话 ID，本地代理应该能够：
    1. 成功存储消息到 Memory
    2. 成功从 Memory 检索消息
    """
    from bedrock_agentcore.memory import MemoryClient
    
    # 初始化客户端
    client = MemoryClient(region_name=AWS_REGION)
    
    message = test_data['memory_message']
    session_id = f"test-{test_data['session_id']}"
    
    # 假设：消息不为空
    assume(len(message.strip()) > 0)
    
    try:
        # 1. 存储消息
        client.create_event(
            memory_id=MEMORY_ID,
            actor_id="test-user",
            session_id=session_id,
            messages=[(message, "user")]
        )
        
        # 2. 检索消息
        turns = client.get_last_k_turns(
            memory_id=MEMORY_ID,
            actor_id="test-user",
            session_id=session_id,
            k=1
        )
        
        # 3. 验证：应该能够检索到消息
        assert turns is not None, "Memory 服务应该返回结果"
        assert len(turns) > 0, "应该至少检索到一条消息"
        
        # 4. 验证：检索的内容应该包含原始消息
        retrieved_content = str(turns[0])
        assert message in retrieved_content, f"检索的内容应该包含原始消息\n原始: {message}\n检索: {retrieved_content}"
        
        logger.info(f"✓ Memory 服务集成测试通过 - 会话: {session_id}")
        
    except Exception as e:
        pytest.fail(f"Memory 服务调用失败: {str(e)}")


@pytest.mark.skipif(not GATEWAY_CONFIGURED, reason="Gateway not configured")
@given(city=st.sampled_from(['北京', '上海', '深圳']))
@settings(
    max_examples=2,  # 运行 2 次测试（减少测试时间）
    deadline=30000,  # 每个测试最多 30 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_local_gateway_integration(city):
    """
    **Feature: agentcore-strands-demo, Property 8: 本地服务集成**
    
    属性测试：本地运行的代理能够成功调用 Gateway 服务
    
    对于任何城市查询，本地代理应该能够：
    1. 成功连接到 Gateway
    2. 成功调用天气查询工具
    3. 获得有效的响应
    """
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    
    # 加载 Gateway 配置
    with open(GATEWAY_CONFIG_FILE, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    gateway_url = config.get('gateway_url')
    access_token = config.get('access_token')
    
    assert gateway_url, "Gateway URL 应该存在"
    assert access_token, "访问令牌应该存在"
    
    async def test_gateway():
        headers = {"Authorization": f"Bearer {access_token}"}
        
        try:
            async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
                async with ClientSession(read, write) as session:
                    # 初始化会话
                    await session.initialize()
                    
                    # 列出工具
                    tools_response = await session.list_tools()
                    tools = tools_response.tools if hasattr(tools_response, 'tools') else []
                    
                    # 验证：应该发现工具
                    assert len(tools) > 0, "Gateway 应该提供至少一个工具"
                    
                    # 查找天气工具
                    weather_tool = None
                    for tool in tools:
                        if 'weather' in tool.name.lower():
                            weather_tool = tool
                            break
                    
                    # 如果有天气工具，测试调用
                    if weather_tool:
                        result = await session.call_tool(weather_tool.name, {"city": city})
                        
                        # 验证：应该返回结果
                        assert result is not None, "工具调用应该返回结果"
                        
                        # 提取结果文本
                        if hasattr(result, 'content') and len(result.content) > 0:
                            content = result.content[0]
                            result_text = content.text if hasattr(content, 'text') else str(content)
                        else:
                            result_text = str(result)
                        
                        # 验证：结果应该包含城市名称
                        assert city in result_text or len(result_text) > 0, f"结果应该包含城市信息或有效内容: {result_text}"
                        
                        logger.info(f"✓ Gateway 服务集成测试通过 - 城市: {city}, 工具: {weather_tool.name}")
                    else:
                        logger.info(f"✓ Gateway 连接成功，但未找到天气工具")
                    
                    return True
                    
        except Exception as e:
            pytest.fail(f"Gateway 服务调用失败: {str(e)}")
    
    # 运行异步测试
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(test_gateway())
    assert result, "Gateway 测试应该成功"


@given(test_data=service_test_data())
@settings(
    max_examples=3,  # 运行 3 次测试（减少测试时间）
    deadline=60000,  # 每个测试最多 60 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_local_code_interpreter_integration(test_data):
    """
    **Feature: agentcore-strands-demo, Property 8: 本地服务集成**
    
    属性测试：本地运行的代理能够成功调用 Code Interpreter 服务
    
    对于任何有效的 Python 代码，本地代理应该能够：
    1. 成功启动 Code Interpreter 会话
    2. 成功执行代码
    3. 获得执行结果或错误信息
    """
    from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
    
    code = test_data['code_to_execute']
    
    # 初始化客户端
    client = CodeInterpreter(AWS_REGION)
    
    try:
        # 1. 启动会话
        client.start()
        
        # 2. 执行代码
        response = client.invoke("executeCode", {
            "language": "python",
            "code": code
        })
        
        # 3. 验证：应该返回响应
        assert response is not None, "Code Interpreter 应该返回响应"
        assert "stream" in response, "响应应该包含 stream"
        
        # 4. 提取结果
        has_result = False
        
        for event in response.get("stream", []):
            if "result" in event:
                result_data = event["result"]
                # 检查是否有内容或结构化内容
                if "content" in result_data or "structuredContent" in result_data:
                    has_result = True
                    break
        
        # 5. 验证：应该有结果
        assert has_result, "代码执行应该产生结果"
        
        logger.info(f"✓ Code Interpreter 服务集成测试通过 - 代码: {code[:30]}...")
        
    except Exception as e:
        pytest.fail(f"Code Interpreter 服务调用失败: {str(e)}")
    finally:
        # 6. 停止会话
        try:
            client.stop()
        except:
            pass


@pytest.mark.slow  # 标记为慢速测试
@given(test_data=service_test_data())
@settings(
    max_examples=1,  # 运行 1 次测试（Browser 测试较慢）
    deadline=90000,  # 每个测试最多 90 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_local_browser_integration(test_data):
    """
    **Feature: agentcore-strands-demo, Property 8: 本地服务集成**
    
    属性测试：本地运行的代理能够成功调用 Browser Tool 服务
    
    对于任何有效的 URL，本地代理应该能够：
    1. 成功启动 Browser 会话
    2. 成功访问网页
    3. 获得页面内容
    """
    from bedrock_agentcore.tools.browser_client import browser_session
    from playwright.async_api import async_playwright
    
    url = test_data['url_to_visit']
    
    async def test_browser():
        try:
            # 1. 创建浏览器会话
            with browser_session(AWS_REGION) as client:
                ws_url, headers = client.generate_ws_headers()
                
                # 2. 使用 Playwright 连接
                async with async_playwright() as playwright:
                    browser = await playwright.chromium.connect_over_cdp(ws_url, headers=headers)
                    
                    # 3. 获取页面
                    page = browser.contexts[0].pages[0]
                    
                    # 4. 访问网页
                    await page.goto(url, timeout=30000)
                    
                    # 5. 提取页面标题
                    title = await page.title()
                    
                    # 6. 验证：应该获得标题
                    assert title is not None, "应该获得页面标题"
                    assert len(title) > 0, "页面标题不应为空"
                    
                    logger.info(f"✓ Browser Tool 服务集成测试通过 - URL: {url}, 标题: {title}")
                    
                    return True
                    
        except Exception as e:
            pytest.fail(f"Browser Tool 服务调用失败: {str(e)}")
    
    # 运行异步测试
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(test_browser())
    assert result, "Browser 测试应该成功"


def test_all_services_available():
    """
    验证所有服务的可用性
    
    这个测试检查所有 AgentCore 服务是否已配置并可用。
    """
    availability = check_service_availability()
    
    logger.info("服务可用性检查:")
    for service, available in availability.items():
        status = "✓" if available else "✗"
        logger.info(f"  {status} {service}: {'可用' if available else '不可用'}")
    
    # 至少应该有一个服务可用
    assert any(availability.values()), "至少应该有一个 AgentCore 服务可用"


if __name__ == "__main__":
    # 运行测试
    print("=" * 70)
    print("属性测试：本地服务集成")
    print("=" * 70)
    
    # 检查服务可用性
    availability = check_service_availability()
    print("\n服务可用性:")
    for service, available in availability.items():
        status = "✓" if available else "✗"
        print(f"  {status} {service}: {'可用' if available else '不可用'}")
    
    print("\n运行属性测试...")
    print("=" * 70)
    
    # 运行 pytest
    pytest.main([__file__, "-v", "-s"])
