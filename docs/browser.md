# AgentCore Browser Tool 使用说明

## 概述

AgentCore Browser Tool 是一个内置工具服务，提供托管的 Chrome 浏览器环境，允许代理访问网页、提取内容、执行交互操作和截图。Browser Tool 运行在 AWS 云端，提供快速、安全的网页交互能力。

## 特性

- **托管浏览器**：云端运行的 Chrome 浏览器，无需本地安装
- **Playwright 集成**：使用 Playwright API 控制浏览器
- **网页内容提取**：获取 HTML、文本、截图
- **交互操作**：点击、输入、滚动等
- **会话管理**：支持多个并发浏览器会话
- **安全隔离**：每个会话在独立环境中运行

## 快速开始

### 使用 Strands 工具集成

最简单的方式是使用 Strands 提供的 Browser 工具：

```python
from strands import Agent
from strands.models import BedrockModel
from strands_tools.browser import AgentCoreBrowser

# 初始化模型
model = BedrockModel(
    model_id="global.anthropic.claude-sonnet-4-5-20250929-v1:0",
    region_name="us-west-2"
)

# 初始化 Browser 工具
browser_tool = AgentCoreBrowser(region="us-west-2")

# 创建 Agent
agent = Agent(
    model=model,
    tools=[browser_tool.browser],
    system_prompt="你是一个可以浏览网页的助手"
)

# 使用代理
response = agent("访问 https://example.com 并告诉我页面标题")
print(response.message['content'][0]['text'])
```

### 使用 Playwright 直接控制

如果需要更细粒度的控制，可以直接使用 Playwright：

```python
from bedrock_agentcore.tools.browser_client import browser_session
from playwright.async_api import async_playwright

# 创建浏览器会话
with browser_session('us-west-2') as client:
    # 获取 WebSocket URL 和认证头
    ws_url, headers = client.generate_ws_headers()
    
    # 使用 Playwright 连接
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(
            ws_url,
            headers=headers
        )
        
        # 获取页面
        page = browser.contexts[0].pages[0]
        
        # 访问网页
        await page.goto("https://example.com")
        
        # 获取标题
        title = await page.title()
        print(f"页面标题: {title}")
        
        # 获取内容
        content = await page.content()
        print(f"页面内容: {content[:100]}...")
```

## API 参考

### 创建浏览器会话

```python
from bedrock_agentcore.tools.browser_client import browser_session

# 创建会话
with browser_session(region_name='us-west-2') as client:
    ws_url, headers = client.generate_ws_headers()
    # 使用 ws_url 和 headers 连接浏览器
```

**参数**：
- `region_name` (str): AWS 区域，默认 'us-west-2'
- `timeout` (int): 会话超时时间（秒），默认 900

### 连接浏览器

```python
from playwright.async_api import async_playwright

async with async_playwright() as playwright:
    browser = await playwright.chromium.connect_over_cdp(
        ws_url,
        headers=headers
    )
    
    # 获取默认上下文和页面
    context = browser.contexts[0]
    page = context.pages[0]
```

### 页面导航

```python
# 访问 URL
await page.goto("https://example.com")

# 等待加载完成
await page.wait_for_load_state("networkidle")

# 后退
await page.go_back()

# 前进
await page.go_forward()

# 刷新
await page.reload()
```

### 内容提取

```python
# 获取页面标题
title = await page.title()

# 获取 URL
url = page.url

# 获取 HTML 内容
html = await page.content()

# 获取文本内容
text = await page.inner_text("body")

# 获取特定元素的文本
element_text = await page.inner_text("h1")
```

### 元素交互

```python
# 点击元素
await page.click("button#submit")

# 输入文本
await page.fill("input#username", "user123")

# 选择下拉选项
await page.select_option("select#country", "China")

# 勾选复选框
await page.check("input#agree")

# 滚动
await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
```

### 截图

```python
# 截取整个页面
await page.screenshot(path="screenshot.png")

# 截取特定元素
element = await page.query_selector("div#content")
await element.screenshot(path="element.png")

# 截取为字节流
screenshot_bytes = await page.screenshot()
```

