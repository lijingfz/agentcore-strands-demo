#!/usr/bin/env python3
"""
Debug Code Interpreter response format
"""

import os
import json
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter

AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')

# 初始化客户端
client = CodeInterpreter(AWS_REGION)

try:
    # 启动会话
    client.start()
    
    # 执行简单代码
    code = 'print(1 + 1)'
    print(f"执行代码: {code}")
    
    response = client.invoke("executeCode", {
        "language": "python",
        "code": code
    })
    
    print("\n完整响应:")
    print(json.dumps(response, indent=2, default=str))
    
    print("\n解析事件:")
    for i, event in enumerate(response.get("stream", [])):
        print(f"\n事件 {i}:")
        print(json.dumps(event, indent=2, default=str))
        
finally:
    client.stop()
