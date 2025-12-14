# AgentCore Memory 使用说明

## 概述

AgentCore Memory 服务提供持久化的知识存储能力，支持短期记忆（对话历史）和长期记忆（用户偏好、事实知识）。Memory 服务使代理能够跨会话记住信息，提供更加个性化和上下文相关的响应。

## Memory 架构

### 记忆类型

Memory 服务支持三种记忆策略：

1. **事件记忆（Event Memory）**
   - 存储原始对话事件
   - 按时间顺序记录
   - 支持过期自动删除

2. **用户偏好记忆（User Preference Memory）**
   - 提取和存储用户偏好
   - 使用命名空间组织
   - 支持语义搜索

3. **语义记忆（Semantic Memory）**
   - 存储事实性知识
   - 向量化存储
   - 支持相似度检索

### 记忆层次

```
Memory 资源
├── 事件记忆
│   ├── 会话 1
│   │   ├── 对话轮次 1
│   │   ├── 对话轮次 2
│   │   └── ...
│   └── 会话 2
├── 用户偏好记忆
│   ├── /user/preferences
│   │   ├── 偏好 1
│   │   └── 偏好 2
│   └── /user/settings
└── 语义记忆
    ├── /user/facts
    │   ├── 事实 1
    │   └── 事实 2
    └── /domain/knowledge
```

## 创建 Memory 资源

### 使用 Python SDK

```python
from bedrock_agentcore.memory import MemoryClient

# 初始化客户端
memory_client = MemoryClient(region_name='us-west-2')

# 创建 Memory 资源
memory = memory_client.create_memory_and_wait(
    name="DemoMemory",
    strategies=[
        # 用户偏好记忆
        {
            "userPreferenceMemoryStrategy": {
                "name": "user_prefs",
                "namespaces": ["/user/preferences", "/user/settings"]
            }
        },
        # 语义记忆
        {
            "semanticMemoryStrategy": {
                "name": "facts",
                "namespaces": ["/user/facts", "/domain/knowledge"]
            }
        }
    ],
    event_expiry_days=30  # 事件 30 天后过期
)

# 获取 Memory ID
memory_id = memory['memory']['memoryId']
print(f"Memory ID: {memory_id}")

# 保存 Memory ID 到环境变量
import os
os.environ['MEMORY_ID'] = memory_id
```

### 使用 setup_memory.py 脚本

项目提供了便捷的设置脚本：

```bash
# 运行设置脚本
python setup_memory.py

# 输出：
# ============================================================
# AgentCore Memory 设置
# ============================================================
# 
# 正在创建 Memory 资源...
# ✓ Memory 创建成功
# 
# Memory ID: mem-abc123def456
# Memory ARN: arn:aws:bedrock-agentcore:us-west-2:123456789012:memory/mem-abc123def456
# 
# 请将以下内容添加到 .env 文件：
# MEMORY_ID=mem-abc123def456
```

### 配置选项

```python
# 完整配置示例
memory = memory_client.create_memory_and_wait(
    name="MyMemory",
    description="我的代理记忆存储",
    strategies=[
        {
            "userPreferenceMemoryStrategy": {
                "name": "preferences",
                "namespaces": ["/user/preferences"],
                "description": "用户偏好存储"
            }
        },
        {
            "semanticMemoryStrategy": {
                "name": "knowledge",
                "namespaces": ["/facts"],
                "description": "事实知识存储",
                "embedding_model": "amazon.titan-embed-text-v1"
            }
        }
    ],
    event_expiry_days=90,  # 事件保留 90 天
    tags={
        "Environment": "Development",
        "Project": "AgentCore Demo"
    }
)
```

## Memory API

### 创建事件

存储对话事件到 Memory：

