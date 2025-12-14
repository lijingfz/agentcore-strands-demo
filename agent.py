#!/usr/bin/env python3
"""
AgentCore Strands Demo - 基础代理实现

这个文件实现了一个基础的 Strands Agent，集成了 AWS Bedrock Claude 模型。
代理可以在本地运行（用于开发和测试），也可以部署到 AgentCore Runtime（用于生产）。

本地运行：python agent.py
云端部署：agentcore deploy
"""

import os
import json
import asyncio
import logging
from strands import Agent
from strands.models import BedrockModel
from strands.hooks import HookProvider
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory import MemoryClient
from strands_tools.code_interpreter import AgentCoreCodeInterpreter
from strands_tools.browser import AgentCoreBrowser
from botocore.exceptions import NoCredentialsError, ClientError

# 导入认证工具
try:
    from auth_utils import (
        validate_aws_credentials,
        handle_auth_error,
        load_gateway_config_with_refresh
    )
    AUTH_UTILS_AVAILABLE = True
except ImportError:
    logger.warning("未找到 auth_utils 模块，将使用基本的错误处理")
    AUTH_UTILS_AVAILABLE = False

# 导入错误处理器
try:
    from error_handlers import (
        handle_authentication_error,
        handle_service_error,
        handle_code_execution_error,
        handle_browser_error,
        handle_memory_error,
        handle_gateway_error,
        create_error_response,
        log_error_with_context
    )
    ERROR_HANDLERS_AVAILABLE = True
except ImportError:
    logger.warning("未找到 error_handlers 模块，将使用基本的错误处理")
    ERROR_HANDLERS_AVAILABLE = False

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS 区域配置（从环境变量读取，默认为 us-west-2）
AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')

# Memory ID 配置（从环境变量读取）
# 如果未设置，Memory 功能将被禁用
MEMORY_ID = os.getenv('MEMORY_ID')

# Gateway 配置文件路径
GATEWAY_CONFIG_FILE = os.getenv('GATEWAY_CONFIG_FILE', 'gateway_config.json')

# 验证 AWS 凭证（在启动时）
logger.info("验证 AWS 凭证...")
if AUTH_UTILS_AVAILABLE:
    try:
        is_valid, message = validate_aws_credentials(AWS_REGION)
        if is_valid:
            logger.info(f"✓ AWS 凭证验证通过: {message}")
        else:
            logger.error(f"✗ AWS 凭证验证失败: {message}")
            logger.warning("应用将继续运行，但 AWS API 调用可能失败")
    except Exception as e:
        logger.error(f"凭证验证过程中发生错误: {str(e)}")
else:
    logger.info("跳过凭证验证（auth_utils 不可用）")

# 初始化 Memory 客户端（如果配置了 MEMORY_ID）
memory_client = None
if MEMORY_ID:
    try:
        logger.info(f"初始化 Memory 客户端，Memory ID: {MEMORY_ID}")
        memory_client = MemoryClient(region_name=AWS_REGION)
        logger.info("✓ Memory 客户端初始化成功")
    except (NoCredentialsError, ClientError) as e:
        if ERROR_HANDLERS_AVAILABLE:
            handle_service_error(e, "Memory", "初始化客户端")
        elif AUTH_UTILS_AVAILABLE:
            handle_auth_error(e, "初始化 Memory 客户端")
        else:
            logger.error(f"初始化 Memory 客户端失败: {str(e)}")
        logger.warning("Memory 功能将被禁用")
    except Exception as e:
        if ERROR_HANDLERS_AVAILABLE:
            log_error_with_context(e, "初始化 Memory 客户端", {"memory_id": MEMORY_ID})
        else:
            logger.error(f"初始化 Memory 客户端失败: {str(e)}", exc_info=True)
        logger.warning("Memory 功能将被禁用")
else:
    logger.warning("未配置 MEMORY_ID，Memory 功能将被禁用")

# 创建 Bedrock Claude 模型
# 使用 Claude Sonnet 4.5 模型，这是一个高性能的对话模型
logger.info(f"初始化 Bedrock Claude 模型，区域: {AWS_REGION}")
model = BedrockModel(
    model_id="global.anthropic.claude-sonnet-4-5-20250929-v1:0",
    region_name=AWS_REGION,
    temperature=0.7,  # 控制响应的随机性，0.7 提供良好的创造性和一致性平衡
    max_tokens=4096   # 最大响应长度
)

