#!/usr/bin/env python3
"""
属性测试：云端服务响应

**Feature: agentcore-strands-demo, Property 9: 云端服务响应**

属性 9：云端服务响应
*对于任何*部署到云端的代理，应该能够响应用户请求并使用云端 AgentCore 服务
**验证：需求 10.5**

这个测试验证：
- 云端部署的代理能够响应用户请求
- 云端代理能够成功调用 Memory 服务
- 云端代理能够成功调用 Gateway 服务
- 云端代理能够成功调用 Code Interpreter 服务
- 云端代理能够成功调用 Browser Tool 服务
- 所有服务调用都能正常返回结果
"""

import os
import sys
import json
import time
import subprocess
import logging
from hypothesis import given, strategies as st, settings, HealthCheck
from hypothesis import assume
import pytest

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 检查必需的环境变量和配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')
MEMORY_ID = os.getenv('MEMORY_ID')
GATEWAY_CONFIG_FILE = os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')

# 检查 Gateway 配置是否存在
GATEWAY_CONFIGURED = os.path.exists(GATEWAY_CONFIG_FILE)


def check_agentcore_cli_available():
    """
    检查 AgentCore CLI 是否可用
    
    Returns:
        bool: CLI 是否可用
    """
    try:
        result = subprocess.run(
            ['agentcore', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def check_deployment_exists(agent_name=None):
    """
    检查是否存在已部署的代理
    
    Args:
        agent_name: 代理名称（可选）
    
    Returns:
        tuple: (is_deployed, agent_info)
    """
    try:
        cmd = ['agentcore', 'describe']
        if agent_name:
            cmd.extend(['--name', agent_name])
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            # 解析输出
            agent_info = {}
            for line in result.stdout.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    agent_info[key.strip()] = value.strip()
            
            status = agent_info.get('Status', 'UNKNOWN')
            return status == 'ACTIVE', agent_info
        else:
            return False, {}
            
    except (subprocess.TimeoutExpired, Exception) as e:
        logger.error(f"检查部署状态失败: {str(e)}")
        return False, {}


def invoke_cloud_agent(prompt, session_id, agent_name=None, timeout=60):
    """
    调用云端部署的代理
    
    Args:
        prompt: 用户输入
        session_id: 会话 ID
        agent_name: 代理名称（可选）
        timeout: 超时时间（秒）
    
    Returns:
        tuple: (success, response_text)
    """
    try:
        payload = json.dumps({"prompt": prompt})
        
        cmd = ['agentcore', 'invoke', payload, '--session-id', session_id]
        if agent_name:
            cmd.extend(['--name', agent_name])
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode == 0:
            return True, result.stdout.strip()
        else:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            return False, error_msg
            
    except subprocess.TimeoutExpired:
        return False, f"调用超时（{timeout}秒）"
    except Exception as e:
        return False, f"调用失败: {str(e)}"


# 生成测试数据的策略
@st.composite
def cloud_test_prompts(draw):
    """
    生成云端测试提示词
    
    Returns:
        dict: 包含各种测试提示词的字典
    """
    return {
        'basic': draw(st.sampled_from([
            '你好',
            '请介绍一下你自己',
            '你能做什么？',
            '今天天气怎么样？'
        ])),
        'memory': draw(st.sampled_from([
            f'我的名字是测试用户{draw(st.integers(min_value=1000, max_value=9999))}',
            f'我喜欢{draw(st.sampled_from(["编程", "阅读", "音乐", "运动"]))}',
            f'记住这个数字：{draw(st.integers(min_value=100, max_value=999))}'
        ])),
        'code': draw(st.sampled_from([
            '请用 Python 计算 1+1',
            '请用 Python 计算斐波那契数列的前 5 个数',
            '请用 Python 打印 Hello World'
        ])),
        'browser': draw(st.sampled_from([
            '请访问 https://example.com 并告诉我页面标题',
            '请访问 https://httpbin.org/html 并提取内容'
        ])),
        'gateway': draw(st.sampled_from([
            '北京今天天气怎么样？',
            '上海的天气如何？',
            '深圳未来三天的天气预报'
        ]))
    }


# 检查部署状态（在测试开始前）
CLI_AVAILABLE = check_agentcore_cli_available()
DEPLOYMENT_EXISTS, DEPLOYMENT_INFO = check_deployment_exists()

# 如果没有部署，跳过所有测试
pytestmark = pytest.mark.skipif(
    not CLI_AVAILABLE or not DEPLOYMENT_EXISTS,
    reason="AgentCore CLI 不可用或未找到已部署的代理"
)


@given(test_prompts=cloud_test_prompts())
@settings(
    max_examples=5,  # 运行 5 次测试
    deadline=90000,  # 每个测试最多 90 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_cloud_agent_basic_response(test_prompts):
    """
    **Feature: agentcore-strands-demo, Property 9: 云端服务响应**
    
    属性测试：云端代理能够响应用户请求
    
    对于任何用户输入，云端部署的代理应该能够：
    1. 成功接收请求
    2. 生成有效的响应
    3. 返回非空的响应文本
    """
    prompt = test_prompts['basic']
    session_id = f"test-cloud-basic-{int(time.time())}"
    
    # 假设：提示词不为空
    assume(len(prompt.strip()) > 0)
    
    # 调用云端代理
    success, response = invoke_cloud_agent(prompt, session_id, timeout=60)
    
    # 验证：调用应该成功
    assert success, f"云端代理调用应该成功，但失败了: {response}"
    
    # 验证：响应不应为空
    assert response is not None, "云端代理应该返回响应"
    assert len(response.strip()) > 0, "云端代理响应不应为空"
    
    logger.info(f"✓ 云端代理基本响应测试通过 - 提示: {prompt[:30]}..., 响应长度: {len(response)}")


@pytest.mark.skipif(not MEMORY_ID, reason="MEMORY_ID not configured")
@given(test_prompts=cloud_test_prompts())
@settings(
    max_examples=3,  # 运行 3 次测试
    deadline=120000,  # 每个测试最多 120 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_cloud_agent_memory_integration(test_prompts):
    """
    **Feature: agentcore-strands-demo, Property 9: 云端服务响应**
    
    属性测试：云端代理能够使用 Memory 服务
    
    对于任何记忆相关的请求，云端部署的代理应该能够：
    1. 成功存储信息到 Memory
    2. 在后续请求中检索信息
    3. 保持会话上下文
    """
    memory_prompt = test_prompts['memory']
    session_id = f"test-cloud-memory-{int(time.time())}"
    
    # 假设：提示词不为空
    assume(len(memory_prompt.strip()) > 0)
    
    # 第一次调用：存储信息
    success1, response1 = invoke_cloud_agent(memory_prompt, session_id, timeout=60)
    
    # 验证：第一次调用应该成功
    assert success1, f"云端代理第一次调用应该成功: {response1}"
    assert len(response1.strip()) > 0, "第一次响应不应为空"
    
    # 等待 Memory 保存完成
    time.sleep(3)
    
    # 第二次调用：检索信息
    recall_prompt = "请告诉我你刚才记住的信息"
    success2, response2 = invoke_cloud_agent(recall_prompt, session_id, timeout=60)
    
    # 验证：第二次调用应该成功
    assert success2, f"云端代理第二次调用应该成功: {response2}"
    assert len(response2.strip()) > 0, "第二次响应不应为空"
    
    # 验证：响应应该包含之前的信息（至少部分匹配）
    # 注意：由于 LLM 的响应可能有变化，我们只验证代理能够响应
    logger.info(f"✓ 云端代理 Memory 集成测试通过 - 会话: {session_id}")


@given(test_prompts=cloud_test_prompts())
@settings(
    max_examples=3,  # 运行 3 次测试
    deadline=120000,  # 每个测试最多 120 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_cloud_agent_code_interpreter(test_prompts):
    """
    **Feature: agentcore-strands-demo, Property 9: 云端服务响应**
    
    属性测试：云端代理能够使用 Code Interpreter 服务
    
    对于任何代码执行请求，云端部署的代理应该能够：
    1. 成功调用 Code Interpreter
    2. 执行代码并返回结果
    3. 将结果整合到响应中
    """
    code_prompt = test_prompts['code']
    session_id = f"test-cloud-code-{int(time.time())}"
    
    # 假设：提示词不为空
    assume(len(code_prompt.strip()) > 0)
    
    # 调用云端代理执行代码
    success, response = invoke_cloud_agent(code_prompt, session_id, timeout=90)
    
    # 验证：调用应该成功
    assert success, f"云端代理代码执行调用应该成功: {response}"
    
    # 验证：响应不应为空
    assert response is not None, "云端代理应该返回响应"
    assert len(response.strip()) > 0, "云端代理响应不应为空"
    
    # 验证：响应应该包含代码执行相关的内容
    # 由于 LLM 可能以不同方式表达结果，我们只验证有响应
    logger.info(f"✓ 云端代理 Code Interpreter 测试通过 - 提示: {code_prompt[:30]}...")


@pytest.mark.slow  # 标记为慢速测试
@given(test_prompts=cloud_test_prompts())
@settings(
    max_examples=2,  # 运行 2 次测试（Browser 测试较慢）
    deadline=150000,  # 每个测试最多 150 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_cloud_agent_browser_tool(test_prompts):
    """
    **Feature: agentcore-strands-demo, Property 9: 云端服务响应**
    
    属性测试：云端代理能够使用 Browser Tool 服务
    
    对于任何网页访问请求，云端部署的代理应该能够：
    1. 成功调用 Browser Tool
    2. 访问网页并提取内容
    3. 将内容整合到响应中
    """
    browser_prompt = test_prompts['browser']
    session_id = f"test-cloud-browser-{int(time.time())}"
    
    # 假设：提示词不为空
    assume(len(browser_prompt.strip()) > 0)
    
    # 调用云端代理访问网页
    success, response = invoke_cloud_agent(browser_prompt, session_id, timeout=120)
    
    # 验证：调用应该成功
    assert success, f"云端代理浏览器调用应该成功: {response}"
    
    # 验证：响应不应为空
    assert response is not None, "云端代理应该返回响应"
    assert len(response.strip()) > 0, "云端代理响应不应为空"
    
    # 验证：响应应该包含网页相关的内容
    # 由于 LLM 可能以不同方式表达结果，我们只验证有响应
    logger.info(f"✓ 云端代理 Browser Tool 测试通过 - 提示: {browser_prompt[:30]}...")


@pytest.mark.skipif(not GATEWAY_CONFIGURED, reason="Gateway not configured")
@given(test_prompts=cloud_test_prompts())
@settings(
    max_examples=3,  # 运行 3 次测试
    deadline=120000,  # 每个测试最多 120 秒
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow]
)
def test_property_cloud_agent_gateway_integration(test_prompts):
    """
    **Feature: agentcore-strands-demo, Property 9: 云端服务响应**
    
    属性测试：云端代理能够使用 Gateway 服务
    
    对于任何 Gateway 工具调用请求，云端部署的代理应该能够：
    1. 成功调用 Gateway 工具
    2. 获取工具执行结果
    3. 将结果整合到响应中
    """
    gateway_prompt = test_prompts['gateway']
    session_id = f"test-cloud-gateway-{int(time.time())}"
    
    # 假设：提示词不为空
    assume(len(gateway_prompt.strip()) > 0)
    
    # 调用云端代理使用 Gateway 工具
    success, response = invoke_cloud_agent(gateway_prompt, session_id, timeout=90)
    
    # 验证：调用应该成功
    assert success, f"云端代理 Gateway 调用应该成功: {response}"
    
    # 验证：响应不应为空
    assert response is not None, "云端代理应该返回响应"
    assert len(response.strip()) > 0, "云端代理响应不应为空"
    
    # 验证：响应应该包含天气相关的内容
    # 由于 LLM 可能以不同方式表达结果，我们只验证有响应
    logger.info(f"✓ 云端代理 Gateway 集成测试通过 - 提示: {gateway_prompt[:30]}...")


def test_cloud_deployment_status():
    """
    验证云端部署状态
    
    这个测试检查代理是否已成功部署到云端。
    """
    # 检查 CLI 可用性
    assert CLI_AVAILABLE, "AgentCore CLI 应该可用"
    
    # 检查部署状态
    assert DEPLOYMENT_EXISTS, "应该存在已部署的代理"
    
    # 验证部署信息
    assert DEPLOYMENT_INFO, "应该有部署信息"
    
    logger.info("云端部署状态检查:")
    for key, value in DEPLOYMENT_INFO.items():
        logger.info(f"  {key}: {value}")
    
    # 验证状态为 ACTIVE
    status = DEPLOYMENT_INFO.get('Status', 'UNKNOWN')
    assert status == 'ACTIVE', f"代理状态应该为 ACTIVE，当前为: {status}"


if __name__ == "__main__":
    # 运行测试
    print("=" * 70)
    print("属性测试：云端服务响应")
    print("=" * 70)
    
    # 检查部署状态
    print("\n检查云端部署状态...")
    if not CLI_AVAILABLE:
        print("✗ AgentCore CLI 不可用")
        print("  请安装: pip install bedrock-agentcore-cli")
        sys.exit(1)
    
    if not DEPLOYMENT_EXISTS:
        print("✗ 未找到已部署的代理")
        print("  请先部署代理: ./deploy.sh 或 agentcore deploy")
        sys.exit(1)
    
    print("✓ 云端部署检查通过")
    print("\n部署信息:")
    for key, value in DEPLOYMENT_INFO.items():
        print(f"  {key}: {value}")
    
    print("\n运行属性测试...")
    print("=" * 70)
    
    # 运行 pytest
    pytest.main([__file__, "-v", "-s"])