```python
# 创建单个事件
memory_client.create_event(
    memory_id=memory_id,
    actor_id="user",  # 用户标识符
    session_id="session-123",  # 会话 ID
    messages=[
        ("你好，我是张三", "user"),
        ("你好张三！很高兴认识你。", "assistant")
    ]
)

# 创建多轮对话事件
for user_msg, assistant_msg in conversation:
    memory_client.create_event(
        memory_id=memory_id,
        actor_id="user",
        session_id=session_id,
        messages=[
            (user_msg, "user"),
            (assistant_msg, "assistant")
        ]
    )
```

### 检索历史对话

获取最近的对话轮次：

```python
# 获取最近 5 轮对话
turns = memory_client.get_last_k_turns(
    memory_id=memory_id,
    actor_id="user",
    session_id="session-123",
    k=5
)

# 处理返回的对话
for turn in turns:
    for message in turn:
        role = message['role']
        content = message['content']['text']
        print(f"{role}: {content}")
```

返回格式：

```python
[
    [
        {
            'role': 'user',
            'content': {'text': '你好，我是张三'}
        },
        {
            'role': 'assistant',
            'content': {'text': '你好张三！很高兴认识你。'}
        }
    ],
    # 更多对话轮次...
]
```

### 查询记忆

使用语义搜索查询记忆：

```python
# 查询相关记忆
results = memory_client.query_memory(
    memory_id=memory_id,
    query="用户的名字是什么？",
    max_results=5
)

# 处理查询结果
for result in results:
    content = result['content']
    score = result['score']  # 相似度分数
    namespace = result['namespace']
    print(f"[{namespace}] ({score:.2f}): {content}")
```

### 存储用户偏好

显式存储用户偏好：

```python
# 存储偏好
memory_client.put_preference(
    memory_id=memory_id,
    actor_id="user",
    namespace="/user/preferences",
    key="language",
    value="中文"
)

memory_client.put_preference(
    memory_id=memory_id,
    actor_id="user",
    namespace="/user/preferences",
    key="notification",
    value="enabled"
)

# 获取偏好
preference = memory_client.get_preference(
    memory_id=memory_id,
    actor_id="user",
    namespace="/user/preferences",
    key="language"
)
print(f"用户语言偏好: {preference['value']}")
```

### 存储语义知识

存储事实性知识：

```python
# 存储知识
memory_client.put_semantic_memory(
    memory_id=memory_id,
    namespace="/user/facts",
    content="用户张三住在北京，从事软件开发工作"
)

memory_client.put_semantic_memory(
    memory_id=memory_id,
    namespace="/domain/knowledge",
    content="AgentCore 是 AWS Bedrock 提供的代理平台"
)

# 查询知识
results = memory_client.query_memory(
    memory_id=memory_id,
    query="张三的职业是什么？",
    namespaces=["/user/facts"],
    max_results=3
)
```

## 集成到 Agent

### 使用 Memory Hook

Strands Agent 支持通过 Hook 自动集成 Memory：

```python
from strands import Agent, HookProvider
from bedrock_agentcore.memory import MemoryClient
import os

# 初始化 Memory 客户端
memory_client = MemoryClient(region_name='us-west-2')
MEMORY_ID = os.getenv('MEMORY_ID')

class MemoryHook(HookProvider):
    """Memory Hook 自动处理记忆操作"""
    
    def on_agent_initialized(self, event):
        """
        代理初始化时加载历史对话
        """
        if not MEMORY_ID:
            return
        
        # 获取会话 ID
        session_id = event.agent.state.get("session_id", "default")
        
        try:
            # 加载最近 3 轮对话
            turns = memory_client.get_last_k_turns(
                memory_id=MEMORY_ID,
                actor_id="user",
                session_id=session_id,
                k=3
            )
            
            # 将历史对话添加到系统提示
            if turns:
                context = "\n".join([
                    f"{m['role']}: {m['content']['text']}"
                    for t in turns
                    for m in t
                ])
                event.agent.system_prompt += f"\n\n之前的对话：\n{context}"
                
        except Exception as e:
            print(f"加载历史对话失败: {e}")
    
    def on_message_added(self, event):
        """
        消息添加后保存到 Memory
        """
        if not MEMORY_ID:
            return
        
        # 获取会话 ID
        session_id = event.agent.state.get("session_id", "default")
        
        # 获取消息
        message = event.message
        role = message['role']
        content = message['content'][0]['text']
        
        try:
            # 保存到 Memory
            memory_client.create_event(
                memory_id=MEMORY_ID,
                actor_id="user",
                session_id=session_id,
                messages=[(content, role)]
            )
        except Exception as e:
            print(f"保存消息失败: {e}")

# 创建 Agent 并添加 Hook
agent = Agent(
    model=model,
    tools=tools,
    hooks=[MemoryHook()] if MEMORY_ID else []
)
```

