#!/usr/bin/env python3
"""
本地运行和测试脚本

这个脚本用于在本地环境中测试所有 AgentCore 服务的集成：
- Memory: 对话历史存储和检索
- Gateway: 外部 API 工具调用（天气查询）
- Code Interpreter: Python 代码执行
- Browser Tool: 网页访问和内容提取

使用方法：
    python run_local.py              # 运行所有测试
    python run_local.py --interactive # 交互式模式
    python run_local.py --test memory # 只测试 Memory
"""

import os
import sys
import argparse
import logging
from typing import Dict, Any, List, Tuple

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_virtual_environment() -> Tuple[bool, str]:
    """
    验证虚拟环境是否已激活
    
    Returns:
        (is_active, message): 是否激活和说明信息
    """
    # 检查是否在虚拟环境中
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    
    python_path = sys.executable
    
    if in_venv:
        return True, f"✓ 虚拟环境已激活: {python_path}"
    else:
        return False, f"✗ 虚拟环境未激活: {python_path}"


def check_aws_credentials() -> Tuple[bool, str]:
    """
    检查 AWS 凭证配置
    
    Returns:
        (is_configured, message): 是否配置和说明信息
    """
    try:
        import boto3
        from botocore.exceptions import NoCredentialsError, ClientError
        
        # 尝试获取调用者身份
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        
        account_id = identity['Account']
        arn = identity['Arn']
        
        return True, f"✓ AWS 凭证已配置\n  账户: {account_id}\n  身份: {arn}"
        
    except NoCredentialsError:
        return False, "✗ 未找到 AWS 凭证，请运行 'aws configure'"
    except ClientError as e:
        return False, f"✗ AWS 凭证无效: {e}"
    except Exception as e:
        return False, f"✗ 检查 AWS 凭证时出错: {e}"


def check_environment_variables() -> Dict[str, Any]:
    """
    检查必需的环境变量
    
    Returns:
        环境变量配置字典
    """
    env_vars = {
        'AWS_REGION': os.getenv('AWS_REGION', 'us-west-2'),
        'MEMORY_ID': os.getenv('MEMORY_ID'),
        'GATEWAY_CONFIG_FILE': os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')
    }
    
    return env_vars


def test_memory_service(memory_id: str, region: str) -> Tuple[bool, str]:
    """
    测试 Memory 服务
    
    Args:
        memory_id: Memory 资源 ID
        region: AWS 区域
    
    Returns:
        (success, message): 测试结果和消息
    """
    try:
        from bedrock_agentcore.memory import MemoryClient
        
        logger.info("测试 Memory 服务...")
        
        # 初始化客户端
        client = MemoryClient(region_name=region)
        
        # 测试会话 ID
        test_session_id = "test-local-session"
        test_actor_id = "test-user"
        
        # 1. 存储测试消息
        test_message = "这是一条测试消息，用于验证 Memory 服务"
        logger.info(f"存储测试消息: {test_message}")
        
        client.create_event(
            memory_id=memory_id,
            actor_id=test_actor_id,
            session_id=test_session_id,
            messages=[(test_message, "user")]
        )
        
        # 2. 检索消息
        logger.info("检索最近的对话...")
        turns = client.get_last_k_turns(
            memory_id=memory_id,
            actor_id=test_actor_id,
            session_id=test_session_id,
            k=1
        )
        
        # 3. 验证结果
        if turns and len(turns) > 0:
            retrieved_content = str(turns[0])
            if test_message in retrieved_content:
                return True, f"✓ Memory 服务测试通过\n  存储并成功检索消息"
            else:
                return False, f"✗ Memory 服务测试失败\n  检索的内容不匹配"
        else:
            return False, f"✗ Memory 服务测试失败\n  未能检索到消息"
            
    except Exception as e:
        return False, f"✗ Memory 服务测试失败: {str(e)}"


