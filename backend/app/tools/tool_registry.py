"""
工具注册表
管理所有可用的研究工具
"""

from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class ToolCategory(Enum):
    SEARCH = "search"
    ANALYSIS = "analysis"
    SYNTHESIS = "synthesis"
    VALIDATION = "validation"
    UTILITY = "utility"


@dataclass
class ToolInfo:
    """工具信息"""
    name: str
    description: str
    category: ToolCategory
    parameters_schema: Dict[str, Any]
    returns_schema: Dict[str, Any]
    usage_examples: List[Dict[str, Any]]
    capabilities: List[str]
    limitations: List[str]


class BaseTool(ABC):
    """工具基类"""
    
    def __init__(self, name: str, description: str, category: ToolCategory):
        self.name = name
        self.description = description
        self.category = category
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """执行工具"""
        pass
    
    @abstractmethod
    def get_schema(self) -> Dict[str, Any]:
        """获取工具schema"""
        pass
    
    def get_info(self) -> ToolInfo:
        """获取工具信息"""
        schema = self.get_schema()
        return ToolInfo(
            name=self.name,
            description=self.description,
            category=self.category,
            parameters_schema=schema.get("parameters", {}),
            returns_schema=schema.get("returns", {}),
            usage_examples=schema.get("examples", []),
            capabilities=schema.get("capabilities", []),
            limitations=schema.get("limitations", [])
        )


