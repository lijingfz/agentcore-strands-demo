#!/usr/bin/env python3
"""
Gateway 属性测试前置条件检查脚本

这个脚本检查运行 Gateway 属性测试所需的所有前置条件。

使用方法：
    python check_gateway_test_prerequisites.py
"""

import os
import sys
import json

def check_gateway_config():
    """检查 Gateway 配置文件"""
    print("1. 检查 Gateway 配置文件...")
    
    config_file = 'gateway_config.json'
    
    if not os.path.exists(config_file):
        print(f"   ✗ 配置文件不存在: {config_file}")
        print(f"   → 请运行: python setup_gateway.py")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        required_fields = ['gateway_url', 'access_token', 'gateway_id']
        missing_fields = [f for f in required_fields if f not in config]
        
        if missing_fields:
            print(f"   ✗ 配置缺少必需字段: {', '.join(missing_fields)}")
            return False
        
        print(f"   ✓ 配置文件存在且有效")
        print(f"     Gateway ID: {config.get('gateway_id', 'N/A')}")
        print(f"     Gateway URL: {config.get('gateway_url', 'N/A')}")
        
        # 检查是否有目标
        targets = config.get('targets', [])
        if not targets:
            print(f"   ⚠ 警告: 未配置任何 MCP 服务器目标")
            print(f"   → 请运行: python setup_gateway.py 并添加目标")
            return False
        
        print(f"   ✓ 已配置 {len(targets)} 个 MCP 服务器目标")
        for target in targets:
            print(f"     - {target.get('name', 'N/A')} ({target.get('type', 'N/A')})")
        
        return True
        
    except json.JSONDecodeError:
        print(f"   ✗ 配置文件格式错误")
        return False
    except Exception as e:
        print(f"   ✗ 读取配置失败: {str(e)}")
        return False


def check_aws_credentials():
    """检查 AWS 凭证"""
    print("\n2. 检查 AWS 凭证...")
    
    # 检查环境变量
    has_env_creds = (
        os.getenv('AWS_ACCESS_KEY_ID') and 
        os.getenv('AWS_SECRET_ACCESS_KEY')
    )
    
    # 检查 AWS 配置文件
    aws_config_file = os.path.expanduser('~/.aws/credentials')
    has_config_file = os.path.exists(aws_config_file)
    
    if has_env_creds:
        print("   ✓ 找到环境变量中的 AWS 凭证")
        return True
    elif has_config_file:
        print("   ✓ 找到 AWS 配置文件")
        return True
    else:
        print("   ✗ 未找到 AWS 凭证")
        print("   → 请运行: aws configure")
        print("   → 或设置环境变量: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY")
        return False


def check_required_packages():
    """检查必需的 Python 包"""
    print("\n3. 检查必需的 Python 包...")
    
    required_packages = [
        ('hypothesis', 'hypothesis'),
        ('mcp', 'mcp'),
    ]
    
    all_installed = True
    
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
            print(f"   ✓ {package_name} 已安装")
        except ImportError:
            print(f"   ✗ {package_name} 未安装")
            print(f"   → 请运行: pip install {package_name}")
            all_installed = False
    
    return all_installed


def check_mcp_server():
    """检查 MCP 服务器文件"""
    print("\n4. 检查 MCP 服务器...")
    
    mcp_server_file = 'weather_mcp_server.py'
    
    if not os.path.exists(mcp_server_file):
        print(f"   ✗ MCP 服务器文件不存在: {mcp_server_file}")
        return False
    
    print(f"   ✓ MCP 服务器文件存在: {mcp_server_file}")
    
    # 建议测试 MCP 服务器
    print(f"   → 建议运行: python test_weather_mcp.py")
    
    return True


def main():
    """主函数"""
    print("=" * 60)
    print("Gateway 属性测试前置条件检查")
    print("=" * 60)
    print()
    
    checks = [
        check_aws_credentials(),
        check_required_packages(),
        check_gateway_config(),
        check_mcp_server(),
    ]
    
    print("\n" + "=" * 60)
    
    if all(checks):
        print("✓ 所有前置条件已满足！")
        print("=" * 60)
        print("\n可以运行 Gateway 属性测试：")
        print("  python test_gateway_property.py")
        print()
        return True
    else:
        print("✗ 部分前置条件未满足")
        print("=" * 60)
        print("\n请按照上述提示完成设置后再运行测试。")
        print()
        print("设置步骤：")
        print("1. 配置 AWS 凭证: aws configure")
        print("2. 安装依赖: pip install -r requirements.txt")
        print("3. 创建 Gateway: python setup_gateway.py")
        print("4. 测试 MCP 服务器: python test_weather_mcp.py")
        print("5. 测试 Gateway 集成: python test_gateway_integration.py")
        print("6. 运行属性测试: python test_gateway_property.py")
        print()
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n检查已取消")
        sys.exit(0)
    except Exception as e:
        print(f"\n错误: {str(e)}")
        sys.exit(1)