def test_gateway_service(config_file: str) -> Tuple[bool, str]:
    """
    测试 Gateway 服务（天气查询）
    
    Args:
        config_file: Gateway 配置文件路径
    
    Returns:
        (success, message): 测试结果和消息
    """
    try:
        import json
        import asyncio
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        
        logger.info("测试 Gateway 服务...")
        
        # 1. 加载配置
        if not os.path.exists(config_file):
            return False, f"✗ Gateway 配置文件不存在: {config_file}\n  请先运行: python setup_gateway.py"
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        gateway_url = config.get('gateway_url')
        access_token = config.get('access_token')
        
        if not gateway_url or not access_token:
            return False, "✗ Gateway 配置不完整"
        
        # 2. 连接并列出工具
        async def test_gateway():
            headers = {"Authorization": f"Bearer {access_token}"}
            
            async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    
                    # 列出工具
                    tools_response = await session.list_tools()
                    tools = tools_response.tools if hasattr(tools_response, 'tools') else []
                    
                    if not tools:
                        return False, "✗ 未发现任何 Gateway 工具"
                    
                    # 查找天气工具
                    weather_tool = None
                    for tool in tools:
                        if 'weather' in tool.name.lower():
                            weather_tool = tool
                            break
                    
                    if not weather_tool:
                        return True, f"✓ Gateway 连接成功\n  发现 {len(tools)} 个工具（无天气工具）"
                    
                    # 3. 测试调用天气工具
                    logger.info(f"测试调用工具: {weather_tool.name}")
                    result = await session.call_tool(weather_tool.name, {"city": "北京"})
                    
                    # 提取结果
                    if hasattr(result, 'content') and len(result.content) > 0:
                        content = result.content[0]
                        result_text = content.text if hasattr(content, 'text') else str(content)
                    else:
                        result_text = str(result)
                    
                    return True, f"✓ Gateway 服务测试通过\n  工具: {weather_tool.name}\n  结果: {result_text[:100]}..."
        
        # 运行异步测试
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(test_gateway())
        
    except ImportError as e:
        return False, f"✗ 缺少依赖: {e}\n  请运行: pip install mcp"
    except Exception as e:
        return False, f"✗ Gateway 服务测试失败: {str(e)}"


def test_code_interpreter_service(region: str) -> Tuple[bool, str]:
    """
    测试 Code Interpreter 服务
    
    Args:
        region: AWS 区域
    
    Returns:
        (success, message): 测试结果和消息
    """
    try:
        from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
        
        logger.info("测试 Code Interpreter 服务...")
        
        # 1. 初始化客户端
        client = CodeInterpreter(region)
        
        # 2. 启动会话
        logger.info("启动 Code Interpreter 会话...")
        client.start()
        
        try:
            # 3. 执行测试代码
            test_code = """
# 计算斐波那契数列
def fibonacci(n):
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b

# 计算前 10 个数
result = [fibonacci(i) for i in range(10)]
print(f"斐波那契数列前 10 个数: {result}")
"""
            
            logger.info("执行测试代码...")
            response = client.invoke("executeCode", {
                "language": "python",
                "code": test_code
            })
            
            # 4. 提取结果
            result_text = ""
            for event in response.get("stream", []):
                if "result" in event:
                    result_data = event["result"]
                    if "output" in result_data:
                        result_text += result_data["output"]
                    elif "error" in result_data:
                        return False, f"✗ 代码执行出错: {result_data['error']}"
            
            # 5. 验证结果
            if "斐波那契" in result_text and "[0, 1, 1, 2, 3, 5, 8, 13, 21, 34]" in result_text:
                return True, f"✓ Code Interpreter 服务测试通过\n  输出: {result_text.strip()}"
            else:
                return False, f"✗ Code Interpreter 输出不符合预期\n  输出: {result_text}"
                
        finally:
            # 6. 停止会话
            client.stop()
            logger.info("Code Interpreter 会话已关闭")
            
    except Exception as e:
        return False, f"✗ Code Interpreter 服务测试失败: {str(e)}"