## 使用示例

### 访问网页并提取信息

```python
from bedrock_agentcore.tools.browser_client import browser_session
from playwright.async_api import async_playwright

async def extract_page_info(url):
    """访问网页并提取信息"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            
            # 访问网页
            await page.goto(url, wait_until="networkidle")
            
            # 提取信息
            info = {
                "title": await page.title(),
                "url": page.url,
                "text": await page.inner_text("body"),
                "links": await page.evaluate('''
                    () => Array.from(document.querySelectorAll('a'))
                        .map(a => ({text: a.textContent, href: a.href}))
                ''')
            }
            
            return info

# 使用
import asyncio
info = asyncio.run(extract_page_info("https://example.com"))
print(f"标题: {info['title']}")
print(f"链接数量: {len(info['links'])}")
```

### 搜索和提取结果

```python
async def search_and_extract(query):
    """在搜索引擎中搜索并提取结果"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            
            # 访问搜索引擎
            await page.goto("https://www.google.com")
            
            # 输入搜索词
            await page.fill("input[name='q']", query)
            
            # 提交搜索
            await page.press("input[name='q']", "Enter")
            
            # 等待结果加载
            await page.wait_for_selector("div#search")
            
            # 提取搜索结果
            results = await page.evaluate('''
                () => Array.from(document.querySelectorAll('div.g'))
                    .slice(0, 5)
                    .map(div => ({
                        title: div.querySelector('h3')?.textContent || '',
                        link: div.querySelector('a')?.href || '',
                        snippet: div.querySelector('.VwiC3b')?.textContent || ''
                    }))
            ''')
            
            return results

# 使用
results = asyncio.run(search_and_extract("AWS Bedrock"))
for i, result in enumerate(results, 1):
    print(f"{i}. {result['title']}")
    print(f"   {result['link']}")
```

### 表单填写和提交

```python
async def fill_and_submit_form(url, form_data):
    """填写并提交表单"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            
            # 访问表单页面
            await page.goto(url)
            
            # 填写表单
            for field, value in form_data.items():
                await page.fill(f"input[name='{field}']", value)
            
            # 提交表单
            await page.click("button[type='submit']")
            
            # 等待响应
            await page.wait_for_load_state("networkidle")
            
            # 获取结果
            result = await page.inner_text("body")
            
            return result

# 使用
form_data = {
    "name": "张三",
    "email": "zhangsan@example.com",
    "message": "测试消息"
}
result = asyncio.run(fill_and_submit_form(
    "https://example.com/contact",
    form_data
))
```

### 网页截图

```python
async def capture_screenshot(url, output_path="screenshot.png"):
    """访问网页并截图"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            
            # 访问网页
            await page.goto(url, wait_until="networkidle")
            
            # 设置视口大小
            await page.set_viewport_size({"width": 1920, "height": 1080})
            
            # 截图
            await page.screenshot(
                path=output_path,
                full_page=True
            )
            
            print(f"截图已保存到 {output_path}")

# 使用
asyncio.run(capture_screenshot("https://example.com"))
```

### 等待元素出现

```python
async def wait_for_element(url, selector, timeout=30000):
    """等待特定元素出现"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            
            # 访问网页
            await page.goto(url)
            
            # 等待元素出现
            try:
                await page.wait_for_selector(
                    selector,
                    timeout=timeout
                )
                print(f"元素 {selector} 已出现")
                
                # 获取元素内容
                content = await page.inner_text(selector)
                return content
                
            except TimeoutError:
                print(f"等待元素 {selector} 超时")
                return None

# 使用
content = asyncio.run(wait_for_element(
    "https://example.com",
    "div#dynamic-content"
))
```

## 错误处理

### 页面加载错误

