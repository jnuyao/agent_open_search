from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import re
import asyncio
from datetime import datetime
from .llm_integration import llm

@dataclass
class ContentAnalysis:
    source_url: Optional[str]
    summary: str
    key_points: List[str]
    topics: List[str]
    sentiment: str
    credibility_score: float
    word_count: int
    reading_time: int
    language: str

@dataclass
class ResearchInsight:
    insight_type: str
    content: str
    confidence: float
    sources: List[str]
    timestamp: datetime

class ContentAnalyzer:
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those'
        }

    async def analyze_content(self, content: str, source_url: str = None) -> ContentAnalysis:
        """全面分析内容"""
        # 基础统计
        word_count = len(content.split())
        reading_time = max(1, word_count // 200)  # 假设每分钟200词
        
        # 并行执行多个分析任务
        tasks = [
            self._extract_summary(content),
            self._extract_key_points(content),
            self._extract_topics(content),
            self._analyze_sentiment(content),
            self._assess_credibility(content, source_url),
            self._detect_language(content)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results with type checking
        summary_res, key_points_res, topics_res, sentiment_res, credibility_res, language_res = results

        summary = summary_res if isinstance(summary_res, str) else "Content summary unavailable"
        key_points = key_points_res if isinstance(key_points_res, list) else []
        topics = topics_res if isinstance(topics_res, list) else []
        sentiment = sentiment_res if isinstance(sentiment_res, str) else "neutral"
        credibility_score = credibility_res if isinstance(credibility_res, (float, int)) else 5.0
        language = language_res if isinstance(language_res, str) else "en"
        
        return ContentAnalysis(
            source_url=source_url,
            summary=summary,
            key_points=key_points,
            topics=topics,
            sentiment=sentiment,
            credibility_score=credibility_score,
            word_count=word_count,
            reading_time=reading_time,
            language=language
        )

    async def _extract_summary(self, content: str) -> str:
        """提取内容摘要"""
        if len(content) < 100:
            return content
        
        return await llm.summarize_content(content, max_length=300)

    async def _extract_key_points(self, content: str) -> List[str]:
        """提取关键要点"""
        return await llm.extract_key_points(content)

    async def _extract_topics(self, content: str) -> List[str]:
        """提取主题标签"""
        # 简单的关键词提取
        words = re.findall(r'\b[a-zA-Z]{3,}\b', content.lower())
        word_freq = {}
        
        for word in words:
            if word not in self.stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # 返回频率最高的10个词作为主题
        topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        return [topic[0] for topic in topics]

    async def _analyze_sentiment(self, content: str) -> str:
        """分析情感倾向"""
        # 简单的情感分析（实际应用中可以使用更复杂的模型）
        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'positive', 'success', 'benefit']
        negative_words = ['bad', 'terrible', 'awful', 'negative', 'problem', 'issue', 'concern', 'risk']
        
        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    async def _assess_credibility(self, content: str, source_url: str = None) -> float:
        """评估内容可信度"""
        if source_url:
            credibility_data = await llm.analyze_source_credibility(source_url, content)
            return float(credibility_data.get("credibility_score", 5.0))
        
        # 基于内容特征的简单可信度评估
        score = 5.0
        
        # 检查引用和来源
        if re.search(r'(according to|source:|reference:|study shows)', content.lower()):
            score += 1.0
        
        # 检查数据和统计
        if re.search(r'(\d+%|\d+\.\d+|statistics|data shows)', content):
            score += 0.5
        
        # 检查专业术语
        if len(re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', content)) > 5:
            score += 0.5
        
        return min(10.0, score)

    async def _detect_language(self, content: str) -> str:
        """检测语言"""
        # 简单的语言检测
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
        total_chars = len(content)
        
        if chinese_chars / total_chars > 0.3:
            return "zh"
        else:
            return "en"

    async def synthesize_research_insights(self, content_analyses: List[ContentAnalysis], 
                                         research_query: str) -> List[ResearchInsight]:
        """综合分析生成研究洞察"""
        insights = []
        
        # 汇总所有关键点
        all_key_points = []
        for analysis in content_analyses:
            all_key_points.extend(analysis.key_points)
        
        # 生成趋势洞察
        if len(content_analyses) > 3:
            trend_insight = ResearchInsight(
                insight_type="trend",
                content=f"Based on analysis of {len(content_analyses)} sources, key trends include: " + 
                       ", ".join(all_key_points[:5]),
                confidence=0.8,
                sources=[f"source_{i}" for i in range(len(content_analyses))],
                timestamp=datetime.now()
            )
            insights.append(trend_insight)
        
        # 生成可信度洞察
        avg_credibility = sum(a.credibility_score for a in content_analyses) / len(content_analyses)
        credibility_insight = ResearchInsight(
            insight_type="credibility",
            content=f"Average source credibility: {avg_credibility:.1f}/10. " +
                   ("High reliability sources" if avg_credibility > 7 else 
                    "Moderate reliability sources" if avg_credibility > 5 else "Low reliability sources"),
            confidence=0.9,
            sources=[],
            timestamp=datetime.now()
        )
        insights.append(credibility_insight)
        
        # 生成内容洞察
        total_words = sum(a.word_count for a in content_analyses)
        content_insight = ResearchInsight(
            insight_type="content_overview",
            content=f"Analyzed {total_words} words across {len(content_analyses)} sources. " +
                   f"Estimated reading time: {total_words // 200} minutes.",
            confidence=1.0,
            sources=[],
            timestamp=datetime.now()
        )
        insights.append(content_insight)
        
        return insights

# 全局内容分析器实例
content_analyzer = ContentAnalyzer()