### 手动集成

如果不使用 Hook，可以手动集成：

```python
from bedrock_agentcore.memory import MemoryClient

memory_client = MemoryClient(region_name='us-west-2')
MEMORY_ID = os.getenv('MEMORY_ID')

def process_with_memory(user_input, session_id):
    """处理用户输入，使用 Memory"""
    
    # 1. 加载历史对话
    if MEMORY_ID:
        turns = memory_client.get_last_k_turns(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=session_id,
            k=3
        )
        
        # 构建上下文
        context = ""
        if turns:
            context = "之前的对话：\n"
            for turn in turns:
                for msg in turn:
                    context += f"{msg['role']}: {msg['content']['text']}\n"
    
    # 2. 调用代理
    agent.system_prompt = base_prompt + context
    response = agent(user_input)
    
    # 3. 保存对话
    if MEMORY_ID:
        memory_client.create_event(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=session_id,
            messages=[
                (user_input, "user"),
                (response.message['content'][0]['text'], "assistant")
            ]
        )
    
    return response
```

## 会话管理

### 会话 ID 策略

选择合适的会话 ID 策略：

```python
# 策略 1：每个用户一个会话（持续对话）
session_id = f"user-{user_id}"

# 策略 2：每次对话一个会话（独立对话）
import uuid
session_id = str(uuid.uuid4())

# 策略 3：基于时间的会话（每天一个会话）
from datetime import datetime
session_id = f"user-{user_id}-{datetime.now().strftime('%Y%m%d')}"

# 策略 4：基于主题的会话
session_id = f"user-{user_id}-topic-{topic_id}"
```

### 会话清理

清理旧会话数据：

```python
# 列出所有会话
sessions = memory_client.list_sessions(
    memory_id=MEMORY_ID,
    actor_id="user"
)

# 删除特定会话
memory_client.delete_session(
    memory_id=MEMORY_ID,
    actor_id="user",
    session_id="old-session-id"
)

# 批量删除旧会话
from datetime import datetime, timedelta

cutoff_date = datetime.now() - timedelta(days=30)
for session in sessions:
    if session['last_updated'] < cutoff_date:
        memory_client.delete_session(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=session['session_id']
        )
```

## 高级用法

### 命名空间组织

使用命名空间组织不同类型的记忆：

```python
# 用户相关
"/user/preferences"  # 用户偏好
"/user/profile"      # 用户资料
"/user/history"      # 用户历史

# 领域知识
"/domain/products"   # 产品信息
"/domain/policies"   # 政策规则
"/domain/faq"        # 常见问题

# 项目相关
"/project/tasks"     # 任务信息
"/project/docs"      # 文档内容
```

### 多 Actor 支持

支持多个用户（Actor）：

```python
# 用户 A 的对话
memory_client.create_event(
    memory_id=MEMORY_ID,
    actor_id="user-a",
    session_id="session-1",
    messages=[("你好", "user")]
)

# 用户 B 的对话
memory_client.create_event(
    memory_id=MEMORY_ID,
    actor_id="user-b",
    session_id="session-2",
    messages=[("你好", "user")]
)

# 分别检索
turns_a = memory_client.get_last_k_turns(
    memory_id=MEMORY_ID,
    actor_id="user-a",
    session_id="session-1",
    k=5
)

turns_b = memory_client.get_last_k_turns(
    memory_id=MEMORY_ID,
    actor_id="user-b",
    session_id="session-2",
    k=5
)
```

