#!/usr/bin/env python3
"""
Memory 集成测试

验证 Memory Hook 的功能：
- MemoryHook 类的存在和结构
- Memory 客户端初始化
- 环境变量配置
"""

import ast
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_memory_imports():
    """测试 Memory 相关导入"""
    print("测试 1: 验证 Memory 相关导入...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查必需的导入
        required_imports = [
            'from strands.hooks import HookProvider',
            'from bedrock_agentcore.memory import MemoryClient'
        ]
        
        for imp in required_imports:
            if imp not in content:
                print(f"✗ 缺少导入: {imp}")
                return False
        
        print("✓ 所有 Memory 相关导入都存在")
        return True
        
    except Exception as e:
        print(f"✗ 导入验证失败: {e}")
        return False


def test_memory_configuration():
    """测试 Memory 配置"""
    print("\n测试 2: 验证 Memory 配置...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查 MEMORY_ID 环境变量
        if 'MEMORY_ID' not in content:
            print("✗ 缺少 MEMORY_ID 配置")
            return False
        
        print("✓ MEMORY_ID 配置存在")
        
        # 检查 memory_client 初始化
        if 'memory_client = MemoryClient' not in content:
            print("✗ 缺少 memory_client 初始化")
            return False
        
        print("✓ memory_client 初始化存在")
        
        # 检查条件初始化（如果 MEMORY_ID 存在）
        if 'if MEMORY_ID:' not in content:
            print("✗ 缺少条件初始化逻辑")
            return False
        
        print("✓ 条件初始化逻辑存在")
        
        return True
        
    except Exception as e:
        print(f"✗ 配置验证失败: {e}")
        return False


def test_memory_hook_class():
    """测试 MemoryHook 类"""
    print("\n测试 3: 验证 MemoryHook 类...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
            tree = ast.parse(content)
        
        # 查找 MemoryHook 类
        memory_hook_class = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == 'MemoryHook':
                memory_hook_class = node
                break
        
        if not memory_hook_class:
            print("✗ 未找到 MemoryHook 类")
            return False
        
        print("✓ MemoryHook 类存在")
        
        # 检查继承 HookProvider
        if not memory_hook_class.bases:
            print("✗ MemoryHook 未继承任何类")
            return False
        
        base_name = memory_hook_class.bases[0]
        if isinstance(base_name, ast.Name) and base_name.id == 'HookProvider':
            print("✓ MemoryHook 继承 HookProvider")
        else:
            print("✗ MemoryHook 未继承 HookProvider")
            return False
        
        # 检查必需的方法
        methods = [node.name for node in memory_hook_class.body if isinstance(node, ast.FunctionDef)]
        
        required_methods = ['on_agent_initialized', 'on_message_added']
        for method in required_methods:
            if method not in methods:
                print(f"✗ 缺少方法: {method}")
                return False
        
        print(f"✓ 所有必需的方法都存在: {required_methods}")
        
        return True
        
    except Exception as e:
        print(f"✗ MemoryHook 类验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_on_agent_initialized():
    """测试 on_agent_initialized 方法"""
    print("\n测试 4: 验证 on_agent_initialized 方法...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查关键功能
        checks = [
            ('get_last_k_turns', '调用 get_last_k_turns'),
            ('session_id', '使用 session_id'),
            ('system_prompt', '更新 system_prompt'),
        ]
        
        for keyword, description in checks:
            if keyword not in content:
                print(f"✗ 缺少功能: {description}")
                return False
            print(f"✓ 包含功能: {description}")
        
        return True
        
    except Exception as e:
        print(f"✗ on_agent_initialized 验证失败: {e}")
        return False


def test_on_message_added():
    """测试 on_message_added 方法"""
    print("\n测试 5: 验证 on_message_added 方法...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查关键功能
        checks = [
            ('create_event', '调用 create_event'),
            ('session_id', '使用 session_id'),
            ('message', '处理 message'),
        ]
        
        for keyword, description in checks:
            if keyword not in content:
                print(f"✗ 缺少功能: {description}")
                return False
            print(f"✓ 包含功能: {description}")
        
        return True
        
    except Exception as e:
        print(f"✗ on_message_added 验证失败: {e}")
        return False


def test_hook_integration():
    """测试 Hook 集成到 Agent"""
    print("\n测试 6: 验证 Hook 集成...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查 hooks 列表创建
        if 'hooks = []' not in content:
            print("✗ 缺少 hooks 列表")
            return False
        
        print("✓ hooks 列表存在")
        
        # 检查 MemoryHook 添加
        if 'MemoryHook()' not in content:
            print("✗ 未添加 MemoryHook 到 hooks")
            return False
        
        print("✓ MemoryHook 已添加到 hooks")
        
        # 检查 Agent 使用 hooks
        if 'hooks=hooks' not in content:
            print("✗ Agent 未使用 hooks 参数")
            return False
        
        print("✓ Agent 使用 hooks 参数")
        
        return True
        
    except Exception as e:
        print(f"✗ Hook 集成验证失败: {e}")
        return False


def test_setup_memory_script():
    """测试 setup_memory.py 脚本"""
    print("\n测试 7: 验证 setup_memory.py 脚本...")
    
    try:
        if not os.path.exists('setup_memory.py'):
            print("✗ setup_memory.py 文件不存在")
            return False
        
        print("✓ setup_memory.py 文件存在")
        
        with open('setup_memory.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查关键功能
        checks = [
            ('MemoryClient', 'MemoryClient 导入'),
            ('create_memory_and_wait', 'create_memory_and_wait 调用'),
            ('userPreferenceMemoryStrategy', '用户偏好策略'),
            ('semanticMemoryStrategy', '语义记忆策略'),
            ('event_expiry_days', '事件过期配置'),
        ]
        
        for keyword, description in checks:
            if keyword not in content:
                print(f"✗ 缺少: {description}")
                return False
            print(f"✓ 包含: {description}")
        
        return True
        
    except Exception as e:
        print(f"✗ setup_memory.py 验证失败: {e}")
        return False


def test_error_handling():
    """测试错误处理"""
    print("\n测试 8: 验证错误处理...")
    
    try:
        with open('agent.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查 MemoryHook 中的错误处理
        # 应该在 on_agent_initialized 和 on_message_added 中都有 try-except
        
        # 简单检查：确保有足够的 try-except 块
        try_count = content.count('try:')
        except_count = content.count('except')
        
        if try_count < 3 or except_count < 3:
            print(f"✗ 错误处理不足 (try: {try_count}, except: {except_count})")
            return False
        
        print(f"✓ 包含足够的错误处理 (try: {try_count}, except: {except_count})")
        
        # 检查日志记录
        if 'logger.error' not in content:
            print("✗ 缺少错误日志记录")
            return False
        
        print("✓ 包含错误日志记录")
        
        return True
        
    except Exception as e:
        print(f"✗ 错误处理验证失败: {e}")
        return False


def test_requirements_coverage():
    """测试需求覆盖"""
    print("\n测试 9: 验证需求覆盖...")
    
    try:
        # 检查 agent.py
        with open('agent.py', 'r', encoding='utf-8') as f:
            agent_content = f.read()
        
        # 检查 setup_memory.py
        with open('setup_memory.py', 'r', encoding='utf-8') as f:
            setup_content = f.read()
        
        # 需求 2.1: 创建或连接到 Memory 资源
        if 'MemoryClient' not in agent_content:
            print("✗ 需求 2.1: 未初始化 Memory 客户端")
            return False
        if 'create_memory_and_wait' not in setup_content:
            print("✗ 需求 2.1: 未实现 Memory 资源创建")
            return False
        print("✓ 需求 2.1: 创建或连接到 Memory 资源")
        
        # 需求 2.2: 存储对话事件
        if 'create_event' not in agent_content:
            print("✗ 需求 2.2: 未实现对话事件存储")
            return False
        print("✓ 需求 2.2: 存储对话事件")
        
        # 需求 2.3: 检索相关知识
        if 'get_last_k_turns' not in agent_content:
            print("✗ 需求 2.3: 未实现知识检索")
            return False
        print("✓ 需求 2.3: 检索相关知识")
        
        # 需求 2.4: 使用 Memory API 持久化
        if 'memory_client' not in agent_content:
            print("✗ 需求 2.4: 未使用 Memory API")
            return False
        print("✓ 需求 2.4: 使用 Memory API 持久化")
        
        # 需求 2.5: 返回历史信息
        if 'system_prompt' not in agent_content or 'context' not in agent_content:
            print("✗ 需求 2.5: 未实现历史信息返回")
            return False
        print("✓ 需求 2.5: 返回历史信息")
        
        return True
        
    except Exception as e:
        print(f"✗ 需求覆盖验证失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Memory 集成测试")
    print("=" * 60)
    
    tests = [
        test_memory_imports,
        test_memory_configuration,
        test_memory_hook_class,
        test_on_agent_initialized,
        test_on_message_added,
        test_hook_integration,
        test_setup_memory_script,
        test_error_handling,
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
        print("\n✓ 所有 Memory 集成测试通过！")
        print("\n注意：这些是结构测试。要测试实际功能，需要：")
        print("  1. 安装依赖: pip install -r requirements.txt")
        print("  2. 配置 AWS 凭证: aws configure")
        print("  3. 创建 Memory 资源: python setup_memory.py")
        print("  4. 设置环境变量: export MEMORY_ID=your_memory_id")
        return 0
    else:
        print("\n✗ 部分测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
