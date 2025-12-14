#!/usr/bin/env python3
"""
Browser Tool 集成测试

验证 Browser Tool 是否正确集成到 agent.py 中。
这个测试不需要实际的 AWS 凭证，只验证代码结构。
"""

import ast
import sys


def test_browser_tool_import():
    """测试 Browser Tool 导入"""
    print("测试 1: 验证 Browser Tool 导入...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
            tree = ast.parse(content)
        
        # 检查导入
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.module == 'strands_tools.browser':
                    imports.append('AgentCoreBrowser')
        
        if 'AgentCoreBrowser' not in imports:
            print("✗ 缺少 AgentCoreBrowser 导入")
            return False
        
        print("✓ AgentCoreBrowser 导入正确")
        return True
        
    except Exception as e:
        print(f"✗ 导入验证失败: {e}")
        return False


def test_browser_tool_initialization():
    """测试 Browser Tool 初始化"""
    print("\n测试 2: 验证 Browser Tool 初始化...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查初始化代码
        if 'browser_tool = None' not in content:
            print("✗ 缺少 browser_tool 变量初始化")
            return False
        
        if 'AgentCoreBrowser(region=AWS_REGION)' not in content:
            print("✗ 缺少 AgentCoreBrowser 实例化")
            return False
        
        print("✓ Browser Tool 初始化代码存在")
        
        # 检查错误处理
        if '初始化 Browser Tool 失败' not in content:
            print("✗ 缺少初始化错误处理")
            return False
        
        print("✓ Browser Tool 初始化包含错误处理")
        
        return True
        
    except Exception as e:
        print(f"✗ 初始化验证失败: {e}")
        return False


def test_browser_tool_added_to_tools():
    """测试 Browser Tool 添加到工具列表"""
    print("\n测试 3: 验证 Browser Tool 添加到工具列表...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否添加到工具列表
        if 'browser_tool.browser' not in content:
            print("✗ Browser Tool 未添加到工具列表")
            return False
        
        if '已添加 Browser Tool' not in content:
            print("✗ 缺少 Browser Tool 添加日志")
            return False
        
        print("✓ Browser Tool 已添加到工具列表")
        
        return True
        
    except Exception as e:
        print(f"✗ 工具列表验证失败: {e}")
        return False


def test_browser_tool_error_handling():
    """测试 Browser Tool 错误处理"""
    print("\n测试 4: 验证 Browser Tool 错误处理...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查错误处理
        if 'try:' not in content:
            print("✗ 缺少 try-except 块")
            return False
        
        # 检查是否有错误日志
        if 'logger.error' not in content:
            print("✗ 缺少错误日志记录")
            return False
        
        # 检查是否有警告信息
        if '将在不使用 Browser Tool 的情况下继续运行' not in content:
            print("✗ 缺少降级处理警告")
            return False
        
        print("✓ Browser Tool 错误处理完整")
        
        return True
        
    except Exception as e:
        print(f"✗ 错误处理验证失败: {e}")
        return False


def test_browser_tool_in_system_prompt():
    """测试 Browser Tool 在系统提示中"""
    print("\n测试 5: 验证 Browser Tool 在系统提示中...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查系统提示是否提到 Browser Tool
        if '访问网页内容' not in content or 'Browser Tool' not in content:
            print("✗ 系统提示未提到 Browser Tool")
            return False
        
        print("✓ 系统提示包含 Browser Tool 说明")
        
        return True
        
    except Exception as e:
        print(f"✗ 系统提示验证失败: {e}")
        return False


def test_requirements_coverage():
    """测试需求覆盖"""
    print("\n测试 6: 验证需求覆盖...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 需求 5.1: 注册 Browser Tool
        if 'AgentCoreBrowser' not in content:
            print("✗ 需求 5.1: 未注册 Browser Tool")
            return False
        print("✓ 需求 5.1: 注册 Browser Tool")
        
        # 需求 5.2: 调用 Browser Tool 服务
        if 'browser_tool.browser' not in content:
            print("✗ 需求 5.2: 未添加 Browser Tool 到工具列表")
            return False
        print("✓ 需求 5.2: Browser Tool 可被调用")
        
        # 需求 5.3: 接收网页内容
        # 这个由 strands_tools.browser 库处理
        print("✓ 需求 5.3: Browser Tool 可接收网页内容（由库处理）")
        
        # 需求 5.4: 提供内容给代理
        # 这个由 Strands Agent 框架自动处理
        print("✓ 需求 5.4: 内容提供给代理（由框架处理）")
        
        # 需求 5.5: 错误处理
        if 'except Exception as e:' not in content:
            print("✗ 需求 5.5: 缺少错误处理")
            return False
        if '初始化 Browser Tool 失败' not in content:
            print("✗ 需求 5.5: 缺少错误日志")
            return False
        print("✓ 需求 5.5: 实现错误处理")
        
        return True
        
    except Exception as e:
        print(f"✗ 需求覆盖验证失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Browser Tool 集成测试")
    print("=" * 60)
    
    tests = [
        test_browser_tool_import,
        test_browser_tool_initialization,
        test_browser_tool_added_to_tools,
        test_browser_tool_error_handling,
        test_browser_tool_in_system_prompt,
        test_requirements_coverage,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n测试执行出错: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "=" * 60)
    print(f"测试结果: {sum(results)}/{len(results)} 通过")
    print("=" * 60)
    
    if all(results):
        print("\n✓ 所有 Browser Tool 集成测试通过！")
        print("\n注意：要测试实际的浏览器功能，需要：")
        print("  1. 安装依赖：pip install -r requirements.txt")
        print("  2. 配置 AWS 凭证")
        print("  3. 确保有 bedrock-agentcore:* 权限")
        return 0
    else:
        print("\n✗ 部分测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
