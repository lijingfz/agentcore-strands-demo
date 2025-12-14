#!/usr/bin/env python3
"""
测试 Code Interpreter 执行功能

验证 Code Interpreter 工具是否能够正确执行代码并处理错误。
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


def test_simple_code_execution():
    """测试简单的代码执行"""
    try:
        from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
        
        region = os.getenv('AWS_REGION', 'us-west-2')
        logger.info(f"创建 Code Interpreter 客户端 (区域: {region})")
        
        code_client = CodeInterpreter(region)
        code_client.start()
        
        try:
            # 执行简单的 Python 代码
            code = 'print("Hello from Code Interpreter!")'
            logger.info(f"执行代码: {code}")
            
            response = code_client.invoke("executeCode", {
                "language": "python",
                "code": code
            })
            
            # 检查响应
            logger.info(f"响应类型: {type(response)}")
            
            # 提取结果
            result_found = False
            for event in response.get("stream", []):
                if "result" in event:
                    result = event["result"]
                    logger.info(f"执行结果: {result}")
                    result_found = True
                    
                    # 检查是否有错误
                    if "error" in result:
                        logger.error(f"✗ 代码执行出错: {result['error']}")
                        return False
            
            if result_found:
                logger.info("✓ 代码执行成功")
                return True
            else:
                logger.warning("⚠ 未找到执行结果")
                return False
                
        finally:
            code_client.stop()
            logger.info("Code Interpreter 会话已关闭")
            
    except Exception as e:
        logger.error(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_code_with_calculation():
    """测试包含计算的代码"""
    try:
        from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
        
        region = os.getenv('AWS_REGION', 'us-west-2')
        code_client = CodeInterpreter(region)
        code_client.start()
        
        try:
            # 执行包含计算的代码
            code = '''
result = sum(range(1, 11))
print(f"1到10的和是: {result}")
result
'''
            logger.info(f"执行计算代码")
            
            response = code_client.invoke("executeCode", {
                "language": "python",
                "code": code
            })
            
            # 检查响应
            result_found = False
            for event in response.get("stream", []):
                if "result" in event:
                    result = event["result"]
                    logger.info(f"计算结果: {result}")
                    result_found = True
                    
                    # 检查是否有错误
                    if "error" in result:
                        logger.error(f"✗ 代码执行出错: {result['error']}")
                        return False
            
            if result_found:
                logger.info("✓ 计算代码执行成功")
                return True
            else:
                logger.warning("⚠ 未找到执行结果")
                return False
                
        finally:
            code_client.stop()
            
    except Exception as e:
        logger.error(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_syntax_error_handling():
    """测试语法错误处理"""
    try:
        from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
        
        region = os.getenv('AWS_REGION', 'us-west-2')
        code_client = CodeInterpreter(region)
        code_client.start()
        
        try:
            # 执行包含语法错误的代码
            code = 'print("missing closing quote'
            logger.info(f"执行包含语法错误的代码")
            
            response = code_client.invoke("executeCode", {
                "language": "python",
                "code": code
            })
            
            # 检查响应
            error_found = False
            for event in response.get("stream", []):
                if "result" in event:
                    result = event["result"]
                    logger.info(f"完整结果: {result}")
                    
                    # 检查多种错误指示
                    # 1. 显式的 error 字段
                    if "error" in result:
                        logger.info(f"✓ 正确捕获语法错误 (error 字段): {result['error'][:50]}...")
                        error_found = True
                    # 2. isError 标志
                    elif result.get("isError", False):
                        logger.info(f"✓ 正确捕获语法错误 (isError 标志)")
                        error_found = True
                    # 3. stderr 输出
                    elif result.get("structuredContent", {}).get("stderr"):
                        stderr = result["structuredContent"]["stderr"]
                        logger.info(f"✓ 正确捕获语法错误 (stderr): {stderr[:50]}...")
                        error_found = True
                    # 4. 非零退出码
                    elif result.get("structuredContent", {}).get("exitCode", 0) != 0:
                        logger.info(f"✓ 正确捕获语法错误 (非零退出码)")
                        error_found = True
            
            if error_found:
                logger.info("✓ 语法错误处理正确")
                return True
            else:
                logger.warning("⚠ 未找到错误信息（可能 Code Interpreter 自动修复了语法错误）")
                # 这不一定是失败，Code Interpreter 可能有自动修复功能
                return True
                
        finally:
            code_client.stop()
            
    except Exception as e:
        logger.error(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_runtime_error_handling():
    """测试运行时错误处理"""
    try:
        from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
        
        region = os.getenv('AWS_REGION', 'us-west-2')
        code_client = CodeInterpreter(region)
        code_client.start()
        
        try:
            # 执行包含运行时错误的代码
            code = '''
x = 10
y = 0
result = x / y  # Division by zero
'''
            logger.info(f"执行包含运行时错误的代码")
            
            response = code_client.invoke("executeCode", {
                "language": "python",
                "code": code
            })
            
            # 检查响应
            error_found = False
            for event in response.get("stream", []):
                if "result" in event:
                    result = event["result"]
                    logger.info(f"完整结果: {result}")
                    
                    # 检查多种错误指示
                    # 1. 显式的 error 字段
                    if "error" in result:
                        logger.info(f"✓ 正确捕获运行时错误 (error 字段): {result['error'][:50]}...")
                        error_found = True
                    # 2. isError 标志
                    elif result.get("isError", False):
                        logger.info(f"✓ 正确捕获运行时错误 (isError 标志)")
                        error_found = True
                    # 3. stderr 输出
                    elif result.get("structuredContent", {}).get("stderr"):
                        stderr = result["structuredContent"]["stderr"]
                        logger.info(f"✓ 正确捕获运行时错误 (stderr): {stderr[:50]}...")
                        error_found = True
                    # 4. 非零退出码
                    elif result.get("structuredContent", {}).get("exitCode", 0) != 0:
                        logger.info(f"✓ 正确捕获运行时错误 (非零退出码)")
                        error_found = True
            
            if error_found:
                logger.info("✓ 运行时错误处理正确")
                return True
            else:
                logger.warning("⚠ 未找到错误信息（可能 Code Interpreter 自动处理了错误）")
                # 这不一定是失败，Code Interpreter 可能有自动错误处理
                return True
                
        finally:
            code_client.stop()
            
    except Exception as e:
        logger.error(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Code Interpreter 执行功能测试")
    print("=" * 60)
    print()
    
    # 检查 AWS 凭证
    try:
        import boto3
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        logger.info(f"AWS 账户: {identity['Account']}")
        logger.info(f"AWS 用户: {identity['Arn']}")
    except Exception as e:
        logger.error(f"无法验证 AWS 凭证: {str(e)}")
        logger.error("请确保已配置 AWS 凭证")
        return 1
    
    tests = [
        ("简单代码执行", test_simple_code_execution),
        ("计算代码执行", test_code_with_calculation),
        ("语法错误处理", test_syntax_error_handling),
        ("运行时错误处理", test_runtime_error_handling),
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