# 系统提示词：定义代理的角色和行为
SYSTEM_PROMPT = """你是一个智能助手，由 AWS Bedrock AgentCore 提供支持。

你的能力包括：
- 进行自然对话并回答问题
- 记住对话历史（通过 Memory 服务）
- 查询天气信息（通过 Gateway 工具）
- 执行 Python 代码（通过 Code Interpreter）
- 访问网页内容（通过 Browser Tool）
- 调用外部 API（通过 Gateway）

请以友好、专业的方式与用户交互，并在需要时主动使用你的工具来帮助用户。
"""


def load_gateway_config():
    """
    加载 Gateway 配置
    
    从配置文件中读取 Gateway 信息，包括 URL、访问令牌等。
    如果 auth_utils 可用，会自动刷新过期的令牌。
    
    Returns:
        Gateway 配置字典，如果文件不存在或加载失败则返回 None
    """
    # 如果 auth_utils 可用，使用带自动刷新的加载函数
    if AUTH_UTILS_AVAILABLE:
        try:
            config = load_gateway_config_with_refresh(GATEWAY_CONFIG_FILE, AWS_REGION)
            if config:
                logger.info(f"✓ Gateway 配置加载成功: {config.get('gateway_name', 'N/A')}")
            return config
        except Exception as e:
            logger.error(f"加载 Gateway 配置失败: {str(e)}", exc_info=True)
            return None
    
    # 否则使用基本的加载方法
    if not os.path.exists(GATEWAY_CONFIG_FILE):
        logger.warning(f"Gateway 配置文件不存在: {GATEWAY_CONFIG_FILE}")
        return None
    
    try:
        with open(GATEWAY_CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        logger.info(f"成功加载 Gateway 配置: {config.get('gateway_name', 'N/A')}")
        return config
        
    except Exception as e:
        logger.error(f"加载 Gateway 配置失败: {str(e)}", exc_info=True)
        return None


async def discover_gateway_tools(gateway_config):
    """
    从 Gateway 发现可用工具
    
    通过 MCP 协议连接到 Gateway，获取所有可用的工具定义。
    
    Args:
        gateway_config: Gateway 配置字典
    
    Returns:
        工具列表，如果发现失败则返回空列表
    """
    if not gateway_config:
        logger.warning("Gateway 配置为空，跳过工具发现")
        return []
    
    try:
        # 导入 MCP 客户端
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        
        gateway_url = gateway_config.get('gateway_url')
        access_token = gateway_config.get('access_token')
        
        if not gateway_url or not access_token:
            logger.error("Gateway 配置缺少必需字段: gateway_url 或 access_token")
            return []
        
        logger.info(f"连接到 Gateway: {gateway_url}")
        
        # 设置认证头
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        # 连接到 Gateway 并获取工具列表
        async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                # 初始化会话
                await session.initialize()
                logger.info("Gateway 会话初始化成功")
                
                # 列出所有工具
                tools_response = await session.list_tools()
                tools = tools_response.tools if hasattr(tools_response, 'tools') else []
                
                logger.info(f"发现 {len(tools)} 个 Gateway 工具")
                
                # 转换为 Strands 工具格式
                strands_tools = []
                for tool in tools:
                    logger.info(f"  - {tool.name}: {tool.description}")
                    
                    # 创建工具包装函数
                    strands_tool = create_gateway_tool_wrapper(
                        tool_name=tool.name,
                        tool_description=tool.description,
                        tool_schema=tool.inputSchema,
                        gateway_config=gateway_config
                    )
                    
                    strands_tools.append(strands_tool)
                
                return strands_tools
        
    except ImportError:
        logger.error("未找到 mcp 库，无法连接到 Gateway")
        logger.info("请运行：pip install mcp")
        return []
    
    except (NoCredentialsError, ClientError) as e:
        if ERROR_HANDLERS_AVAILABLE:
            handle_gateway_error(
                e, 
                "发现工具", 
                gateway_config.get('gateway_name')
            )
        elif AUTH_UTILS_AVAILABLE:
            handle_auth_error(e, "连接 Gateway")
        else:
            logger.error(f"连接 Gateway 失败: {str(e)}")
        return []
        
    except Exception as e:
        if ERROR_HANDLERS_AVAILABLE:
            handle_gateway_error(
                e, 
                "发现工具", 
                gateway_config.get('gateway_name')
            )
        else:
            logger.error(f"发现 Gateway 工具失败: {str(e)}", exc_info=True)
        return []


def create_gateway_tool_wrapper(tool_name, tool_description, tool_schema, gateway_config):
    """
    创建 Gateway 工具的包装函数
    
    将 Gateway 工具转换为 Strands 可以调用的函数。
    
    Args:
        tool_name: 工具名称
        tool_description: 工具描述
        tool_schema: 工具输入模式
        gateway_config: Gateway 配置
    
    Returns:
        Strands 工具函数
    """
    from strands import tool
    
    # 动态创建工具函数
    async def gateway_tool_func(**kwargs):
        """
        Gateway 工具包装函数
        
        这个函数通过 MCP 协议调用 Gateway 工具。
        """
        try:
            from mcp import ClientSession
            from mcp.client.streamable_http import streamablehttp_client
            
            gateway_url = gateway_config.get('gateway_url')
            access_token = gateway_config.get('access_token')
            
            logger.info(f"调用 Gateway 工具: {tool_name}, 参数: {kwargs}")
            
            # 设置认证头
            headers = {
                "Authorization": f"Bearer {access_token}"
            }
            
            # 连接到 Gateway 并调用工具
            async with streamablehttp_client(gateway_url, headers=headers) as (read, write, _):
                async with ClientSession(read, write) as session:
                    # 初始化会话
                    await session.initialize()
                    
                    # 调用工具
                    result = await session.call_tool(tool_name, kwargs)
                    
                    # 提取结果文本
                    if hasattr(result, 'content') and len(result.content) > 0:
                        content = result.content[0]
                        if hasattr(content, 'text'):
                            response_text = content.text
                        else:
                            response_text = str(content)
                    else:
                        response_text = str(result)
                    
                    logger.info(f"Gateway 工具调用成功: {tool_name}")
                    return response_text
            
        except (NoCredentialsError, ClientError) as e:
            if ERROR_HANDLERS_AVAILABLE:
                _, error_msg = handle_gateway_error(
                    e, 
                    "调用工具", 
                    gateway_config.get('gateway_name'),
                    tool_name
                )
            elif AUTH_UTILS_AVAILABLE:
                error_msg = handle_auth_error(e, f"调用 Gateway 工具 '{tool_name}'")
            else:
                error_msg = f"调用 Gateway 工具 '{tool_name}' 失败: {str(e)}"
            return error_msg
        
        except Exception as e:
            if ERROR_HANDLERS_AVAILABLE:
                _, error_msg = handle_gateway_error(
                    e, 
                    "调用工具", 
                    gateway_config.get('gateway_name'),
                    tool_name
                )
            else:
                error_msg = f"调用 Gateway 工具 '{tool_name}' 失败: {str(e)}"
                logger.error(error_msg, exc_info=True)
            return error_msg
    
    # 设置函数元数据
    gateway_tool_func.__name__ = tool_name
    gateway_tool_func.__doc__ = tool_description
    
    # 使用 Strands @tool 装饰器
    # 注意：由于工具是异步的，我们需要创建一个同步包装
    def sync_wrapper(**kwargs):
        """同步包装器，用于在同步上下文中调用异步工具"""
        try:
            # 获取或创建事件循环
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # 运行异步函数
            return loop.run_until_complete(gateway_tool_func(**kwargs))
            
        except Exception as e:
            error_msg = f"调用工具失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg
    
    sync_wrapper.__name__ = tool_name
    sync_wrapper.__doc__ = tool_description
    
    # 应用 @tool 装饰器
    return tool(sync_wrapper)


class MemoryHook(HookProvider):
    """
    Memory Hook 自动处理记忆操作
    
    这个 Hook 集成了 AgentCore Memory 服务，提供以下功能：
    - 在代理初始化时加载历史对话
    - 在每条消息添加后保存到 Memory
    
    Memory 服务提供：
    - 短期记忆：最近的对话历史
    - 长期记忆：用户偏好和事实知识
    """
    
    def on_agent_initialized(self, event):
        """
        代理初始化时触发
        
        从 Memory 加载最近的对话历史，并添加到系统提示中。
        这样代理可以记住之前的对话内容。
        
        Args:
            event: 包含 agent 对象的事件
        """
        # 如果未配置 Memory，跳过
        if not MEMORY_ID or not memory_client:
            logger.debug("Memory 未配置，跳过历史加载")
            return
        
        try:
            # 获取会话 ID
            session_id = event.agent.state.get("session_id", "default")
            
            logger.info(f"从 Memory 加载历史对话，会话 ID: {session_id}")
            
            # 获取最近 3 轮对话
            # 每轮对话包含用户消息和代理响应
            turns = memory_client.get_last_k_turns(
                memory_id=MEMORY_ID,
                actor_id="user",
                session_id=session_id,
                k=3  # 加载最近 3 轮对话
            )
            
            # 如果有历史对话，添加到系统提示中
            if turns:
                logger.info(f"加载了 {len(turns)} 轮历史对话")
                
                # 格式化历史对话
                context_lines = []
                for turn in turns:
                    for message in turn:
                        role = message.get('role', 'unknown')
                        content = message.get('content', {})
                        
                        # 提取文本内容
                        if isinstance(content, dict):
                            text = content.get('text', '')
                        else:
                            text = str(content)
                        
                        if text:
                            context_lines.append(f"{role}: {text}")
                
                # 将历史对话添加到系统提示
                if context_lines:
                    context = "\n".join(context_lines)
                    event.agent.system_prompt += f"\n\n之前的对话：\n{context}"
                    logger.debug(f"已添加历史对话到系统提示")
            else:
                logger.info("没有找到历史对话")
                
        except (NoCredentialsError, ClientError) as e:
            if ERROR_HANDLERS_AVAILABLE:
                handle_memory_error(e, "加载历史对话", MEMORY_ID)
            elif AUTH_UTILS_AVAILABLE:
                handle_auth_error(e, "加载历史对话")
            else:
                logger.error(f"加载历史对话失败: {str(e)}")
        
        except Exception as e:
            # 如果加载历史失败，记录错误但不中断代理初始化
            if ERROR_HANDLERS_AVAILABLE:
                handle_memory_error(e, "加载历史对话", MEMORY_ID)
            else:
                logger.error(f"加载历史对话失败: {str(e)}", exc_info=True)
    
    def on_message_added(self, event):
        """
        消息添加后触发
        
        将新消息保存到 Memory 服务。
        这样可以在下次对话时加载历史。
        
        Args:
            event: 包含 message 和 agent 对象的事件
        """
        # 如果未配置 Memory，跳过
        if not MEMORY_ID or not memory_client:
            logger.debug("Memory 未配置，跳过消息保存")
            return
        
        try:
            # 获取会话 ID
            session_id = event.agent.state.get("session_id", "default")
            
            # 获取消息内容
            message = event.message
            role = message.get('role', 'user')
            content = message.get('content', [])
            
            # 提取文本内容
            text_content = ""
            if isinstance(content, list) and len(content) > 0:
                first_content = content[0]
                if isinstance(first_content, dict):
                    text_content = first_content.get('text', '')
                else:
                    text_content = str(first_content)
            elif isinstance(content, str):
                text_content = content
            
            if not text_content:
                logger.debug("消息内容为空，跳过保存")
                return
            
            logger.info(f"保存消息到 Memory，角色: {role}, 会话 ID: {session_id}")
            
            # 创建事件并保存到 Memory
            memory_client.create_event(
                memory_id=MEMORY_ID,
                actor_id="user",
                session_id=session_id,
                messages=[(text_content, role)]
            )
            
            logger.debug("消息已保存到 Memory")
            
        except (NoCredentialsError, ClientError) as e:
            if ERROR_HANDLERS_AVAILABLE:
                handle_memory_error(e, "保存消息", MEMORY_ID)
            elif AUTH_UTILS_AVAILABLE:
                handle_auth_error(e, "保存消息到 Memory")
            else:
                logger.error(f"保存消息到 Memory 失败: {str(e)}")
        
        except Exception as e:
            # 如果保存失败，记录错误但不中断代理执行
            if ERROR_HANDLERS_AVAILABLE:
                handle_memory_error(e, "保存消息", MEMORY_ID)
            else:
                logger.error(f"保存消息到 Memory 失败: {str(e)}", exc_info=True)

# 创建 Hooks 列表
hooks = []

# 如果配置了 Memory，添加 Memory Hook
if MEMORY_ID and memory_client:
    logger.info("添加 Memory Hook")
    hooks.append(MemoryHook())

# 初始化 Code Interpreter 工具
# Code Interpreter 在隔离沙箱中执行 Python 代码
logger.info("初始化 Code Interpreter 工具")
code_interpreter_tool = None
try:
    code_interpreter_tool = AgentCoreCodeInterpreter(region=AWS_REGION)
    logger.info("✓ Code Interpreter 工具初始化成功")
except (NoCredentialsError, ClientError) as e:
    if ERROR_HANDLERS_AVAILABLE:
        handle_service_error(e, "CodeInterpreter", "初始化工具")
    elif AUTH_UTILS_AVAILABLE:
        handle_auth_error(e, "初始化 Code Interpreter 工具")
    else:
        logger.error(f"初始化 Code Interpreter 工具失败: {str(e)}")
    logger.warning("将在不使用 Code Interpreter 的情况下继续运行")
except Exception as e:
    if ERROR_HANDLERS_AVAILABLE:
        log_error_with_context(e, "初始化 Code Interpreter 工具", {"region": AWS_REGION})
    else:
        logger.error(f"初始化 Code Interpreter 工具失败: {str(e)}", exc_info=True)
    logger.warning("将在不使用 Code Interpreter 的情况下继续运行")

# 初始化 Browser Tool
# Browser Tool 在托管 Chrome 浏览器中访问网页
logger.info("初始化 Browser Tool")
browser_tool = None
try:
    browser_tool = AgentCoreBrowser(region=AWS_REGION)
    logger.info("✓ Browser Tool 初始化成功")
except (NoCredentialsError, ClientError) as e:
    if ERROR_HANDLERS_AVAILABLE:
        handle_service_error(e, "Browser", "初始化工具")
    elif AUTH_UTILS_AVAILABLE:
        handle_auth_error(e, "初始化 Browser Tool")
    else:
        logger.error(f"初始化 Browser Tool 失败: {str(e)}")
    logger.warning("将在不使用 Browser Tool 的情况下继续运行")
except Exception as e:
    if ERROR_HANDLERS_AVAILABLE:
        log_error_with_context(e, "初始化 Browser Tool", {"region": AWS_REGION})
    else:
        logger.error(f"初始化 Browser Tool 失败: {str(e)}", exc_info=True)
    logger.warning("将在不使用 Browser Tool 的情况下继续运行")

# 加载 Gateway 配置并发现工具
gateway_config = load_gateway_config()
gateway_tools = []

if gateway_config:
    logger.info("发现 Gateway 工具...")
    try:
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # 异步发现工具
        gateway_tools = loop.run_until_complete(discover_gateway_tools(gateway_config))
        
        if gateway_tools:
            logger.info(f"成功加载 {len(gateway_tools)} 个 Gateway 工具")
        else:
            logger.warning("未发现任何 Gateway 工具")
            
    except Exception as e:
        logger.error(f"加载 Gateway 工具失败: {str(e)}", exc_info=True)
        logger.warning("将在不使用 Gateway 工具的情况下继续运行")
else:
    logger.info("未配置 Gateway，跳过工具发现")
    logger.info(f"要启用 Gateway，请运行: python setup_gateway.py")

# 构建工具列表
# 包含 Gateway 工具和 Code Interpreter 工具
tools = []

# 添加 Gateway 工具
if gateway_tools:
    tools.extend(gateway_tools)
    logger.info(f"已添加 {len(gateway_tools)} 个 Gateway 工具")

# 添加 Code Interpreter 工具
if code_interpreter_tool:
    tools.append(code_interpreter_tool.code_interpreter)
    logger.info("已添加 Code Interpreter 工具")

# 添加 Browser Tool
if browser_tool:
    tools.append(browser_tool.browser)
    logger.info("已添加 Browser Tool")

# 创建 Strands Agent
logger.info("创建 Strands Agent")
agent = Agent(
    model=model,
    system_prompt=SYSTEM_PROMPT,
    tools=tools,  # 工具列表，包含 Gateway 工具和 Code Interpreter
    hooks=hooks  # Hooks 列表，包含 Memory Hook（如果配置）
)

# 创建 BedrockAgentCoreApp 实例
# 这个应用可以在本地运行，也可以部署到 AgentCore Runtime
app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload, context):
    """
    AgentCore Runtime 入口点函数
    
    这个函数处理每个用户请求：
    - 本地运行时：通过 HTTP 服务器接收请求
    - 云端运行时：由 AgentCore Runtime 调用
    
    Args:
        payload: 请求负载，格式为 {"prompt": "用户输入"}
        context: 运行时上下文，包含 session_id 等信息
    
    Returns:
        str: 代理的响应文本
    """
    try:
        # 从 payload 中提取用户输入
        user_input = payload.get("prompt", "")
        
        if not user_input:
            logger.warning("收到空的用户输入")
            return "请提供一个问题或消息。"
        
        logger.info(f"处理用户输入: {user_input[:50]}...")
        
        # 如果 context 包含 session_id，保存到 agent 状态中
        # 这样 Memory Hook 可以使用它来管理会话
        if hasattr(context, 'session_id'):
            session_id = context.session_id
            agent.state.set("session_id", session_id)
            logger.info(f"会话 ID: {session_id}")
        else:
            # 本地运行时使用默认会话 ID
            agent.state.set("session_id", "local-session")
        
        # 调用代理处理用户输入
        response = agent(user_input)
        
        # 提取响应文本
        # Strands Agent 返回的响应包含 message 对象
        response_text = response.message['content'][0]['text']
        
        logger.info(f"生成响应: {response_text[:50]}...")
        
        return response_text
        
    except Exception as e:
        # 错误处理：记录错误并返回友好的错误消息
        if ERROR_HANDLERS_AVAILABLE:
            log_error_with_context(e, "处理用户请求", {
                "user_input": user_input[:50] if user_input else "N/A",
                "session_id": agent.state.get("session_id", "unknown")
            })
            return create_error_response(e, "处理您的请求")
        else:
            logger.error(f"处理请求时发生错误: {str(e)}", exc_info=True)
            return f"抱歉，处理您的请求时发生了错误：{str(e)}"