class ToolRegistry:
    """工具注册表"""
    
    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
        self.categories: Dict[ToolCategory, List[str]] = {
            category: [] for category in ToolCategory
        }
        self._register_default_tools()
    
    def register_tool(self, tool: BaseTool):
        """注册工具"""
        self.tools[tool.name] = tool
        if tool.name not in self.categories[tool.category]:
            self.categories[tool.category].append(tool.name)
    
    def unregister_tool(self, tool_name: str):
        """注销工具"""
        if tool_name in self.tools:
            tool = self.tools[tool_name]
            del self.tools[tool_name]
            if tool_name in self.categories[tool.category]:
                self.categories[tool.category].remove(tool_name)
    
    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self.tools.get(tool_name)
    
    def get_tools_by_category(self, category: ToolCategory) -> List[BaseTool]:
        """按类别获取工具"""
        tool_names = self.categories.get(category, [])
        return [self.tools[name] for name in tool_names if name in self.tools]
    
    def get_all_tools(self) -> List[BaseTool]:
        """获取所有工具"""
        return list(self.tools.values())
    
    def get_tools_for_phase(self, phase) -> List[Dict[str, Any]]:
        """获取特定阶段的工具"""
        # 根据研究阶段返回相关工具
        phase_tool_mapping = {
            "planning": [ToolCategory.UTILITY],
            "information_gathering": [ToolCategory.SEARCH],
            "analysis": [ToolCategory.ANALYSIS],
            "synthesis": [ToolCategory.SYNTHESIS],
            "validation": [ToolCategory.VALIDATION]
        }
        
        phase_name = phase.value if hasattr(phase, 'value') else str(phase)
        relevant_categories = phase_tool_mapping.get(phase_name, list(ToolCategory))
        
        tools = []
        for category in relevant_categories:
            tools.extend(self.get_tools_by_category(category))
        
        return [tool.get_schema() for tool in tools]
    
    def get_planning_tools(self) -> List[Dict[str, Any]]:
        """获取规划工具"""
        planning_tools = self.get_tools_by_category(ToolCategory.UTILITY)
        return [tool.get_schema() for tool in planning_tools]
    
    def get_validation_tools(self) -> List[Dict[str, Any]]:
        """获取验证工具"""
        validation_tools = self.get_tools_by_category(ToolCategory.VALIDATION)
        return [tool.get_schema() for tool in validation_tools]
    
    def search_tools(self, query: str) -> List[BaseTool]:
        """搜索工具"""
        matching_tools = []
        query_lower = query.lower()
        
        for tool in self.tools.values():
            if (query_lower in tool.name.lower() or 
                query_lower in tool.description.lower()):
                matching_tools.append(tool)
        
        return matching_tools
    
    def get_tool_recommendations(self, task_description: str) -> List[str]:
        """获取工具推荐"""
        # 简化的推荐逻辑
        recommendations = []
        task_lower = task_description.lower()
        
        if any(keyword in task_lower for keyword in ['搜索', 'search', '查找', '收集']):
            recommendations.extend(self.categories[ToolCategory.SEARCH])
        
        if any(keyword in task_lower for keyword in ['分析', 'analyze', '评估', '比较']):
            recommendations.extend(self.categories[ToolCategory.ANALYSIS])
        
        if any(keyword in task_lower for keyword in ['综合', 'synthesize', '总结', '整合']):
            recommendations.extend(self.categories[ToolCategory.SYNTHESIS])
        
        if any(keyword in task_lower for keyword in ['验证', 'validate', '检查', '确认']):
            recommendations.extend(self.categories[ToolCategory.VALIDATION])
        
        return list(set(recommendations))  # 去重
    
    def _register_default_tools(self):
        """注册默认工具"""
        # 这里注册一些基础工具
        
        # 搜索工具
        class WebSearchTool(BaseTool):
            def __init__(self):
                super().__init__("web_search", "网页搜索工具", ToolCategory.SEARCH)
            
            async def execute(self, **kwargs):
                return {"result": "搜索结果", "sources": []}
            
            def get_schema(self):
                return {
                    "name": self.name,
                    "description": self.description,
                    "parameters": {
                        "query": {"type": "string", "description": "搜索查询"},
                        "max_results": {"type": "integer", "description": "最大结果数"}
                    },
                    "returns": {
                        "result": {"type": "string", "description": "搜索结果"},
                        "sources": {"type": "array", "description": "信息源"}
                    },
                    "examples": [
                        {"query": "人工智能发展趋势", "max_results": 10}
                    ],
                    "capabilities": ["网页搜索", "实时信息获取"],
                    "limitations": ["依赖网络连接", "可能有时效性"]
                }
        
        # 分析工具
        class ContentAnalyzerTool(BaseTool):
            def __init__(self):
                super().__init__("content_analyzer", "内容分析工具", ToolCategory.ANALYSIS)
            
            async def execute(self, **kwargs):
                return {"analysis": "分析结果", "insights": []}
            
            def get_schema(self):
                return {
                    "name": self.name,
                    "description": self.description,
                    "parameters": {
                        "content": {"type": "string", "description": "待分析内容"},
                        "analysis_type": {"type": "string", "description": "分析类型"}
                    },
                    "returns": {
                        "analysis": {"type": "string", "description": "分析结果"},
                        "insights": {"type": "array", "description": "洞察"}
                    },
                    "examples": [
                        {"content": "文章内容", "analysis_type": "sentiment"}
                    ],
                    "capabilities": ["情感分析", "主题提取", "关键词识别"],
                    "limitations": ["需要足够的文本长度"]
                }
        
        # 综合工具
        class ReportGeneratorTool(BaseTool):
            def __init__(self):
                super().__init__("report_generator", "报告生成工具", ToolCategory.SYNTHESIS)
            
            async def execute(self, **kwargs):
                return {"report": "生成的报告", "sections": []}
            
            def get_schema(self):
                return {
                    "name": self.name,
                    "description": self.description,
                    "parameters": {
                        "data": {"type": "object", "description": "报告数据"},
                        "template": {"type": "string", "description": "报告模板"}
                    },
                    "returns": {
                        "report": {"type": "string", "description": "生成的报告"},
                        "sections": {"type": "array", "description": "报告章节"}
                    },
                    "examples": [
                        {"data": {"title": "研究报告"}, "template": "standard"}
                    ],
                    "capabilities": ["报告生成", "格式化", "结构化输出"],
                    "limitations": ["依赖模板质量"]
                }
        
        # 验证工具
        class FactCheckerTool(BaseTool):
            def __init__(self):
                super().__init__("fact_checker", "事实检查工具", ToolCategory.VALIDATION)
            
            async def execute(self, **kwargs):
                return {"verified": True, "confidence": 0.9, "sources": []}
            
            def get_schema(self):
                return {
                    "name": self.name,
                    "description": self.description,
                    "parameters": {
                        "claim": {"type": "string", "description": "待验证声明"},
                        "sources": {"type": "array", "description": "参考来源"}
                    },
                    "returns": {
                        "verified": {"type": "boolean", "description": "是否验证通过"},
                        "confidence": {"type": "number", "description": "置信度"},
                        "sources": {"type": "array", "description": "验证来源"}
                    },
                    "examples": [
                        {"claim": "地球是圆的", "sources": ["科学文献"]}
                    ],
                    "capabilities": ["事实验证", "来源检查", "可信度评估"],
                    "limitations": ["依赖可靠数据源"]
                }
        
        # 注册默认工具
        self.register_tool(WebSearchTool())
        self.register_tool(ContentAnalyzerTool())
        self.register_tool(ReportGeneratorTool())
        self.register_tool(FactCheckerTool())
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """获取注册表统计信息"""
        return {
            "total_tools": len(self.tools),
            "categories": {
                category.value: len(tool_names) 
                for category, tool_names in self.categories.items()
            },
            "tool_list": list(self.tools.keys())
        }
    
    def export_tool_catalog(self) -> Dict[str, Any]:
        """导出工具目录"""
        catalog = {
            "registry_info": self.get_registry_stats(),
            "tools": {}
        }
        
        for tool_name, tool in self.tools.items():
            tool_info = tool.get_info()
            catalog["tools"][tool_name] = {
                "name": tool_info.name,
                "description": tool_info.description,
                "category": tool_info.category.value,
                "capabilities": tool_info.capabilities,
                "limitations": tool_info.limitations,
                "schema": tool.get_schema()
            }
        
        return catalog