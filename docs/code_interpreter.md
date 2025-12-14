# AgentCore Code Interpreter 使用说明

## 概述

AgentCore Code Interpreter 是一个内置工具服务，允许代理在隔离的沙箱环境中安全执行 Python 代码。Code Interpreter 支持数据分析、可视化、数学计算等任务，并自动管理执行环境和依赖。

## 特性

- **安全执行**：代码在隔离沙箱中运行，与主系统隔离
- **自动依赖管理**：支持常用 Python 库（numpy, pandas, matplotlib 等）
- **流式输出**：支持实时查看代码执行输出
- **文件支持**：可以读写文件，生成图表和报告
- **错误处理**：捕获语法错误和运行时错误

## 快速开始

### 使用 Strands 工具集成

最简单的方式是使用 Strands 提供的 Code Interpreter 工具：

```python
from strands import Agent
from strands.models import BedrockModel
from strands_tools.code_interpreter import AgentCoreCodeInterpreter

# 初始化模型
model = BedrockModel(
    model_id="global.anthropic.claude-sonnet-4-5-20250929-v1:0",
    region_name="us-west-2"
)

# 初始化 Code Interpreter 工具
code_interpreter_tool = AgentCoreCodeInterpreter(region="us-west-2")

# 创建 Agent
agent = Agent(
    model=model,
    tools=[code_interpreter_tool.code_interpreter],
    system_prompt="你是一个可以执行 Python 代码的助手"
)

# 使用代理
response = agent("计算斐波那契数列的前 10 个数")
print(response.message['content'][0]['text'])
```

### 直接使用 API

如果需要更细粒度的控制，可以直接使用 Code Interpreter API：

```python
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter

# 创建客户端
code_client = CodeInterpreter('us-west-2')

# 启动会话
code_client.start()

try:
    # 执行代码
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": '''
def fibonacci(n):
    fib = [0, 1]
    for i in range(2, n):
        fib.append(fib[i-1] + fib[i-2])
    return fib

result = fibonacci(10)
print(result)
'''
    })
    
    # 处理响应
    for event in response["stream"]:
        if "result" in event:
            result = event["result"]
            if "output" in result:
                print(result["output"])
            if "error" in result:
                print(f"错误: {result['error']}")
                
finally:
    # 停止会话
    code_client.stop()
```

## API 参考

### 启动会话

```python
code_client = CodeInterpreter(region_name='us-west-2')
code_client.start()
```

**参数**：
- `region_name` (str): AWS 区域，默认 'us-west-2'
- `timeout` (int): 会话超时时间（秒），默认 900

### 执行代码

```python
response = code_client.invoke("executeCode", {
    "language": "python",
    "code": "print('Hello, World!')"
})
```

**参数**：
- `language` (str): 编程语言，目前仅支持 "python"
- `code` (str): 要执行的代码

**返回**：
```python
{
    "stream": [
        {
            "result": {
                "output": "Hello, World!\n",
                "execution_time": 0.123
            }
        }
    ]
}
```

### 停止会话

```python
code_client.stop()
```

## 代码执行示例

### 基本计算

```python
code = '''
# 计算圆的面积
import math

radius = 5
area = math.pi * radius ** 2
print(f"半径为 {radius} 的圆的面积是 {area:.2f}")
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

### 数据分析

```python
code = '''
import pandas as pd
import numpy as np

# 创建示例数据
data = {
    'name': ['张三', '李四', '王五', '赵六'],
    'age': [25, 30, 35, 28],
    'salary': [5000, 6000, 7000, 5500]
}

df = pd.DataFrame(data)

# 计算统计信息
print("数据统计：")
print(df.describe())

print("\n平均工资：", df['salary'].mean())
print("最高工资：", df['salary'].max())
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

### 数据可视化

```python
code = '''
import matplotlib.pyplot as plt
import numpy as np

# 生成数据
x = np.linspace(0, 10, 100)
y = np.sin(x)

# 创建图表
plt.figure(figsize=(10, 6))
plt.plot(x, y, label='sin(x)')
plt.xlabel('x')
plt.ylabel('y')
plt.title('正弦函数')
plt.legend()
plt.grid(True)