### 记忆摘要

定期生成对话摘要：

```python
def summarize_session(memory_id, actor_id, session_id):
    """生成会话摘要"""
    
    # 获取所有对话
    turns = memory_client.get_last_k_turns(
        memory_id=memory_id,
        actor_id=actor_id,
        session_id=session_id,
        k=100  # 获取所有对话
    )
    
    # 构建对话文本
    conversation = ""
    for turn in turns:
        for msg in turn:
            conversation += f"{msg['role']}: {msg['content']['text']}\n"
    
    # 使用 LLM 生成摘要
    summary_prompt = f"请总结以下对话的要点：\n\n{conversation}"
    summary = agent(summary_prompt).message['content'][0]['text']
    
    # 存储摘要到语义记忆
    memory_client.put_semantic_memory(
        memory_id=memory_id,
        namespace="/session/summaries",
        content=f"会话 {session_id} 摘要: {summary}"
    )
    
    return summary
```

## 性能优化

### 缓存策略

使用本地缓存减少 API 调用：

```python
from functools import lru_cache
from datetime import datetime, timedelta

class MemoryCache:
    """Memory 缓存"""
    
    def __init__(self, ttl_seconds=300):
        self.cache = {}
        self.ttl = timedelta(seconds=ttl_seconds)
    
    def get(self, key):
        """获取缓存"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            if datetime.now() - timestamp < self.ttl:
                return value
        return None
    
    def set(self, key, value):
        """设置缓存"""
        self.cache[key] = (value, datetime.now())

# 使用缓存
cache = MemoryCache(ttl_seconds=300)

def get_history_with_cache(memory_id, actor_id, session_id, k):
    """带缓存的历史检索"""
    cache_key = f"{memory_id}:{actor_id}:{session_id}:{k}"
    
    # 尝试从缓存获取
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    # 从 Memory 获取
    turns = memory_client.get_last_k_turns(
        memory_id=memory_id,
        actor_id=actor_id,
        session_id=session_id,
        k=k
    )
    
    # 存入缓存
    cache.set(cache_key, turns)
    return turns
```

### 批量操作

批量创建事件：

```python
# 批量创建事件
events = [
    {
        "actor_id": "user",
        "session_id": "session-1",
        "messages": [("消息 1", "user")]
    },
    {
        "actor_id": "user",
        "session_id": "session-1",
        "messages": [("消息 2", "user")]
    }
]

for event in events:
    memory_client.create_event(
        memory_id=MEMORY_ID,
        **event
    )
```

### 异步操作

使用异步 API 提高性能：

```python
import asyncio
from bedrock_agentcore.memory import AsyncMemoryClient

async def async_memory_operations():
    """异步 Memory 操作"""
    
    # 创建异步客户端
    async_client = AsyncMemoryClient(region_name='us-west-2')
    
    # 并行创建多个事件
    tasks = [
        async_client.create_event(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=f"session-{i}",
            messages=[("消息", "user")]
        )
        for i in range(10)
    ]
    
    await asyncio.gather(*tasks)

# 运行异步操作
asyncio.run(async_memory_operations())
```

## 监控和调试

### 查看 Memory 状态

```python
# 获取 Memory 信息
memory_info = memory_client.get_memory(memory_id=MEMORY_ID)

print(f"Memory 名称: {memory_info['name']}")
print(f"创建时间: {memory_info['created_at']}")
print(f"事件数量: {memory_info['event_count']}")
print(f"存储大小: {memory_info['storage_size_bytes']} bytes")
```

### 列出所有 Memory 资源

```python
# 列出所有 Memory
memories = memory_client.list_memories()

for memory in memories:
    print(f"ID: {memory['memoryId']}")
    print(f"名称: {memory['name']}")
    print(f"状态: {memory['status']}")
    print("-" * 40)
```

### 调试日志

启用详细日志：

