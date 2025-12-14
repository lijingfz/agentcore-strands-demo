#!/usr/bin/env python3
"""
AgentCore Memory 资源创建脚本

这个脚本用于创建和配置 AgentCore Memory 资源。
Memory 提供持久化的对话历史存储和语义记忆能力。

运行方式：
    python setup_memory.py

输出：
    - Memory ID（需要保存到环境变量 MEMORY_ID）
    - Memory 配置信息
"""

import os
import sys
import logging
from bedrock_agentcore.memory import MemoryClient

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS 区域配置
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')


def create_memory():
    """
    创建 AgentCore Memory 资源
    
    Memory 配置包括：
    - 用户偏好记忆策略：存储用户的偏好和设置
    - 语义记忆策略：存储事实和知识
    - 事件过期时间：30 天
    
    Returns:
        dict: Memory 资源信息，包含 memory_id
    """
    try:
        logger.info(f"初始化 Memory 客户端，区域: {AWS_REGION}")
        memory_client = MemoryClient(region_name=AWS_REGION)
        
        logger.info("创建 Memory 资源...")
        
        # 定义 Memory 策略
        # 1. 用户偏好记忆：存储用户的偏好、设置等信息
        # 2. 语义记忆：存储事实、知识等长期信息
        strategies = [
            {
                "userPreferenceMemoryStrategy": {
                    "name": "user_preferences",
                    "namespaces": ["/user/preferences", "/user/settings"]
                }
            },
            {
                "semanticMemoryStrategy": {
                    "name": "facts_and_knowledge",
                    "namespaces": ["/user/facts", "/conversation/context"]
                }
            }
        ]
        
        # 创建 Memory 资源并等待完成
        # event_expiry_days: 事件记忆的过期时间（天）
        memory = memory_client.create_memory_and_wait(
            name="AgentCoreDemoMemory",
            strategies=strategies,
            event_expiry_days=30
        )
        
        memory_id = memory['memoryId']
        
        logger.info("=" * 60)
        logger.info("Memory 资源创建成功！")
        logger.info("=" * 60)
        logger.info(f"Memory ID: {memory_id}")
        logger.info(f"Memory 名称: {memory['name']}")
        logger.info(f"状态: {memory['status']}")
        logger.info(f"事件过期时间: {memory.get('eventExpiryDays', 30)} 天")
        logger.info("=" * 60)
        logger.info("\n请将以下命令添加到您的环境配置中：")
        logger.info(f"export MEMORY_ID={memory_id}")
        logger.info("\n或者在 .env 文件中添加：")
        logger.info(f"MEMORY_ID={memory_id}")
        logger.info("=" * 60)
        
        return memory
        
    except Exception as e:
        logger.error(f"创建 Memory 资源失败: {str(e)}", exc_info=True)
        sys.exit(1)


def list_existing_memories():
    """
    列出现有的 Memory 资源
    
    这个函数可以帮助您查看已经创建的 Memory 资源，
    避免重复创建。
    """
    try:
        logger.info(f"查询现有 Memory 资源，区域: {AWS_REGION}")
        memory_client = MemoryClient(region_name=AWS_REGION)
        
        memories = memory_client.list_memories()
        
        if not memories:
            logger.info("未找到现有的 Memory 资源")
            return []
        
        logger.info(f"找到 {len(memories)} 个 Memory 资源：")
        for i, memory in enumerate(memories, 1):
            logger.info(f"\n{i}. {memory.get('name', 'Unnamed')}")
            logger.info(f"   Memory ID: {memory['memoryId']}")
            logger.info(f"   状态: {memory.get('status', 'Unknown')}")
            logger.info(f"   创建时间: {memory.get('createdAt', 'Unknown')}")
        
        return memories
        
    except Exception as e:
        logger.error(f"查询 Memory 资源失败: {str(e)}", exc_info=True)
        return []


def main():
    """
    主函数：提供交互式菜单
    """
    print("\n" + "=" * 60)
    print("AgentCore Memory 资源管理")
    print("=" * 60)
    print("\n选项：")
    print("1. 创建新的 Memory 资源")
    print("2. 列出现有的 Memory 资源")
    print("3. 退出")
    print()
    
    choice = input("请选择操作 (1-3): ").strip()
    
    if choice == "1":
        create_memory()
    elif choice == "2":
        list_existing_memories()
    elif choice == "3":
        print("退出")
        sys.exit(0)
    else:
        print("无效的选择")
        sys.exit(1)


if __name__ == "__main__":
    main()
