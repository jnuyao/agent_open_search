# AI Integration Guide - DeepResearch Agent

## 🤖 AI功能概览

DeepResearch Agent现在集成了完整的AI处理能力，包括：

### 核心AI模块

1. **LLM集成** (`llm_integration.py`)
   - OpenAI GPT模型集成
   - 智能查询分析
   - 聊天对话生成
   - 内容总结和分析

2. **内容分析器** (`content_analyzer.py`)
   - 智能内容分析
   - 关键点提取
   - 情感分析
   - 可信度评估

3. **报告生成器** (`report_generator.py`)
   - 自动报告生成
   - 多种报告模板
   - HTML格式输出
   - 引用管理

4. **研究协调器** (`research_orchestrator.py`)
   - 完整研究流程管理
   - 实时进度跟踪
   - 异步任务处理
   - 会话状态管理

## 🚀 AI功能特性

### 智能聊天
- **上下文理解**: 基于对话历史生成相关回复
- **研究引导**: 智能识别研究需求并引导用户
- **多轮对话**: 支持复杂的多轮交互

### 智能研究
- **查询分析**: 自动分析用户查询并扩展关键词
- **研究规划**: 生成详细的研究计划和策略
- **内容收集**: 模拟多源数据收集（可扩展真实数据源）
- **智能分析**: 深度分析收集的内容

### 自动报告生成
- **综合报告**: 基于研究结果生成专业报告
- **多种模板**: 支持综合型、简要型、技术型报告
- **智能总结**: 自动生成执行摘要和关键发现
- **引用管理**: 自动生成引用和参考文献

## 🔧 配置说明

### 环境变量配置
```bash
# 复制环境变量模板
cp backend/.env.example backend/.env

# 编辑配置文件
nano backend/.env
```

### 必需配置项
```env
# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-3.5-turbo
MAX_TOKENS=2000

# 研究配置
MAX_SOURCES_PER_RESEARCH=10
RESEARCH_TIMEOUT_MINUTES=30
DEFAULT_REPORT_TEMPLATE=comprehensive
```

## 📊 AI工作流程

### 1. 聊天交互流程
```
用户消息 → LLM分析 → 上下文理解 → 智能回复 → 用户界面
```

### 2. 研究流程
```
用户查询 → 查询分析 → 研究规划 → 数据收集 → 内容分析 → 洞察生成 → 报告生成
```

### 3. 进度跟踪
```
初始化 → 分析查询 → 规划研究 → 收集数据 → 分析内容 → 生成洞察 → 创建报告 → 完成
```

## 🛠️ API接口

### AI增强的WebSocket事件
```javascript
// 发送聊天消息（AI回复）
{
  "type": "chat_message",
  "message": "研究人工智能的最新发展"
}

// 启动AI研究会话
{
  "type": "start_research",
  "query": "人工智能在医疗领域的应用",
  "options": {
    "template": "comprehensive",
    "max_sources": 10
  }
}
```

### AI研究状态API
```bash
# 获取AI研究状态
GET /api/research/{session_id}/ai-status

# 暂停AI研究
PUT /api/research/{session_id}/ai-pause

# 恢复AI研究
PUT /api/research/{session_id}/ai-resume

# 取消AI研究
DELETE /api/research/{session_id}/ai-cancel
```

## 🎯 使用示例

### 1. 启动AI聊天
```python
# 前端JavaScript
websocket.send(JSON.stringify({
  type: "chat_message",
  message: "我想研究量子计算的发展现状"
}));
```

### 2. 开始AI研究
```python
# 前端JavaScript
websocket.send(JSON.stringify({
  type: "start_research",
  query: "量子计算在密码学中的应用",
  options: {
    template: "technical",
    max_sources: 15
  }
}));
```

### 3. 监听研究进度
```javascript
websocket.onmessage = function(event) {
  const data = JSON.parse(event.data);
  
  if (data.type === "research_progress") {
    console.log(`进度: ${data.progress}%`);
    console.log(`当前步骤: ${data.step}`);
    console.log(`阶段: ${data.stage}`);
  }
};
```

## 🔍 AI模拟模式

当没有配置OpenAI API密钥时，系统会自动启用模拟模式：

### 模拟功能
- **智能回复**: 基于关键词生成相关回复
- **研究内容**: 生成模拟的研究内容
- **报告生成**: 创建结构化的演示报告
- **进度跟踪**: 完整的研究流程模拟

### 切换到真实AI
1. 获取OpenAI API密钥
2. 在`.env`文件中配置`OPENAI_API_KEY`
3. 重启后端服务
4. 系统自动切换到真实AI模式

## 🚀 扩展指南

### 添加新的AI功能
1. 在`ai_processing`目录创建新模块
2. 实现相应的AI处理逻辑
3. 在`research_orchestrator.py`中集成
4. 更新API接口

### 集成其他AI模型
1. 在`llm_integration.py`中添加新的模型支持
2. 实现模型特定的调用逻辑
3. 更新配置文件
4. 测试兼容性

### 添加数据源
1. 在`data_sources`目录创建新的数据源模块
2. 实现数据收集逻辑
3. 在研究协调器中注册
4. 更新内容分析器

## 📈 性能优化

### AI调用优化
- **缓存机制**: 缓存常见查询的AI回复
- **批量处理**: 批量处理多个AI请求
- **异步处理**: 使用异步调用提高并发性能

### 内存管理
- **会话清理**: 定期清理过期的研究会话
- **内容限制**: 限制单次处理的内容大小
- **资源监控**: 监控AI处理的资源使用

## 🔒 安全考虑

### API密钥安全
- 使用环境变量存储API密钥
- 不在代码中硬编码敏感信息
- 定期轮换API密钥

### 内容过滤
- 实施内容安全检查
- 过滤敏感或不当内容
- 记录和监控AI交互

## 🐛 故障排除

### 常见问题
1. **AI回复慢**: 检查网络连接和API配额
2. **模拟模式**: 确认API密钥配置正确
3. **内存不足**: 调整处理批次大小
4. **超时错误**: 增加请求超时时间

### 调试技巧
- 查看控制台日志
- 使用健康检查端点
- 监控API调用次数
- 检查环境变量配置

这个AI集成为DeepResearch Agent提供了强大的智能研究能力，可以根据需要进一步扩展和优化！