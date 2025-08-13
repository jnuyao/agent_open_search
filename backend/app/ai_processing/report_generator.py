from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import asyncio
from .llm_integration import llm
from .content_analyzer import ContentAnalysis, ResearchInsight

@dataclass
class ReportSection:
    title: str
    content: str
    section_type: str
    confidence: float
    sources: List[str]

@dataclass
class ResearchReport:
    title: str
    executive_summary: str
    sections: List[ReportSection]
    key_findings: List[str]
    recommendations: List[str]
    citations: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    created_at: datetime

class ReportGenerator:
    def __init__(self):
        self.report_templates = {
            "comprehensive": {
                "sections": [
                    "Executive Summary",
                    "Background and Context",
                    "Current State Analysis",
                    "Key Findings",
                    "Trends and Patterns",
                    "Implications and Impact",
                    "Recommendations",
                    "Future Outlook",
                    "Conclusion"
                ]
            },
            "brief": {
                "sections": [
                    "Executive Summary",
                    "Key Findings",
                    "Recommendations",
                    "Conclusion"
                ]
            },
            "technical": {
                "sections": [
                    "Abstract",
                    "Introduction",
                    "Methodology",
                    "Analysis",
                    "Results",
                    "Discussion",
                    "Conclusion"
                ]
            }
        }

    async def generate_comprehensive_report(self, 
                                          research_query: str,
                                          content_analyses: List[ContentAnalysis],
                                          insights: List[ResearchInsight],
                                          template: str = "comprehensive") -> ResearchReport:
        """生成综合研究报告"""
        
        # 准备数据
        all_key_points = []
        all_sources = []
        total_word_count = 0
        
        for analysis in content_analyses:
            all_key_points.extend(analysis.key_points)
            total_word_count += analysis.word_count
            
        # 生成报告标题
        title = await self._generate_report_title(research_query)
        
        # 生成执行摘要
        executive_summary = await self._generate_executive_summary(
            research_query, content_analyses, insights
        )
        
        # 生成各个章节
        sections = await self._generate_report_sections(
            research_query, content_analyses, insights, template
        )
        
        # 提取关键发现
        key_findings = await self._extract_key_findings(content_analyses, insights)
        
        # 生成建议
        recommendations = await self._generate_recommendations(research_query, insights)
        
        # 生成引用
        citations = self._generate_citations(content_analyses)
        
        # 元数据
        metadata = {
            "research_query": research_query,
            "sources_analyzed": len(content_analyses),
            "total_word_count": total_word_count,
            "template_used": template,
            "generation_time": datetime.now().isoformat(),
            "confidence_score": self._calculate_overall_confidence(content_analyses, insights)
        }
        
        return ResearchReport(
            title=title,
            executive_summary=executive_summary,
            sections=sections,
            key_findings=key_findings,
            recommendations=recommendations,
            citations=citations,
            metadata=metadata,
            created_at=datetime.now()
        )

    async def _generate_report_title(self, research_query: str) -> str:
        """生成报告标题"""
        prompt = f"""
        基于研究查询"{research_query}"，生成一个专业、简洁的研究报告标题。
        标题应该：
        1. 准确反映研究内容
        2. 专业且吸引人
        3. 不超过15个词
        
        只返回标题，不要其他内容。
        """
        
        response = await llm._call_llm(prompt)
        return response.content.strip().strip('"')

    async def _generate_executive_summary(self, 
                                        research_query: str,
                                        content_analyses: List[ContentAnalysis],
                                        insights: List[ResearchInsight]) -> str:
        """生成执行摘要"""
        
        # 汇总关键信息
        key_points = []
        for analysis in content_analyses:
            key_points.extend(analysis.key_points[:3])  # 每个分析取前3个要点
        
        insight_summaries = [insight.content for insight in insights[:3]]
        
        prompt = f"""
        基于以下研究信息，生成一个简洁的执行摘要（200-300字）：

        研究查询: {research_query}
        分析的信息源数量: {len(content_analyses)}
        
        关键要点:
        {chr(10).join(f"- {point}" for point in key_points[:10])}
        
        研究洞察:
        {chr(10).join(f"- {summary}" for summary in insight_summaries)}
        
        执行摘要应该包括：
        1. 研究目的和范围
        2. 主要发现
        3. 关键结论
        4. 重要性说明
        """
        
        response = await llm._call_llm(prompt)
        return response.content

    async def _generate_report_sections(self, 
                                      research_query: str,
                                      content_analyses: List[ContentAnalysis],
                                      insights: List[ResearchInsight],
                                      template: str) -> List[ReportSection]:
        """生成报告各章节"""
        
        sections = []
        section_titles = self.report_templates.get(template, self.report_templates["comprehensive"])["sections"]
        
        for section_title in section_titles:
            if section_title == "Executive Summary":
                continue  # 已经单独生成
                
            section_content = await self._generate_section_content(
                section_title, research_query, content_analyses, insights
            )
            
            section = ReportSection(
                title=section_title,
                content=section_content,
                section_type=section_title.lower().replace(" ", "_"),
                confidence=0.8,  # 默认置信度
                sources=[f"source_{i}" for i in range(len(content_analyses))]
            )
            sections.append(section)
        
        return sections

    async def _generate_section_content(self, 
                                      section_title: str,
                                      research_query: str,
                                      content_analyses: List[ContentAnalysis],
                                      insights: List[ResearchInsight]) -> str:
        """生成特定章节内容"""
        
        # 根据章节类型准备相关数据
        relevant_points = []
        for analysis in content_analyses:
            relevant_points.extend(analysis.key_points[:2])
        
        relevant_insights = [insight.content for insight in insights if insight.confidence > 0.7]
        
        prompt = f"""
        为研究报告生成"{section_title}"章节的内容。

        研究主题: {research_query}
        
        相关要点:
        {chr(10).join(f"- {point}" for point in relevant_points[:8])}
        
        相关洞察:
        {chr(10).join(f"- {insight}" for insight in relevant_insights[:3])}
        
        请生成150-250字的专业内容，确保：
        1. 内容与章节标题相关
        2. 基于提供的要点和洞察
        3. 结构清晰，逻辑性强
        4. 使用专业但易懂的语言
        """
        
        response = await llm._call_llm(prompt)
        return response.content

    async def _extract_key_findings(self, 
                                  content_analyses: List[ContentAnalysis],
                                  insights: List[ResearchInsight]) -> List[str]:
        """提取关键发现"""
        
        # 汇总所有关键点
        all_points = []
        for analysis in content_analyses:
            all_points.extend(analysis.key_points)
        
        # 添加洞察内容
        insight_points = [insight.content for insight in insights if insight.confidence > 0.8]
        
        prompt = f"""
        基于以下信息，提取5-7个最重要的关键发现：

        分析要点:
        {chr(10).join(f"- {point}" for point in all_points[:15])}
        
        研究洞察:
        {chr(10).join(f"- {insight}" for insight in insight_points)}
        
        请以JSON格式返回：
        {{"key_findings": ["发现1", "发现2", ...]}}
        
        关键发现应该：
        1. 基于数据和分析
        2. 具有重要意义
        3. 简洁明了
        """
        
        try:
            response = await llm._call_llm(prompt, json_mode=True)
            import json
            data = json.loads(response.content)
            return data.get("key_findings", [])
        except:
            # 如果解析失败，返回基础发现
            return all_points[:5]

    async def _generate_recommendations(self, 
                                      research_query: str,
                                      insights: List[ResearchInsight]) -> List[str]:
        """生成建议"""
        
        insight_summaries = [insight.content for insight in insights]
        
        prompt = f"""
        基于研究主题"{research_query}"和以下洞察，生成3-5个实用的建议：

        研究洞察:
        {chr(10).join(f"- {insight}" for insight in insight_summaries)}
        
        请以JSON格式返回：
        {{"recommendations": ["建议1", "建议2", ...]}}
        
        建议应该：
        1. 基于研究发现
        2. 具有可操作性
        3. 实用且相关
        """
        
        try:
            response = await llm._call_llm(prompt, json_mode=True)
            import json
            data = json.loads(response.content)
            return data.get("recommendations", [])
        except:
            return [
                f"Continue monitoring developments in {research_query}",
                "Conduct further research on identified trends",
                "Consider implications for stakeholders"
            ]

    def _generate_citations(self, content_analyses: List[ContentAnalysis]) -> List[Dict[str, Any]]:
        """生成引用列表"""
        citations = []
        for i, analysis in enumerate(content_analyses):
            citation = {
                "source_id": i + 1,
                "url": analysis.source_url,
                "retrieval_date": datetime.now().strftime('%Y-%m-%d'),
                "word_count": analysis.word_count,
                "credibility_score": analysis.credibility_score
            }
            citations.append(citation)
        
        return citations

    def _calculate_overall_confidence(self, 
                                    content_analyses: List[ContentAnalysis],
                                    insights: List[ResearchInsight]) -> float:
        """计算整体置信度"""
        if not content_analyses:
            return 0.0
        
        # 基于源的可信度
        avg_credibility = sum(a.credibility_score for a in content_analyses) / len(content_analyses)
        credibility_score = min(1.0, avg_credibility / 10.0)
        
        # 基于洞察的置信度
        if insights:
            avg_insight_confidence = sum(i.confidence for i in insights) / len(insights)
        else:
            avg_insight_confidence = 0.5
        
        # 基于数据量
        data_score = min(1.0, len(content_analyses) / 10.0)
        
        # 综合评分
        overall_confidence = (credibility_score * 0.4 + avg_insight_confidence * 0.4 + data_score * 0.2)
        return round(overall_confidence, 2)

    def format_report_as_html(self, report: ResearchReport) -> str:
        """将报告格式化为HTML"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{report.title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
                h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
                h2 {{ color: #34495e; margin-top: 30px; }}
                .executive-summary {{ background: #ecf0f1; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                .key-findings {{ background: #e8f5e8; padding: 15px; border-radius: 5px; }}
                .recommendations {{ background: #fff3cd; padding: 15px; border-radius: 5px; }}
                .metadata {{ font-size: 0.9em; color: #7f8c8d; margin-top: 30px; }}
                .citations {{ font-size: 0.9em; color: #7f8c8d; }}
                ul {{ padding-left: 20px; }}
                li {{ margin-bottom: 5px; }}
            </style>
        </head>
        <body>
            <h1>{report.title}</h1>
            
            <div class="executive-summary">
                <h2>Executive Summary</h2>
                <p>{report.executive_summary}</p>
            </div>
        """
        
        # 添加各个章节
        for section in report.sections:
            html += f"""
            <h2>{section.title}</h2>
            <p>{section.content}</p>
            """
        
        # 添加关键发现
        if report.key_findings:
            html += """
            <div class="key-findings">
                <h2>Key Findings</h2>
                <ul>
            """
            for finding in report.key_findings:
                html += f"<li>{finding}</li>"
            html += "</ul></div>"
        
        # 添加建议
        if report.recommendations:
            html += """
            <div class="recommendations">
                <h2>Recommendations</h2>
                <ul>
            """
            for rec in report.recommendations:
                html += f"<li>{rec}</li>"
            html += "</ul></div>"
        
        # 添加引用
        if report.citations:
            html += """
            <div class="citations">
                <h2>Citations</h2>
                <ol>
            """
            for citation in report.citations:
                url = citation.get('url', '#')
                html += f"<li>Source: <a href='{url}' target='_blank'>{url}</a> (Credibility: {citation.get('credibility_score', 'N/A')}/10)</li>"
            html += "</ol></div>"
        
        # 添加元数据
        html += f"""
            <div class="metadata">
                <h2>Report Metadata</h2>
                <p><strong>Generated:</strong> {report.created_at.strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Sources Analyzed:</strong> {report.metadata.get('sources_analyzed', 0)}</p>
                <p><strong>Total Word Count:</strong> {report.metadata.get('total_word_count', 0)}</p>
                <p><strong>Confidence Score:</strong> {report.metadata.get('confidence_score', 0)}</p>
            </div>
        </body>
        </html>
        """
        
        return html

# 全局报告生成器实例
report_generator = ReportGenerator()