def main():
    """
    本地运行模式的主函数
    
    启动一个简单的交互式命令行界面，用于测试代理功能。
    在生产环境中，应该使用 app.run() 启动 HTTP 服务器。
    """
    print("=" * 60)
    print("AgentCore Strands Demo - 本地运行模式")
    print("=" * 60)
    print(f"AWS 区域: {AWS_REGION}")
    print(f"模型: {model.model_id}")
    print("=" * 60)
    print("\n输入 'quit' 或 'exit' 退出\n")
    
    # 模拟 context 对象
    class MockContext:
        def __init__(self):
            self.session_id = "local-session"
    
    context = MockContext()
    
    # 交互式循环
    while True:
        try:
            # 获取用户输入
            user_input = input("\n用户: ").strip()
            
            # 检查退出命令
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n再见！")
                break
            
            # 跳过空输入
            if not user_input:
                continue
            
            # 构造 payload
            payload = {"prompt": user_input}
            
            # 调用入口点函数
            response = invoke(payload, context)
            
            # 显示响应
            print(f"\n代理: {response}")
            
        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            print(f"\n错误: {str(e)}")
            logger.error(f"交互循环中发生错误: {str(e)}", exc_info=True)


if __name__ == "__main__":
    # 本地运行时，启动交互式命令行界面
    # 如果需要启动 HTTP 服务器（用于测试 Runtime API），使用 app.run()
    
    # 检查是否设置了 RUN_SERVER 环境变量
    if os.getenv('RUN_SERVER', '').lower() == 'true':
        logger.info("启动 HTTP 服务器模式")
        app.run()
    else:
        # 默认使用交互式命令行模式
        main()