```python
async def safe_page_load(page, url):
    """安全地加载页面"""
    
    try:
        await page.goto(url, timeout=30000)
        return True, "页面加载成功"
        
    except TimeoutError:
        return False, f"页面加载超时: {url}"
        
    except Exception as e:
        return False, f"页面加载失败: {str(e)}"

# 使用
with browser_session('us-west-2') as client:
    ws_url, headers = client.generate_ws_headers()
    
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(
            ws_url,
            headers=headers
        )
        
        page = browser.contexts[0].pages[0]
        success, message = await safe_page_load(page, "https://example.com")
        
        if success:
            # 处理页面
            pass
        else:
            print(message)
```

### 元素查找错误

```python
async def safe_element_interaction(page, selector, action="click"):
    """安全地与元素交互"""
    
    try:
        # 等待元素出现
        await page.wait_for_selector(selector, timeout=10000)
        
        # 执行操作
        if action == "click":
            await page.click(selector)
        elif action == "fill":
            await page.fill(selector, "text")
        
        return True, "操作成功"
        
    except TimeoutError:
        return False, f"元素未找到: {selector}"
        
    except Exception as e:
        return False, f"操作失败: {str(e)}"
```

### 使用错误处理器

```python
from error_handlers import handle_browser_error

async def browse_with_error_handling(url):
    """带错误处理的浏览"""
    
    try:
        with browser_session('us-west-2') as client:
            ws_url, headers = client.generate_ws_headers()
            
            async with async_playwright() as playwright:
                browser = await playwright.chromium.connect_over_cdp(
                    ws_url,
                    headers=headers
                )
                
                page = browser.contexts[0].pages[0]
                await page.goto(url)
                
                return await page.title()
                
    except TimeoutError as e:
        success, message = handle_browser_error(e, url, "访问网页")
        print(message)
        return None
        
    except Exception as e:
        success, message = handle_browser_error(e, url, "访问网页")
        print(message)
        return None
```

## 集成到 Agent

### 自动网页访问

Agent 会根据用户请求自动访问网页：

```python
from strands import Agent
from strands_tools.browser import AgentCoreBrowser

# 创建 Agent
agent = Agent(
    model=model,
    tools=[AgentCoreBrowser(region="us-west-2").browser],
    system_prompt="""你是一个智能助手，可以浏览网页获取信息。
    当需要访问网页时，使用 browser 工具。"""
)

# 示例对话
print(agent("访问 https://example.com 并告诉我页面标题"))
# Agent 会自动使用 browser 工具访问网页

print(agent("搜索 AWS Bedrock 的最新信息"))
# Agent 会自动访问搜索引擎并提取结果

print(agent("访问 https://news.ycombinator.com 并列出前 5 条新闻"))
# Agent 会自动提取新闻列表
```

### 自定义浏览器工具

```python
from strands import tool

@tool
async def browse_url(url: str) -> str:
    """
    访问 URL 并返回页面内容
    
    Args:
        url: 要访问的 URL
    
    Returns:
        页面标题和主要内容
    """
    try:
        with browser_session('us-west-2') as client:
            ws_url, headers = client.generate_ws_headers()
            
            async with async_playwright() as playwright:
                browser = await playwright.chromium.connect_over_cdp(
                    ws_url,
                    headers=headers
                )
                
                page = browser.contexts[0].pages[0]
                await page.goto(url, timeout=30000)
                
                title = await page.title()
                text = await page.inner_text("body")
                
                # 限制返回内容长度
                text = text[:1000] + "..." if len(text) > 1000 else text
                
                return f"标题: {title}\n\n内容:\n{text}"
                
    except Exception as e:
        return f"访问失败: {str(e)}"

# 添加到 Agent
agent = Agent(
    model=model,
    tools=[browse_url]
)
```

## 会话管理

### 会话生命周期

```python
# 创建会话
with browser_session('us-west-2') as client:
    ws_url, headers = client.generate_ws_headers()
    
    # 会话在 with 块内有效
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(
            ws_url,
            headers=headers
        )
        
        page = browser.contexts[0].pages[0]
        
        # 执行多个操作
        await page.goto("https://example.com")
        await page.goto("https://another-site.com")
        
# 会话自动关闭
```

### 多页面管理

