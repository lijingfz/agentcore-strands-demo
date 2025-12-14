#!/usr/bin/env python3
"""
代理结构验证测试

验证 agent.py 文件的结构和配置是否正确，
不需要实际安装依赖包。
"""

import ast
import sys


def test_agent_file_structure():
    """测试 agent.py 文件结构"""
    print("测试 1: 验证 agent.py 文件结构...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
            tree = ast.parse(content)
        
        # 检查必需的导入
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                imports.append(node.module)
        
        required_imports = ['strands', 'strands.models', 'bedrock_agentcore.runtime']
        for req in required_imports:
            if req not in imports:
                print(f"✗ 缺少必需的导入: {req}")
                return False
        
        print("✓ 所有必需的导入都存在")
        
        # 检查必需的函数
        functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        
        if 'invoke' not in functions:
            print("✗ 缺少 invoke 函数")
            return False
        
        if 'main' not in functions:
            print("✗ 缺少 main 函数")
            return False
        
        print("✓ 所有必需的函数都存在")
        
        # 检查模型配置
        if 'global.anthropic.claude-sonnet-4-5-20250929-v1:0' not in content:
            print("✗ 模型 ID 配置不正确")
            return False
        
        print("✓ 模型 ID 配置正确")
        
        # 检查 BedrockModel 配置参数
        if 'temperature' not in content:
            print("✗ 缺少 temperature 参数")
            return False
        
        if 'max_tokens' not in content:
            print("✗ 缺少 max_tokens 参数")
            return False
        
        print("✓ 模型参数配置完整")
        
        # 检查 BedrockAgentCoreApp
        if 'BedrockAgentCoreApp' not in content:
            print("✗ 缺少 BedrockAgentCoreApp")
            return False
        
        if '@app.entrypoint' not in content:
            print("✗ 缺少 @app.entrypoint 装饰器")
            return False
        
        print("✓ BedrockAgentCoreApp 配置正确")
        
        # 检查系统提示词
        if 'SYSTEM_PROMPT' not in content:
            print("✗ 缺少系统提示词")
            return False
        
        print("✓ 系统提示词已定义")
        
        # 检查 Agent 创建
        if 'Agent(' not in content:
            print("✗ 缺少 Agent 创建")
            return False
        
        print("✓ Agent 创建代码存在")
        
        return True
        
    except Exception as e:
        print(f"✗ 文件结构验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_invoke_function_signature():
    """测试 invoke 函数签名"""
    print("\n测试 2: 验证 invoke 函数签名...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
            tree = ast.parse(content)
        
        # 查找 invoke 函数
        invoke_func = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == 'invoke':
                invoke_func = node
                break
        
        if not invoke_func:
            print("✗ 未找到 invoke 函数")
            return False
        
        # 检查参数
        args = [arg.arg for arg in invoke_func.args.args]
        if 'payload' not in args or 'context' not in args:
            print(f"✗ invoke 函数参数不正确: {args}")
            return False
        
        print(f"✓ invoke 函数签名正确: {args}")
        
        # 检查是否有装饰器
        if not invoke_func.decorator_list:
            print("✗ invoke 函数缺少装饰器")
            return False
        
        print("✓ invoke 函数有装饰器")
        
        return True
        
    except Exception as e:
        print(f"✗ 函数签名验证失败: {e}")
        return False


def test_error_handling():
    """测试错误处理"""
    print("\n测试 3: 验证错误处理...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否有 try-except 块
        if 'try:' not in content or 'except' not in content:
            print("✗ 缺少错误处理")
            return False
        
        print("✓ 包含错误处理代码")
        
        # 检查日志记录
        if 'logging' not in content or 'logger' not in content:
            print("✗ 缺少日志记录")
            return False
        
        print("✓ 包含日志记录")
        
        return True
        
    except Exception as e:
        print(f"✗ 错误处理验证失败: {e}")
        return False


def test_configuration():
    """测试配置"""
    print("\n测试 4: 验证配置...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查 AWS 区域配置
        if 'AWS_REGION' not in content:
            print("✗ 缺少 AWS_REGION 配置")
            return False
        
        print("✓ AWS_REGION 配置存在")
        
        # 检查环境变量读取
        if 'os.getenv' not in content:
            print("✗ 缺少环境变量读取")
            return False
        
        print("✓ 使用环境变量配置")
        
        # 检查会话管理
        if 'session_id' not in content:
            print("✗ 缺少会话 ID 管理")
            return False
        
        print("✓ 包含会话 ID 管理")
        
        return True
        
    except Exception as e:
        print(f"✗ 配置验证失败: {e}")
        return False


def test_requirements_coverage():
    """测试需求覆盖"""
    print("\n测试 5: 验证需求覆盖...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 需求 1.1: 使用 Strands Agent 框架
        if 'from strands import Agent' not in content:
            print("✗ 需求 1.1: 未使用 Strands Agent 框架")
            return False
        print("✓ 需求 1.1: 使用 Strands Agent 框架")
        
        # 需求 1.2: 配置 Bedrock Claude 模型
        if 'BedrockModel' not in content:
            print("✗ 需求 1.2: 未配置 Bedrock 模型")
            return False
        if 'global.anthropic.claude-sonnet-4-5-20250929-v1:0' not in content:
            print("✗ 需求 1.2: 模型 ID 不正确")
            return False
        print("✓ 需求 1.2: 配置 Bedrock Claude 模型")
        
        # 需求 1.3: 处理用户输入和生成响应
        if 'agent(' not in content:
            print("✗ 需求 1.3: 未实现用户输入处理")
            return False
        if 'response' not in content:
            print("✗ 需求 1.3: 未实现响应生成")
            return False
        print("✓ 需求 1.3: 实现用户输入处理和响应生成")
        
        # 需求 1.4: BedrockAgentCoreApp 入口点
        if 'BedrockAgentCoreApp' not in content:
            print("✗ 需求 1.4: 未添加 BedrockAgentCoreApp")
            return False
        if '@app.entrypoint' not in content:
            print("✗ 需求 1.4: 未添加入口点装饰器")
            return False
        print("✓ 需求 1.4: 添加 BedrockAgentCoreApp 入口点")
        
        return True
        
    except Exception as e:
        print(f"✗ 需求覆盖验证失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("代理结构验证测试")
    print("=" * 60)
    
    tests = [
        test_agent_file_structure,
        test_invoke_function_signature,
        test_error_handling,
        test_configuration,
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
        print("\n✓ 所有结构验证测试通过！")
        print("\n注意：要运行实际功能测试，需要先安装依赖：")
        print("  pip install -r requirements.txt")
        return 0
    else:
        print("\n✗ 部分测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