def test_browser_service(region: str) -> Tuple[bool, str]:
    """
    测试 Browser Tool 服务
    
    Args:
        region: AWS 区域
    
    Returns:
        (success, message): 测试结果和消息
    """
    try:
        from bedrock_agentcore.tools.browser_client import browser_session
        from playwright.async_api import async_playwright
        import asyncio
        
        logger.info("测试 Browser Tool 服务...")
        
        async def test_browser():
            # 1. 创建浏览器会话
            with browser_session(region) as client:
                ws_url, headers = client.generate_ws_headers()
                
                logger.info("连接到托管浏览器...")
                
                # 2. 使用 Playwright 连接
                async with async_playwright() as playwright:
                    browser = await playwright.chromium.connect_over_cdp(ws_url, headers=headers)
                    
                    # 3. 获取页面
                    page = browser.contexts[0].pages[0]
                    
                    # 4. 访问测试网页
                    test_url = "https://example.com"
                    logger.info(f"访问测试网页: {test_url}")
                    await page.goto(test_url, timeout=30000)
                    
                    # 5. 提取页面标题
                    title = await page.title()
                    
                    # 6. 提取页面内容
                    content = await page.content()
                    
                    # 7. 验证结果
                    if title and "Example" in title:
                        return True, f"✓ Browser Tool 服务测试通过\n  页面标题: {title}\n  内容长度: {len(content)} 字符"
                    else:
                        return False, f"✗ Browser Tool 测试失败\n  页面标题: {title}"
        
        # 运行异步测试
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(test_browser())
        
    except ImportError as e:
        return False, f"✗ 缺少依赖: {e}\n  请运行: pip install playwright && playwright install chromium"
    except Exception as e:
        return False, f"✗ Browser Tool 服务测试失败: {str(e)}"


def run_all_tests(env_vars: Dict[str, Any]) -> Dict[str, Tuple[bool, str]]:
    """
    运行所有服务测试
    
    Args:
        env_vars: 环境变量配置
    
    Returns:
        测试结果字典
    """
    results = {}
    
    region = env_vars['AWS_REGION']
    memory_id = env_vars['MEMORY_ID']
    gateway_config = env_vars['GATEWAY_CONFIG_FILE']
    
    # 测试 Memory
    if memory_id:
        results['Memory'] = test_memory_service(memory_id, region)
    else:
        results['Memory'] = (False, "✗ 未配置 MEMORY_ID，跳过测试")
    
    # 测试 Gateway
    results['Gateway'] = test_gateway_service(gateway_config)
    
    # 测试 Code Interpreter
    results['Code Interpreter'] = test_code_interpreter_service(region)
    
    # 测试 Browser Tool
    results['Browser Tool'] = test_browser_service(region)
    
    return results


def print_test_results(results: Dict[str, Tuple[bool, str]]):
    """
    打印测试结果
    
    Args:
        results: 测试结果字典
    """
    print("\n" + "=" * 70)
    print("AgentCore 服务测试结果")
    print("=" * 70)
    
    total = len(results)
    passed = sum(1 for success, _ in results.values() if success)
    
    for service, (success, message) in results.items():
        print(f"\n【{service}】")
        print(message)
    
    print("\n" + "=" * 70)
    print(f"测试总结: {passed}/{total} 通过")
    print("=" * 70)
    
    return passed == total