# 保存图表
plt.savefig('sine_wave.png')
print("图表已保存到 sine_wave.png")
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

### 文件操作

```python
code = '''
# 写入文件
with open('data.txt', 'w') as f:
    f.write('Hello, World!\\n')
    f.write('This is a test file.\\n')

# 读取文件
with open('data.txt', 'r') as f:
    content = f.read()
    print("文件内容：")
    print(content)
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

### 机器学习

```python
code = '''
from sklearn.linear_model import LinearRegression
import numpy as np

# 生成示例数据
X = np.array([[1], [2], [3], [4], [5]])
y = np.array([2, 4, 6, 8, 10])

# 训练模型
model = LinearRegression()
model.fit(X, y)

# 预测
X_test = np.array([[6], [7]])
predictions = model.predict(X_test)

print("预测结果：")
for i, pred in enumerate(predictions):
    print(f"X={X_test[i][0]}, y={pred:.2f}")

print(f"\n模型系数: {model.coef_[0]:.2f}")
print(f"截距: {model.intercept_:.2f}")
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

## 错误处理

### 语法错误

```python
code = '''
# 语法错误示例
print("Hello World"
'''

try:
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": code
    })
    
    for event in response["stream"]:
        if "result" in event and "error" in event["result"]:
            error = event["result"]["error"]
            print(f"语法错误: {error}")
            
except Exception as e:
    print(f"执行失败: {e}")
```

### 运行时错误

```python
code = '''
# 运行时错误示例
x = 10
y = 0
result = x / y  # ZeroDivisionError
'''

try:
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": code
    })
    
    for event in response["stream"]:
        if "result" in event:
            result = event["result"]
            if "error" in result:
                print(f"运行时错误: {result['error']}")
            elif "output" in result:
                print(f"输出: {result['output']}")
                
except Exception as e:
    print(f"执行失败: {e}")
```

### 使用错误处理器

```python
from error_handlers import handle_code_execution_error

code = '''
# 可能出错的代码
import non_existent_module
'''

try:
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": code
    })
    
    for event in response["stream"]:
        if "result" in event and "error" in event["result"]:
            error = event["result"]["error"]
            success, message = handle_code_execution_error(
                Exception(error),
                code
            )
            print(message)
            
except Exception as e:
    success, message = handle_code_execution_error(e, code)
    print(message)
```

## 集成到 Agent

### 自动代码执行

Agent 会根据用户请求自动决定是否执行代码：

```python
from strands import Agent
from strands_tools.code_interpreter import AgentCoreCodeInterpreter

# 创建 Agent
agent = Agent(
    model=model,
    tools=[AgentCoreCodeInterpreter(region="us-west-2").code_interpreter],
    system_prompt="""你是一个智能助手，可以执行 Python 代码来解决问题。
    当需要计算、数据分析或可视化时，使用 code_interpreter 工具。"""
)

# 示例对话
print(agent("计算 1 到 100 的和"))
# Agent 会自动执行代码: sum(range(1, 101))

print(agent("生成一个包含 10 个随机数的列表"))
# Agent 会自动执行代码: import random; [random.randint(1, 100) for _ in range(10)]

print(agent("创建一个简单的柱状图显示 [1, 2, 3, 4, 5] 的数据"))
# Agent 会自动执行代码创建图表
```

### 自定义代码执行逻辑

```python
from strands import tool

@tool
def execute_python_code(code: str) -> str:
    """
    执行 Python 代码并返回结果
    
    Args:
        code: 要执行的 Python 代码
    
    Returns:
        执行结果或错误消息
    """
    code_client = CodeInterpreter('us-west-2')
    code_client.start()
    
    try:
        response = code_client.invoke("executeCode", {
            "language": "python",
            "code": code
        })
        
        output = ""
        for event in response["stream"]:
            if "result" in event:
                result = event["result"]
                if "output" in result:
                    output += result["output"]
                if "error" in result:
                    return f"错误: {result['error']}"
        
        return output if output else "代码执行成功，无输出"
        
    except Exception as e:
        return f"执行失败: {str(e)}"
        
    finally:
        code_client.stop()

# 添加到 Agent
agent = Agent(
    model=model,
    tools=[execute_python_code]
)
```

## 会话管理

### 会话生命周期

```python
# 创建客户端
code_client = CodeInterpreter('us-west-2')

# 启动会话
code_client.start()
print("会话已启动")

try:
    # 执行多个代码片段（共享状态）
    
    # 第一次执行：定义变量
    code_client.invoke("executeCode", {
        "language": "python",
        "code": "x = 10"
    })
    
    # 第二次执行：使用之前定义的变量
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": "print(f'x = {x}')"
    })
    # 输出: x = 10
    
finally:
    # 停止会话
    code_client.stop()
    print("会话已停止")
```

### 会话超时

```python
# 设置会话超时时间
code_client = CodeInterpreter('us-west-2')
code_client.start(timeout=1800)  # 30 分钟

# 长时间运行的代码
code = '''
import time
for i in range(10):
    print(f"进度: {i+1}/10")
    time.sleep(1)
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

### 会话重用

```python
class CodeExecutor:
    """Code Interpreter 会话管理器"""
    
    def __init__(self, region='us-west-2'):
        self.client = CodeInterpreter(region)
        self.session_active = False
    
    def __enter__(self):
        self.client.start()
        self.session_active = True
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.session_active:
            self.client.stop()
            self.session_active = False
    
    def execute(self, code):
        """执行代码"""
        if not self.session_active:
            raise RuntimeError("会话未启动")
        
        return self.client.invoke("executeCode", {
            "language": "python",
            "code": code
        })

# 使用上下文管理器
with CodeExecutor() as executor:
    # 执行多个代码片段
    executor.execute("x = 10")
    executor.execute("y = 20")
    result = executor.execute("print(x + y)")
```

## 支持的库

Code Interpreter 预装了常用的 Python 库：

### 数据处理
- `numpy` - 数值计算
- `pandas` - 数据分析
- `scipy` - 科学计算

### 可视化
- `matplotlib` - 绘图
- `seaborn` - 统计可视化
- `plotly` - 交互式图表

### 机器学习
- `scikit-learn` - 机器学习
- `tensorflow` - 深度学习（可能需要额外配置）
- `pytorch` - 深度学习（可能需要额外配置）

### 其他
- `requests` - HTTP 请求
- `beautifulsoup4` - HTML 解析
- `pillow` - 图像处理
- `openpyxl` - Excel 文件处理

### 检查可用库

```python
code = '''
import sys
import pkg_resources

print("已安装的库：")
installed_packages = [pkg.key for pkg in pkg_resources.working_set]
for package in sorted(installed_packages):
    print(f"  - {package}")
'''

response = code_client.invoke("executeCode", {
    "language": "python",
    "code": code
})
```

## 限制和约束

### 执行时间限制

- 单次代码执行最长时间：5 分钟
- 会话最长时间：15 分钟（可配置）

### 内存限制

- 最大内存使用：2 GB
- 超过限制会导致 MemoryError

### 文件系统限制

- 临时文件存储：1 GB
- 文件在会话结束后自动删除
- 不能访问系统文件

### 网络限制

- 可以访问公网
- 不能访问内网资源
- 某些端口可能被限制

## 性能优化

### 减少代码执行次数

```python
# 不好的做法：多次执行
code_client.invoke("executeCode", {"language": "python", "code": "x = 10"})
code_client.invoke("executeCode", {"language": "python", "code": "y = 20"})
code_client.invoke("executeCode", {"language": "python", "code": "print(x + y)"})

# 好的做法：一次执行
code = '''
x = 10
y = 20
print(x + y)
'''
code_client.invoke("executeCode", {"language": "python", "code": code})
```

### 使用高效的算法

```python
# 不好的做法：低效算法
code = '''
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

result = fibonacci(30)  # 很慢
print(result)
'''

# 好的做法：高效算法
code = '''
def fibonacci(n):
    fib = [0, 1]
    for i in range(2, n + 1):
        fib.append(fib[i-1] + fib[i-2])
    return fib[n]

result = fibonacci(30)  # 很快
print(result)
'''
```

### 缓存结果

```python
# 缓存计算结果
code = '''
import functools

@functools.lru_cache(maxsize=None)
def expensive_computation(n):
    # 昂贵的计算
    return sum(i**2 for i in range(n))

# 第一次调用会计算
result1 = expensive_computation(10000)

# 第二次调用使用缓存
result2 = expensive_computation(10000)

print(f"结果: {result1}")
'''
```

## 安全考虑

### 代码审查

在执行用户提供的代码前进行审查：

```python
def is_safe_code(code):
    """检查代码是否安全"""
    
    # 禁止的操作
    forbidden = [
        'os.system',
        'subprocess',
        'eval',
        'exec',
        '__import__',
        'open(',  # 限制文件操作
    ]
    
    for pattern in forbidden:
        if pattern in code:
            return False, f"代码包含禁止的操作: {pattern}"
    
    return True, "代码安全"

# 使用
code = "import os; os.system('ls')"
safe, message = is_safe_code(code)

if safe:
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": code
    })
else:
    print(f"拒绝执行: {message}")
```

### 资源限制

```python
# 限制代码复杂度
def check_code_complexity(code):
    """检查代码复杂度"""
    
    # 限制代码长度
    if len(code) > 10000:
        return False, "代码过长"
    
    # 限制循环嵌套
    if code.count('for') > 5 or code.count('while') > 5:
        return False, "循环过多"
    
    return True, "代码复杂度可接受"
```

## 测试

### 单元测试

```python
import pytest
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter

@pytest.fixture
def code_client():
    client = CodeInterpreter('us-west-2')
    client.start()
    yield client
    client.stop()

def test_basic_execution(code_client):
    """测试基本代码执行"""
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": "print('Hello, World!')"
    })
    
    output = ""
    for event in response["stream"]:
        if "result" in event and "output" in event["result"]:
            output += event["result"]["output"]
    
    assert "Hello, World!" in output

def test_error_handling(code_client):
    """测试错误处理"""
    response = code_client.invoke("executeCode", {
        "language": "python",
        "code": "1 / 0"
    })
    
    has_error = False
    for event in response["stream"]:
        if "result" in event and "error" in event["result"]:
            has_error = True
    
    assert has_error
```

### 集成测试

```bash
# 运行 Code Interpreter 集成测试
pytest test_code_interpreter_integration.py -v
```

## 最佳实践

### 1. 使用上下文管理器

```python
with CodeExecutor() as executor:
    result = executor.execute("print('Hello')")
```

### 2. 处理所有错误

```python
try:
    response = code_client.invoke("executeCode", {...})
    # 处理响应
except Exception as e:
    # 处理错误
    pass
```

### 3. 限制执行时间

```python
import signal

def timeout_handler(signum, frame):
    raise TimeoutError("代码执行超时")

signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm(30)  # 30 秒超时

try:
    response = code_client.invoke("executeCode", {...})
finally:
    signal.alarm(0)  # 取消超时
```

### 4. 记录执行日志

```python
import logging

logger = logging.getLogger(__name__)

def execute_with_logging(code):
    """带日志的代码执行"""
    logger.info(f"执行代码: {code[:50]}...")
    
    try:
        response = code_client.invoke("executeCode", {
            "language": "python",
            "code": code
        })
        logger.info("代码执行成功")
        return response
    except Exception as e:
        logger.error(f"代码执行失败: {e}")
        raise
```

## 故障排除

### 问题：会话启动失败

**症状**：
```
Error: Failed to start code interpreter session
```

**解决方法**：
1. 检查 AWS 凭证
2. 确认 IAM 权限
3. 检查区域配置
4. 查看 CloudWatch 日志

### 问题：代码执行超时

**症状**：
```
TimeoutError: Code execution timeout
```

**解决方法**：
1. 优化代码性能
2. 增加超时时间
3. 分解为多个小任务

### 问题：内存不足

**症状**：
```
MemoryError: Out of memory
```

**解决方法**：
1. 减少数据量
2. 使用生成器而非列表
3. 及时释放大对象

## 相关资源

- [AgentCore Code Interpreter 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-code-interpreter.html)
- [Code Interpreter API 参考](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agentcore_InvokeCodeInterpreter.html)
- [Python 文档](https://docs.python.org/3/)
- [Strands Tools 文档](https://github.com/awslabs/strands-agents-tools)