```python
async def multi_page_browsing():
    """管理多个页面"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            context = browser.contexts[0]
            
            # 创建新页面
            page1 = await context.new_page()
            await page1.goto("https://example.com")
            
            page2 = await context.new_page()
            await page2.goto("https://another-site.com")
            
            # 在不同页面间切换
            title1 = await page1.title()
            title2 = await page2.title()
            
            print(f"页面 1: {title1}")
            print(f"页面 2: {title2}")
            
            # 关闭页面
            await page1.close()
            await page2.close()
```

### 会话重用

```python
class BrowserManager:
    """浏览器会话管理器"""
    
    def __init__(self, region='us-west-2'):
        self.region = region
        self.client = None
        self.browser = None
        self.page = None
    
    async def __aenter__(self):
        self.client = browser_session(self.region).__enter__()
        ws_url, headers = self.client.generate_ws_headers()
        
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.connect_over_cdp(
            ws_url,
            headers=headers
        )
        self.page = self.browser.contexts[0].pages[0]
        
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            self.client.__exit__(exc_type, exc_val, exc_tb)
    
    async def goto(self, url):
        """访问 URL"""
        await self.page.goto(url)
    
    async def get_title(self):
        """获取标题"""
        return await self.page.title()

# 使用
async with BrowserManager() as browser:
    await browser.goto("https://example.com")
    title = await browser.get_title()
    print(f"标题: {title}")
```

## 高级用法

### JavaScript 执行

```python
# 执行 JavaScript
result = await page.evaluate('''
    () => {
        return {
            title: document.title,
            url: window.location.href,
            links: document.querySelectorAll('a').length
        }
    }
''')

print(f"标题: {result['title']}")
print(f"链接数: {result['links']}")
```

### Cookie 管理

```python
# 获取 Cookies
cookies = await page.context.cookies()
print(f"Cookies: {cookies}")

# 设置 Cookie
await page.context.add_cookies([{
    'name': 'session',
    'value': 'abc123',
    'domain': 'example.com',
    'path': '/'
}])

# 清除 Cookies
await page.context.clear_cookies()
```

### 网络请求拦截

```python
# 拦截请求
async def handle_route(route, request):
    # 阻止图片加载
    if request.resource_type == "image":
        await route.abort()
    else:
        await route.continue_()

await page.route("**/*", handle_route)
await page.goto("https://example.com")
```

### 等待网络空闲

```python
# 等待所有网络请求完成
await page.goto("https://example.com", wait_until="networkidle")

# 等待特定请求
async with page.expect_response("**/api/data") as response_info:
    await page.click("button#load-data")

response = await response_info.value
data = await response.json()
```

### 模拟移动设备

```python
# 设置移动设备视口
await page.set_viewport_size({"width": 375, "height": 667})

# 设置用户代理
await page.set_extra_http_headers({
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)"
})
```

## 性能优化

### 禁用不必要的资源

```python
# 禁用图片和样式表
async def block_resources(route, request):
    if request.resource_type in ["image", "stylesheet", "font"]:
        await route.abort()
    else:
        await route.continue_()

await page.route("**/*", block_resources)
```

### 使用缓存

```python
# 启用缓存
context = await browser.new_context(
    storage_state="state.json"  # 保存状态
)

# 后续使用缓存的状态
context = await browser.new_context(
    storage_state="state.json"  # 加载状态
)
```

### 并行访问

```python
async def parallel_browse(urls):
    """并行访问多个 URL"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            context = browser.contexts[0]
            
            # 创建多个页面
            pages = [await context.new_page() for _ in urls]
            
            # 并行访问
            tasks = [
                page.goto(url)
                for page, url in zip(pages, urls)
            ]
            await asyncio.gather(*tasks)
            
            # 并行提取标题
            titles = await asyncio.gather(*[
                page.title() for page in pages
            ])
            
            return titles

# 使用
urls = [
    "https://example.com",
    "https://another-site.com",
    "https://third-site.com"
]
titles = asyncio.run(parallel_browse(urls))
```

## 限制和约束

### 会话限制

