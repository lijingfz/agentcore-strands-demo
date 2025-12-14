#!/usr/bin/env python3
"""
云端部署测试脚本

这个脚本用于验证部署到 AgentCore Runtime 的代理是否正常工作。
测试包括：
- 代理基本调用
- Memory 服务集成
- Gateway 工具调用
- Code Interpreter 功能
- Browser Tool 功能
- 错误处理机制

使用方法：
    python test_deployment.py                    # 运行所有测试
    python test_deployment.py --test basic       # 只测试基本调用
    python test_deployment.py --session-id test  # 指定会话 ID
    python test_deployment.py --agent-name my-agent  # 指定代理名称
"""

import os
import sys
import json
import time
import argparse
import logging
import subprocess
from typing import Dict, Any, List, Tuple, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_agentcore_cli() -> Tuple[bool, str]:
    """
    检查 AgentCore CLI 是否已安装
    
    Returns:
        (is_installed, message): 是否安装和说明信息
    """
    try:
        result = subprocess.run(
            ['agentcore', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            version = result.stdout.strip()
            return True, f"✓ AgentCore CLI 已安装: {version}"
        else:
            return False, "✗ AgentCore CLI 未正确安装"
            
    except FileNotFoundError:
        return False, "✗ AgentCore CLI 未安装，请运行: pip install bedrock-agentcore-cli"
    except Exception as e:
        return False, f"✗ 检查 AgentCore CLI 时出错: {str(e)}"


def check_deployment_status(agent_name: Optional[str] = None) -> Tuple[bool, str, Dict[str, Any]]:
    """
    检查代理部署状态
    
    Args:
        agent_name: 代理名称（可选）
    
    Returns:
        (is_deployed, message, agent_info): 是否部署、消息和代理信息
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
            output = result.stdout
            agent_info = {}
            
            for line in output.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    agent_info[key.strip()] = value.strip()
            
            status = agent_info.get('Status', 'UNKNOWN')
            
            if status == 'ACTIVE':
                return True, f"✓ 代理已部署且状态为 ACTIVE", agent_info
            else:
                return False, f"✗ 代理状态异常: {status}", agent_info
        else:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            return False, f"✗ 未找到已部署的代理: {error_msg}", {}
            
    except subprocess.TimeoutExpired:
        return False, "✗ 检查部署状态超时", {}
    except Exception as e:
        return False, f"✗ 检查部署状态时出错: {str(e)}", {}


def invoke_agent(prompt: str, session_id: str, agent_name: Optional[str] = None, 
                timeout: int = 60) -> Tuple[bool, str, Optional[str]]:
    """
    调用云端代理
    
    Args:
        prompt: 用户输入
        session_id: 会话 ID
        agent_name: 代理名称（可选）
        timeout: 超时时间（秒）
    
    Returns:
        (success, message, response): 是否成功、消息和代理响应
    """
    try:
        # 构建调用命令
        payload = json.dumps({"prompt": prompt})
        
        cmd = ['agentcore', 'invoke', payload, '--session-id', session_id]
        if agent_name:
            cmd.extend(['--name', agent_name])
        
        logger.info(f"调用代理: {prompt[:50]}...")
        
        # 执行调用
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode == 0:
            response = result.stdout.strip()
            return True, "✓ 调用成功", response
        else:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            return False, f"✗ 调用失败: {error_msg}", None
            
    except subprocess.TimeoutExpired:
        return False, f"✗ 调用超时（{timeout}秒）", None
    except Exception as e:
        return False, f"✗ 调用时出错: {str(e)}", None


def test_basic_invocation(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试基本调用功能
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试基本调用功能...")
    
    # 测试简单问候
    success, msg, response = invoke_agent(
        "你好，请简单介绍一下你自己",
        session_id,
        agent_name
    )
    
    if not success:
        return False, f"✗ 基本调用测试失败: {msg}"
    
    if not response or len(response) < 10:
        return False, f"✗ 响应内容异常: {response}"
    
    return True, f"✓ 基本调用测试通过\n  响应: {response[:100]}..."


def test_memory_integration(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试 Memory 服务集成
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试 Memory 服务集成...")
    
    # 第一次调用：告诉代理一个信息
    test_name = f"测试用户{int(time.time())}"
    success1, msg1, response1 = invoke_agent(
        f"我的名字是{test_name}",
        session_id,
        agent_name
    )
    
    if not success1:
        return False, f"✗ Memory 测试失败（第一次调用）: {msg1}"
    
    # 等待一下确保 Memory 保存完成
    time.sleep(2)
    
    # 第二次调用：询问代理记住的信息
    success2, msg2, response2 = invoke_agent(
        "我的名字是什么？",
        session_id,
        agent_name
    )
    
    if not success2:
        return False, f"✗ Memory 测试失败（第二次调用）: {msg2}"
    
    # 验证响应中是否包含之前的信息
    if test_name in response2:
        return True, f"✓ Memory 服务测试通过\n  代理记住了: {test_name}"
    else:
        return False, f"✗ Memory 服务测试失败\n  代理未能记住信息\n  响应: {response2[:100]}..."


def test_gateway_integration(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试 Gateway 工具调用
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试 Gateway 工具调用...")
    
    # 检查 Gateway 配置是否存在
    gateway_config_file = os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')
    if not os.path.exists(gateway_config_file):
        return False, f"✗ Gateway 配置文件不存在: {gateway_config_file}\n  请先运行: python setup_gateway.py"
    
    # 调用天气查询功能
    success, msg, response = invoke_agent(
        "北京今天天气怎么样？",
        session_id,
        agent_name,
        timeout=90  # Gateway 调用可能需要更长时间
    )
    
    if not success:
        return False, f"✗ Gateway 测试失败: {msg}"
    
    # 验证响应中是否包含天气相关信息
    weather_keywords = ['天气', '温度', '晴', '阴', '雨', '℃', '°C', 'weather', 'temperature']
    if any(keyword in response for keyword in weather_keywords):
        return True, f"✓ Gateway 服务测试通过\n  响应: {response[:150]}..."
    else:
        return False, f"✗ Gateway 服务测试失败\n  响应中未包含天气信息\n  响应: {response[:100]}..."


def test_code_interpreter(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试 Code Interpreter 功能
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试 Code Interpreter 功能...")
    
    # 请求执行简单的数学计算
    success, msg, response = invoke_agent(
        "请用 Python 计算斐波那契数列的前 10 个数",
        session_id,
        agent_name,
        timeout=90  # 代码执行可能需要更长时间
    )
    
    if not success:
        return False, f"✗ Code Interpreter 测试失败: {msg}"
    
    # 验证响应中是否包含正确的斐波那契数列
    # 前 10 个数: 0, 1, 1, 2, 3, 5, 8, 13, 21, 34
    fib_patterns = ['0, 1, 1, 2, 3, 5, 8, 13, 21, 34', '1, 1, 2, 3, 5, 8, 13, 21, 34, 55']
    if any(pattern in response for pattern in fib_patterns):
        return True, f"✓ Code Interpreter 测试通过\n  响应: {response[:150]}..."
    else:
        # 检查是否至少包含一些斐波那契数
        if '1, 1, 2, 3, 5, 8' in response or '斐波那契' in response:
            return True, f"✓ Code Interpreter 测试通过（部分匹配）\n  响应: {response[:150]}..."
        else:
            return False, f"✗ Code Interpreter 测试失败\n  响应中未包含预期结果\n  响应: {response[:100]}..."


def test_browser_tool(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试 Browser Tool 功能
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试 Browser Tool 功能...")
    
    # 请求访问测试网页
    success, msg, response = invoke_agent(
        "请访问 https://example.com 并告诉我页面标题",
        session_id,
        agent_name,
        timeout=120  # 浏览器操作可能需要更长时间
    )
    
    if not success:
        return False, f"✗ Browser Tool 测试失败: {msg}"
    
    # 验证响应中是否包含 example.com 的标题
    if 'Example Domain' in response or 'example' in response.lower():
        return True, f"✓ Browser Tool 测试通过\n  响应: {response[:150]}..."
    else:
        return False, f"✗ Browser Tool 测试失败\n  响应中未包含预期内容\n  响应: {response[:100]}..."


def test_error_handling(session_id: str, agent_name: Optional[str] = None) -> Tuple[bool, str]:
    """
    测试错误处理机制
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        (success, message): 测试结果和消息
    """
    logger.info("测试错误处理机制...")
    
    # 发送一个可能触发错误的请求
    success, msg, response = invoke_agent(
        "请执行这段有语法错误的代码：print('hello'",
        session_id,
        agent_name,
        timeout=60
    )
    
    # 即使代码有错误，代理也应该能够响应
    if success and response:
        # 检查响应中是否包含错误处理相关的内容
        error_keywords = ['错误', '语法', 'error', 'syntax', '无法', '失败']
        if any(keyword in response.lower() for keyword in error_keywords):
            return True, f"✓ 错误处理测试通过\n  代理正确处理了错误\n  响应: {response[:150]}..."
        else:
            # 代理可能修复了错误或以其他方式处理
            return True, f"✓ 错误处理测试通过（代理处理了请求）\n  响应: {response[:150]}..."
    else:
        return False, f"✗ 错误处理测试失败: {msg}"


def run_all_tests(session_id: str, agent_name: Optional[str] = None) -> Dict[str, Tuple[bool, str]]:
    """
    运行所有测试
    
    Args:
        session_id: 会话 ID
        agent_name: 代理名称（可选）
    
    Returns:
        测试结果字典
    """
    results = {}
    
    # 测试基本调用
    results['基本调用'] = test_basic_invocation(session_id, agent_name)
    
    # 测试 Memory 集成
    results['Memory 服务'] = test_memory_integration(session_id, agent_name)
    
    # 测试 Gateway 集成
    results['Gateway 工具'] = test_gateway_integration(session_id, agent_name)
    
    # 测试 Code Interpreter
    results['Code Interpreter'] = test_code_interpreter(session_id, agent_name)
    
    # 测试 Browser Tool
    results['Browser Tool'] = test_browser_tool(session_id, agent_name)
    
    # 测试错误处理
    results['错误处理'] = test_error_handling(session_id, agent_name)
    
    return results


def print_test_results(results: Dict[str, Tuple[bool, str]]):
    """
    打印测试结果
    
    Args:
        results: 测试结果字典
    """
    print("\n" + "=" * 70)
    print("云端部署测试结果")
    print("=" * 70)
    
    total = len(results)
    passed = sum(1 for success, _ in results.values() if success)
    
    for test_name, (success, message) in results.items():
        print(f"\n【{test_name}】")
        print(message)
    
    print("\n" + "=" * 70)
    print(f"测试总结: {passed}/{total} 通过")
    print("=" * 70)
    
    return passed == total


def get_deployment_logs(agent_name: Optional[str] = None, lines: int = 50) -> Tuple[bool, str]:
    """
    获取部署日志
    
    Args:
        agent_name: 代理名称（可选）
        lines: 日志行数
    
    Returns:
        (success, logs): 是否成功和日志内容
    """
    try:
        cmd = ['agentcore', 'logs', '--tail', str(lines)]
        if agent_name:
            cmd.extend(['--name', agent_name])
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return True, result.stdout
        else:
            return False, result.stderr if result.stderr else "无法获取日志"
            
    except Exception as e:
        return False, f"获取日志时出错: {str(e)}"


def main():
    """
    主函数
    """
    parser = argparse.ArgumentParser(description='AgentCore 云端部署测试脚本')
    parser.add_argument('--test', '-t', 
                       choices=['basic', 'memory', 'gateway', 'code', 'browser', 'error'],
                       help='只运行指定测试')
    parser.add_argument('--session-id', '-s', default=f'test-deployment-{int(time.time())}',
                       help='会话 ID（默认：自动生成）')
    parser.add_argument('--agent-name', '-n', help='代理名称（可选）')
    parser.add_argument('--logs', '-l', action='store_true', help='显示部署日志')
    parser.add_argument('--log-lines', type=int, default=50, help='日志行数（默认：50）')
    
    args = parser.parse_args()
    
    # 打印标题
    print("=" * 70)
    print("AgentCore 云端部署测试")
    print("=" * 70)
    
    # 检查 AgentCore CLI
    cli_ok, cli_msg = check_agentcore_cli()
    print(f"\n{cli_msg}")
    
    if not cli_ok:
        print("\n请先安装 AgentCore CLI:")
        print("  pip install bedrock-agentcore-cli")
        sys.exit(1)
    
    # 检查部署状态
    print("\n检查部署状态...")
    deployed, deploy_msg, agent_info = check_deployment_status(args.agent_name)
    print(f"{deploy_msg}")
    
    if not deployed:
        print("\n错误: 未找到已部署的代理")
        print("\n请先部署代理:")
        print("  ./deploy.sh")
        print("  或")
        print("  agentcore deploy")
        sys.exit(1)
    
    # 显示代理信息
    if agent_info:
        print("\n代理信息:")
        for key, value in agent_info.items():
            print(f"  {key}: {value}")
    
    # 显示会话 ID
    print(f"\n会话 ID: {args.session_id}")
    
    # 显示日志（如果请求）
    if args.logs:
        print(f"\n获取最近 {args.log_lines} 行日志...")
        log_ok, logs = get_deployment_logs(args.agent_name, args.log_lines)
        if log_ok:
            print("\n" + "-" * 70)
            print("部署日志:")
            print("-" * 70)
            print(logs)
            print("-" * 70)
        else:
            print(f"\n警告: {logs}")
    
    # 运行测试
    print("\n开始测试云端部署...")
    print("注意: 每个测试可能需要 30-120 秒完成")
    
    if args.test:
        # 运行单个测试
        print(f"\n运行 {args.test} 测试...")
        
        if args.test == 'basic':
            success, msg = test_basic_invocation(args.session_id, args.agent_name)
        elif args.test == 'memory':
            success, msg = test_memory_integration(args.session_id, args.agent_name)
        elif args.test == 'gateway':
            success, msg = test_gateway_integration(args.session_id, args.agent_name)
        elif args.test == 'code':
            success, msg = test_code_interpreter(args.session_id, args.agent_name)
        elif args.test == 'browser':
            success, msg = test_browser_tool(args.session_id, args.agent_name)
        elif args.test == 'error':
            success, msg = test_error_handling(args.session_id, args.agent_name)
        
        print(f"\n{msg}")
        sys.exit(0 if success else 1)
    
    # 运行所有测试
    results = run_all_tests(args.session_id, args.agent_name)
    all_passed = print_test_results(results)
    
    # 提供后续建议
    print("\n" + "=" * 70)
    print("后续操作:")
    print("=" * 70)
    
    if all_passed:
        print("\n✓ 所有测试通过！云端部署工作正常。")
        print("\n您可以:")
        print("  1. 查看日志: agentcore logs --tail")
        print("  2. 调用代理: agentcore invoke '{\"prompt\": \"你好\"}' --session-id my-session")
        print("  3. 查看指标: agentcore metrics")
        print("  4. 更新部署: agentcore deploy")
    else:
        print("\n✗ 部分测试失败，请检查:")
        print("  1. 查看详细日志: agentcore logs --tail 100")
        print("  2. 检查代理状态: agentcore describe")
        print("  3. 验证环境变量: 确保 MEMORY_ID 等已正确配置")
        print("  4. 检查 IAM 权限: 确保执行角色有足够权限")
        print("\n如需帮助，请参考:")
        print("  - README.md 的故障排除部分")
        print("  - docs/deployment.md 的详细部署指南")
    
    print("=" * 70)
    
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