def interactive_mode():
    """
    交互式测试模式
    
    允许用户选择要测试的服务
    """
    print("\n" + "=" * 70)
    print("AgentCore 本地测试 - 交互式模式")
    print("=" * 70)
    
    # 检查环境
    venv_ok, venv_msg = check_virtual_environment()
    print(f"\n{venv_msg}")
    
    aws_ok, aws_msg = check_aws_credentials()
    print(f"\n{aws_msg}")
    
    if not aws_ok:
        print("\n请先配置 AWS 凭证后再运行测试")
        return
    
    env_vars = check_environment_variables()
    print(f"\n环境变量:")
    for key, value in env_vars.items():
        print(f"  {key}: {value if value else '未设置'}")
    
    # 菜单
    while True:
        print("\n" + "-" * 70)
        print("请选择要测试的服务:")
        print("  1. Memory 服务")
        print("  2. Gateway 服务（天气查询）")
        print("  3. Code Interpreter 服务")
        print("  4. Browser Tool 服务")
        print("  5. 运行所有测试")
        print("  6. 启动代理（交互式对话）")
        print("  0. 退出")
        print("-" * 70)
        
        choice = input("\n请输入选项 (0-6): ").strip()
        
        if choice == '0':
            print("\n再见！")
            break
        elif choice == '1':
            if env_vars['MEMORY_ID']:
                success, msg = test_memory_service(env_vars['MEMORY_ID'], env_vars['AWS_REGION'])
                print(f"\n{msg}")
            else:
                print("\n✗ 未配置 MEMORY_ID")
        elif choice == '2':
            success, msg = test_gateway_service(env_vars['GATEWAY_CONFIG_FILE'])
            print(f"\n{msg}")
        elif choice == '3':
            success, msg = test_code_interpreter_service(env_vars['AWS_REGION'])
            print(f"\n{msg}")
        elif choice == '4':
            success, msg = test_browser_service(env_vars['AWS_REGION'])
            print(f"\n{msg}")
        elif choice == '5':
            results = run_all_tests(env_vars)
            print_test_results(results)
        elif choice == '6':
            print("\n启动代理...")
            import agent
            agent.main()
            break
        else:
            print("\n无效的选项，请重试")


def main():
    """
    主函数
    """
    parser = argparse.ArgumentParser(description='AgentCore 本地运行和测试脚本')
    parser.add_argument('--interactive', '-i', action='store_true', help='交互式模式')
    parser.add_argument('--test', '-t', choices=['memory', 'gateway', 'code', 'browser'], 
                       help='只测试指定服务')
    
    args = parser.parse_args()
    
    # 交互式模式
    if args.interactive:
        interactive_mode()
        return
    
    # 检查环境
    print("=" * 70)
    print("AgentCore 本地运行和测试")
    print("=" * 70)
    
    venv_ok, venv_msg = check_virtual_environment()
    print(f"\n{venv_msg}")
    
    if not venv_ok:
        print("\n警告: 建议在虚拟环境中运行")
        print("创建虚拟环境: python -m venv .venv")
        print("激活虚拟环境: source .venv/bin/activate  # macOS/Linux")
        print("              .venv\\Scripts\\activate     # Windows")
    
    aws_ok, aws_msg = check_aws_credentials()
    print(f"\n{aws_msg}")
    
    if not aws_ok:
        print("\n错误: 请先配置 AWS 凭证")
        print("运行: aws configure")
        sys.exit(1)
    
    env_vars = check_environment_variables()
    print(f"\n环境变量:")
    for key, value in env_vars.items():
        print(f"  {key}: {value if value else '未设置'}")
    
    # 单个服务测试
    if args.test:
        print(f"\n测试 {args.test} 服务...")
        
        if args.test == 'memory':
            if env_vars['MEMORY_ID']:
                success, msg = test_memory_service(env_vars['MEMORY_ID'], env_vars['AWS_REGION'])
                print(f"\n{msg}")
                sys.exit(0 if success else 1)
            else:
                print("\n✗ 未配置 MEMORY_ID")
                sys.exit(1)
        elif args.test == 'gateway':
            success, msg = test_gateway_service(env_vars['GATEWAY_CONFIG_FILE'])
            print(f"\n{msg}")
            sys.exit(0 if success else 1)
        elif args.test == 'code':
            success, msg = test_code_interpreter_service(env_vars['AWS_REGION'])
            print(f"\n{msg}")
            sys.exit(0 if success else 1)
        elif args.test == 'browser':
            success, msg = test_browser_service(env_vars['AWS_REGION'])
            print(f"\n{msg}")
            sys.exit(0 if success else 1)
    
    # 运行所有测试
    print("\n开始测试所有 AgentCore 服务...")
    results = run_all_tests(env_vars)
    all_passed = print_test_results(results)
    
    if all_passed:
        print("\n✓ 所有测试通过！代理已准备好运行。")
        print("\n启动代理:")
        print("  python agent.py")
        sys.exit(0)
    else:
        print("\n✗ 部分测试失败，请检查配置和服务状态。")
        sys.exit(1)


if __name__ == "__main__":
    main()