- 最大并发会话数：10
- 单个会话最长时间：15 分钟
- 会话空闲超时：5 分钟

### 资源限制

- 最大内存使用：2 GB
- 最大页面大小：50 MB
- 最大截图大小：10 MB

### 网络限制

- 请求超时：30 秒
- 最大重定向次数：20
- 某些网站可能被限制访问

## 安全考虑

### URL 验证

```python
from urllib.parse import urlparse

def is_safe_url(url):
    """检查 URL 是否安全"""
    
    try:
        parsed = urlparse(url)
        
        # 只允许 HTTP 和 HTTPS
        if parsed.scheme not in ['http', 'https']:
            return False, "不支持的协议"
        
        # 禁止访问内网
        if parsed.hostname in ['localhost', '127.0.0.1']:
            return False, "禁止访问本地地址"
        
        return True, "URL 安全"
        
    except Exception as e:
        return False, f"URL 解析失败: {e}"

# 使用
url = "https://example.com"
safe, message = is_safe_url(url)

if safe:
    await page.goto(url)
else:
    print(f"拒绝访问: {message}")
```

### 内容过滤

```python
def filter_sensitive_content(text):
    """过滤敏感内容"""
    
    # 移除敏感信息
    import re
    
    # 移除邮箱
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
    
    # 移除电话号码
    text = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[PHONE]', text)
    
    return text
```

## 测试

### 单元测试

```python
import pytest
from bedrock_agentcore.tools.browser_client import browser_session
from playwright.async_api import async_playwright

@pytest.mark.asyncio
async def test_page_navigation():
    """测试页面导航"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            await page.goto("https://example.com")
            
            title = await page.title()
            assert title == "Example Domain"

@pytest.mark.asyncio
async def test_element_interaction():
    """测试元素交互"""
    
    with browser_session('us-west-2') as client:
        ws_url, headers = client.generate_ws_headers()
        
        async with async_playwright() as playwright:
            browser = await playwright.chromium.connect_over_cdp(
                ws_url,
                headers=headers
            )
            
            page = browser.contexts[0].pages[0]
            await page.goto("https://example.com")
            
            # 测试点击
            await page.click("a")
            
            # 验证导航
            assert page.url != "https://example.com"
```

### 集成测试

```bash
# 运行 Browser 集成测试
pytest test_browser_integration.py -v
```

## 最佳实践

### 1. 使用上下文管理器

```python
with browser_session('us-west-2') as client:
    # 浏览器操作
    pass
```

### 2. 设置合理的超时

```python
await page.goto(url, timeout=30000)  # 30 秒
await page.wait_for_selector(selector, timeout=10000)  # 10 秒
```

### 3. 处理所有错误

```python
try:
    await page.goto(url)
except TimeoutError:
    # 处理超时
    pass
except Exception as e:
    # 处理其他错误
    pass
```

### 4. 限制返回内容大小

```python
text = await page.inner_text("body")
# 限制长度
text = text[:1000] if len(text) > 1000 else text
```

## 故障排除

### 问题：会话启动失败

**症状**：
```
Error: Failed to start browser session
```

**解决方法**：
1. 检查 AWS 凭证
2. 确认 IAM 权限
3. 检查区域配置
4. 查看 CloudWatch 日志

### 问题：页面加载超时

**症状**：
```
TimeoutError: Page load timeout
```

**解决方法**：
1. 增加超时时间
2. 检查网络连接
3. 确认目标网站可访问
4. 使用 wait_until="domcontentloaded" 而非 "networkidle"

### 问题：元素未找到

**症状**：
```
Error: Element not found
```

**解决方法**：
1. 等待元素出现
2. 检查选择器是否正确
3. 确认页面已完全加载
4. 使用更宽松的选择器

## 相关资源

- [AgentCore Browser 文档](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-browser.html)
- [Browser API 参考](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agentcore_StartBrowserSession.html)
- [Playwright 文档](https://playwright.dev/python/)
- [Strands Tools 文档](https://github.com/awslabs/strands-agents-tools)
