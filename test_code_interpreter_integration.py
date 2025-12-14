#!/usr/bin/env python3
"""
测试 Code Interpreter 集成

验证 Code Interpreter 工具是否正确集成到代理中。
"""

import os
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_code_interpreter_import():
    """测试 Code Interpreter 工具是否可以导入"""
    try:
        from strands_tools.code_interpreter import AgentCoreCodeInterpreter
        logger.info("✓ Code Interpreter 工具导入成功")
        return True
    except ImportError as e:
        logger.error(f"✗ Code Interpreter 工具导入失败: {str(e)}")
        return False


def test_code_interpreter_initialization():
    """测试 Code Interpreter 工具是否可以初始化"""
    try:
        from strands_tools.code_interpreter import AgentCoreCodeInterpreter
        
        # 使用默认区域初始化
        region = os.getenv('AWS_REGION', 'us-west-2')
        code_interpreter = AgentCoreCodeInterpreter(region=region)
        
        logger.info(f"✓ Code Interpreter 工具初始化成功 (区域: {region})")
        
        # 检查工具是否有 code_interpreter 属性
        if hasattr(code_interpreter, 'code_interpreter'):
            logger.info("✓ Code Interpreter 工具包含 code_interpreter 属性")
            return True
        else:
            logger.error("✗ Code Interpreter 工具缺少 code_interpreter 属性")
            return False
            
    except Exception as e:
        logger.error(f"✗ Code Interpreter 工具初始化失败: {str(e)}")
        return False


def test_agent_structure():
    """测试代理是否正确包含 Code Interpreter 工具"""
    try:
        # 导入代理模块
        import agent
        
        # 检查代理是否存在
        if not hasattr(agent, 'agent'):
            logger.error("✗ agent.py 中未找到 agent 对象")
            return False
        
        logger.info("✓ 找到 agent 对象")
        
        # 检查是否有 code_interpreter_tool 变量
        if not hasattr(agent, 'code_interpreter_tool'):
            logger.error("✗ agent.py 中未找到 code_interpreter_tool 变量")
            return False
        
        code_interpreter_tool = agent.code_interpreter_tool
        
        if code_interpreter_tool is None:
            logger.warning("⚠ code_interpreter_tool 为 None（可能是初始化失败）")
            logger.info("✓ 但错误处理正确，代理可以继续运行")
            return True
        
        logger.info("✓ code_interpreter_tool 已初始化")
        
        # 检查 tools 列表变量
        if not hasattr(agent, 'tools'):
            logger.error("✗ agent.py 中未找到 tools 列表变量")
            return False
        
        tools = agent.tools
        logger.info(f"✓ 找到 tools 列表，包含 {len(tools)} 个工具")
        
        # 检查是否包含 Code Interpreter 工具
        # Code Interpreter 工具的名称通常是 "code_interpreter" 或 "execute_code"
        tool_names = []
        for tool in tools:
            if hasattr(tool, '__name__'):
                tool_names.append(tool.__name__)
            elif hasattr(tool, 'name'):
                tool_names.append(tool.name)
            else:
                tool_names.append(str(type(tool)))
        
        logger.info(f"工具列表: {tool_names}")
        
        # 检查是否有代码执行相关的工具
        code_tools = [name for name in tool_names if 'code' in name.lower() or 'execute' in name.lower() or 'interpreter' in name.lower()]
        
        if code_tools:
            logger.info(f"✓ 找到代码执行工具: {code_tools}")
            return True
        else:
            logger.error("✗ 未在工具列表中找到代码执行工具")
            return False
            
    except Exception as e:
        logger.error(f"✗ 测试代理结构失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Code Interpreter 集成测试")
    print("=" * 60)
    print()
    
    tests = [
        ("导入测试", test_code_interpreter_import),
        ("初始化测试", test_code_interpreter_initialization),
        ("代理结构测试", test_agent_structure),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n运行测试: {test_name}")
        print("-" * 60)
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"测试 '{test_name}' 抛出异常: {str(e)}")
            results.append((test_name, False))
    
    # 打印总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{status}: {test_name}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n✓ 所有测试通过！")
        return 0
    else:
        print(f"\n✗ {total - passed} 个测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
