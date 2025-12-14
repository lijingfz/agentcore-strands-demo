# 天气查询 MCP 服务器

这是一个简单的 MCP (Model Context Protocol) 服务器，提供天气查询功能。用于演示如何通过 AgentCore Gateway 将外部 API 暴露为代理工具。

## 功能

### 1. get_weather - 获取当前天气

获取指定城市的当前天气信息。

**参数：**
- `city` (必需): 城市名称（例如：北京、上海、广州）

**返回：**
- 温度（°C）
- 天气状况（晴天、多云、雨等）
- 湿度（%）
- 风速（km/h）
- 更新时间

**示例：**
```json
{
  "city": "北京"
}
```

### 2. get_forecast - 获取天气预报

获取指定城市的未来天气预报。

**参数：**
- `city` (必需): 城市名称（例如：北京、上海、广州）
- `days` (可选): 预报天数（1-7 天，默认 3 天）

**返回：**
- 日期
- 星期
- 天气状况
- 最高温度（°C）
- 最低温度（°C）
- 降水概率（%）

**示例：**
```json
{
  "city": "上海",
  "days": 5
}
```

## 使用方法

### 本地测试

#### 1. 自动测试模式

运行完整的自动化测试：

```bash
python test_weather_mcp.py
```

这将测试：
- MCP 服务器初始化
- 工具列表
- get_weather 工具
- get_forecast 工具
- 错误处理
- 未知城市处理

#### 2. 交互式测试模式

启动交互式测试界面：

```bash
python test_weather_mcp.py --interactive
```

然后按照提示输入城市名称和预报天数。

### 通过 AgentCore Gateway 集成

要将这个 MCP 服务器集成到 AgentCore Gateway：

1. **部署 MCP 服务器到 Lambda**（推荐）：
   ```bash
   # 打包服务器代码
   zip weather_mcp_server.zip weather_mcp_server.py
   
   # 部署到 Lambda
   aws lambda create-function \
     --function-name weather-mcp-server \
     --runtime python3.12 \
     --handler weather_mcp_server.main \
     --zip-file fileb://weather_mcp_server.zip \
     --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-execution-role
   ```

2. **创建 Gateway 并添加目标**：
   ```python
   from bedrock_agentcore_starter_toolkit.operations.gateway.client import GatewayClient
   
   client = GatewayClient(region_name="us-west-2")
   
   # 创建 Gateway
   gateway = client.create_mcp_gateway(
       name="WeatherGateway",
       role_arn=None,  # 自动创建
       authorizer_config=cognito_config,
       enable_semantic_search=True
   )
   
   # 添加 Lambda 目标
   target = client.create_mcp_gateway_target(
       gateway=gateway,
       name="WeatherMCPServer",
       target_type="lambda",
       target_payload={
           "lambdaArn": "arn:aws:lambda:us-west-2:YOUR_ACCOUNT:function:weather-mcp-server"
       }
   )
   ```

3. **在代理中使用**：
   ```python
   # Gateway 工具会自动暴露给代理
   # 代理可以根据用户查询自动调用 get_weather 或 get_forecast
   ```

## 示例对话

```
用户：北京今天天气怎么样？
代理：[调用 get_weather("北京")]
代理：北京今天晴天，温度 20°C，湿度 87%，风速 9 km/h。

用户：未来三天的天气预报呢？
代理：[调用 get_forecast("北京", 3)]
代理：未来三天北京天气：
      明天：多云，22-28°C，降水概率 30%
      后天：小雨，18-24°C，降水概率 60%
      大后天：晴，20-26°C，降水概率 10%
```

## 技术细节

### 数据来源

当前版本使用模拟数据，不调用真实的天气 API。这样可以：
- 快速演示 MCP 服务器功能
- 避免 API 密钥和配额限制
- 简化部署和测试

在生产环境中，可以替换为真实的天气 API：
- OpenWeatherMap API
- WeatherAPI
- AccuWeather API
- 等等

### MCP 协议

MCP (Model Context Protocol) 是一个标准协议，用于：
- 定义工具接口
- 处理工具调用
- 返回结构化结果

服务器通过标准输入/输出（stdio）与客户端通信，这是 MCP 的标准通信方式。

### 支持的城市

预定义城市列表：
- 北京、上海、广州、深圳
- 成都、杭州、西安、重庆
- 武汉、南京

即使城市不在列表中，服务器也会生成模拟数据。

## 扩展

### 添加真实天气 API

要使用真实的天气 API，修改 `generate_mock_weather` 和 `generate_mock_forecast` 函数：

```python
import requests

def get_real_weather(city: str) -> Dict[str, Any]:
    """使用 OpenWeatherMap API 获取真实天气"""
    api_key = os.getenv('OPENWEATHER_API_KEY')
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    
    response = requests.get(url)
    data = response.json()
    
    return {
        "city": city,
        "temperature": data['main']['temp'],
        "condition": data['weather'][0]['description'],
        "humidity": data['main']['humidity'],
        "wind_speed": data['wind']['speed'],
        "timestamp": datetime.now().isoformat()
    }
```

### 添加更多工具

可以添加更多天气相关的工具：
- `get_air_quality` - 获取空气质量
- `get_weather_alerts` - 获取天气预警
- `get_historical_weather` - 获取历史天气
- `compare_cities` - 比较多个城市的天气

## 故障排除

### 问题：服务器无法启动

**解决方案：**
1. 确保已安装 `mcp` 库：`pip install mcp`
2. 检查 Python 版本（需要 3.10+）
3. 查看日志输出

### 问题：工具调用失败

**解决方案：**
1. 检查参数格式是否正确
2. 查看服务器日志
3. 确保城市名称使用中文

### 问题：Gateway 集成失败

**解决方案：**
1. 确保 Lambda 函数已正确部署
2. 检查 IAM 权限
3. 验证 Gateway 配置
4. 查看 CloudWatch 日志

## 相关文档

- [AgentCore Gateway 文档](docs/gateway.md)
- [MCP 协议规范](https://modelcontextprotocol.io/)
- [主项目 README](README.md)