```python
import logging

# 启用 Memory 客户端日志
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('bedrock_agentcore.memory')
logger.setLevel(logging.DEBUG)

# 记录 Memory 操作
logger.debug(f"创建事件: memory_id={MEMORY_ID}, session_id={session_id}")
```

## 错误处理

### 常见错误

```python
from botocore.exceptions import ClientError
from error_handlers import handle_memory_error

try:
    memory_client.create_event(...)
except ClientError as e:
    error_code = e.response['Error']['Code']
    
    if error_code == 'ResourceNotFoundException':
        print("Memory 资源不存在")
    elif error_code == 'ValidationException':
        print("参数验证失败")
    elif error_code == 'ThrottlingException':
        print("请求被限流")
    else:
        print(f"未知错误: {error_code}")

# 使用统一错误处理
try:
    memory_client.create_event(...)
except Exception as e:
    success, message = handle_memory_error(e, "创建事件", MEMORY_ID)
    print(message)
```

### 降级策略

Memory 不可用时的降级方案：

```python
# 检查 Memory 是否可用
MEMORY_ENABLED = False

try:
    if MEMORY_ID:
        memory_client.get_memory(memory_id=MEMORY_ID)
        MEMORY_ENABLED = True
except Exception as e:
    print(f"Memory 不可用，将禁用记忆功能: {e}")

# 条件性使用 Memory
if MEMORY_ENABLED:
    # 使用 Memory
    turns = memory_client.get_last_k_turns(...)
else:
    # 使用本地缓存或跳过
    turns = []
```

## 最佳实践

### 1. 合理设置过期时间

```python
# 根据用例设置合适的过期时间
memory = memory_client.create_memory_and_wait(
    name="ShortTermMemory",
    event_expiry_days=7  # 短期对话，7 天过期
)

memory = memory_client.create_memory_and_wait(
    name="LongTermMemory",
    event_expiry_days=365  # 长期知识，1 年过期
)
```

### 2. 使用命名空间组织

```python
# 清晰的命名空间结构
namespaces = [
    "/user/profile",      # 用户资料
    "/user/preferences",  # 用户偏好
    "/conversation/history",  # 对话历史
    "/knowledge/facts"    # 知识事实
]
```

### 3. 限制检索数量

```python
# 只检索必要的对话轮次
turns = memory_client.get_last_k_turns(
    memory_id=MEMORY_ID,
    actor_id="user",
    session_id=session_id,
    k=3  # 只检索最近 3 轮，避免上下文过长
)
```

### 4. 定期清理

```python
# 定期清理旧数据
def cleanup_old_sessions():
    """清理 30 天前的会话"""
    cutoff = datetime.now() - timedelta(days=30)
    sessions = memory_client.list_sessions(
        memory_id=MEMORY_ID,
        actor_id="user"
    )
    
    for session in sessions:
        if session['last_updated'] < cutoff:
            memory_client.delete_session(
                memory_id=MEMORY_ID,
                actor_id="user",
                session_id=session['session_id']
            )
```

## 测试

### 单元测试

```python
import pytest
from bedrock_agentcore.memory import MemoryClient

@pytest.fixture
def memory_client():
    return MemoryClient(region_name='us-west-2')

def test_create_event(memory_client):
    """测试创建事件"""
    memory_client.create_event(
        memory_id=MEMORY_ID,
        actor_id="test-user",
        session_id="test-session",
        messages=[("测试消息", "user")]
    )

def test_get_history(memory_client):
    """测试检索历史"""
    turns = memory_client.get_last_k_turns(
        memory_id=MEMORY_ID,
        actor_id="test-user",
        session_id="test-session",
        k=1
    )
    assert len(turns) > 0
```

### 集成测试

```bash
# 运行 Memory 集成测试
pytest tests/test_memory_integration.py -v
```

## 相关资源

- [AgentCore Memory 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-memory.html)
- [Memory API 参考](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agentcore_CreateMemory.html)
- [Strands Hooks 文档](https://github.com/awslabs/strands-agents)
