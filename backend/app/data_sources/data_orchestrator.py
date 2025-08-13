import asyncio
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
import json

from .browser_automation import browser_automation
from .search_engine import search_engine, SearchResult
from .web_scraper import web_scraper, ScrapedContent
from .content_evaluator import content_evaluator, ContentEvaluation

@dataclass
class DataSourceResult:
    query: str
    total_sources_found: int
    sources_evaluated: int
    high_quality_sources: int
    average_quality_score: float
    research_data: List[Dict[str, Any]]
    evaluation_summary: Dict[str, Any]
    processing_time: float
    timestamp: datetime

class DataSourceOrchestrator:
    def __init__(self):
        self.progress_callbacks: List[Callable] = []
        
    def add_progress_callback(self, callback: Callable):
        """添加进度回调函数"""
        self.progress_callbacks.append(callback)
    
    async def _notify_progress(self, stage: str, progress: int, message: str):
        """通知进度更新"""
        for callback in self.progress_callbacks:
            try:
                await callback(stage, progress, message)
            except Exception as e:
                print(f"Progress callback error: {e}")

    async def comprehensive_research(self, 
                                   research_query: str,
                                   max_sources: int = 25,
                                   quality_threshold: float = 0.7,
                                   enable_browser_automation: bool = True) -> DataSourceResult:
        """执行全面的数据源研究"""
        
        start_time = datetime.now()
        
        await self._notify_progress("data_collection", 0, "Starting comprehensive data research...")
        
        try:
            if enable_browser_automation:
                # 使用浏览器自动化进行智能研究
                research_data = await self._browser_automated_research(
                    research_query, max_sources, quality_threshold
                )
            else:
                # 使用传统方法进行研究
                research_data = await self._traditional_research(
                    research_query, max_sources, quality_threshold
                )
            
            # 计算统计信息
            processing_time = (datetime.now() - start_time).total_seconds()
            
            high_quality_count = len([d for d in research_data if d.get('overall_score', 0) >= quality_threshold])
            avg_quality = sum(d.get('overall_score', 0) for d in research_data) / max(len(research_data), 1)
            
            # 生成评估摘要
            evaluation_summary = self._generate_evaluation_summary(research_data)
            
            await self._notify_progress("data_collection", 100, "Data research completed successfully!")
            
            return DataSourceResult(
                query=research_query,
                total_sources_found=len(research_data),
                sources_evaluated=len(research_data),
                high_quality_sources=high_quality_count,
                average_quality_score=avg_quality,
                research_data=research_data,
                evaluation_summary=evaluation_summary,
                processing_time=processing_time,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            await self._notify_progress("data_collection", -1, f"Data research failed: {str(e)}")
            raise

    async def _browser_automated_research(self, 
                                        research_query: str,
                                        max_sources: int,
                                        quality_threshold: float) -> List[Dict[str, Any]]:
        """使用浏览器自动化进行研究"""
        
        await self._notify_progress("data_collection", 10, "Initializing browser automation...")
        
        async with browser_automation:
            research_data = await browser_automation.intelligent_research(
                research_query, max_sources, quality_threshold
            )
        
        return research_data

    async def _traditional_research(self, 
                                  research_query: str,
                                  max_sources: int,
                                  quality_threshold: float) -> List[Dict[str, Any]]:
        """使用传统方法进行研究"""
        
        # 1. 搜索阶段
        await self._notify_progress("data_collection", 20, "Searching for relevant sources...")
        
        search_results = []
        async with search_engine:
            # 多策略搜索
            strategies = ["comprehensive", "academic", "news"]
            for i, strategy in enumerate(strategies):
                try:
                    results = await search_engine.search(
                        research_query,
                        num_results=max_sources // len(strategies),
                        search_type=strategy
                    )
                    search_results.extend(results)
                    
                    progress = 20 + (i + 1) * 10
                    await self._notify_progress("data_collection", progress, 
                                              f"Completed {strategy} search...")
                except Exception as e:
                    print(f"Search error for {strategy}: {e}")
        
        # 去重
        unique_results = self._deduplicate_results(search_results)
        
        # 2. 内容抓取阶段
        await self._notify_progress("data_collection", 50, "Scraping content from sources...")
        
        scraped_data = []
        async with web_scraper:
            urls = [result.url for result in unique_results[:max_sources]]
            scraped_contents = await web_scraper.batch_scrape(urls)
            
            # 匹配抓取内容和搜索结果
            for scraped_content in scraped_contents:
                matching_result = next(
                    (result for result in unique_results if result.url == scraped_content.url),
                    None
                )
                if matching_result:
                    scraped_data.append((scraped_content, matching_result))
        
        await self._notify_progress("data_collection", 70, "Content scraping completed...")
        
        # 3. 内容评估阶段
        await self._notify_progress("data_collection", 80, "Evaluating content quality and credibility...")
        
        evaluations = await content_evaluator.batch_evaluate(scraped_data, research_query)
        
        # 4. 筛选高质量内容
        high_quality_evaluations = content_evaluator.filter_by_quality(evaluations, quality_threshold)
        ranked_evaluations = content_evaluator.rank_by_relevance(high_quality_evaluations)
        
        await self._notify_progress("data_collection", 90, "Compiling research results...")
        
        # 5. 编译研究数据
        research_data = []
        for evaluation in ranked_evaluations:
            # 找到对应的原始内容
            original_content = next(
                (content for content, _ in scraped_data if content.url == evaluation.url),
                None
            )
            
            if original_content:
                data = {
                    "url": evaluation.url,
                    "title": original_content.title,
                    "content": original_content.content,
                    "author": original_content.author,
                    "publish_date": original_content.publish_date.isoformat() if original_content.publish_date else None,
                    "domain": original_content.domain,
                    "source_type": original_content.content_type,
                    "word_count": original_content.word_count,
                    "language": original_content.language,
                    
                    # 评估结果
                    "authority_score": evaluation.authority_score,
                    "credibility_score": evaluation.credibility_score,
                    "relevance_score": evaluation.relevance_score,
                    "quality_score": evaluation.quality_score,
                    "bias_score": evaluation.bias_score,
                    "factual_accuracy": evaluation.factual_accuracy,
                    "overall_score": evaluation.overall_score,
                    "recommendation": evaluation.recommendation,
                    
                    # 评估详情
                    "evaluation_summary": {
                        "strengths": evaluation.strengths,
                        "red_flags": evaluation.red_flags,
                        "reasons": evaluation.evaluation_reasons
                    },
                    
                    # 元数据
                    "metadata": {
                        "scraped_at": datetime.now().isoformat(),
                        "headers": original_content.headers,
                        "external_links": len([link for link in original_content.links 
                                             if original_content.domain not in link]),
                        "meta_description": original_content.meta_description
                    }
                }
                research_data.append(data)
        
        return research_data

    def _deduplicate_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """去重搜索结果"""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)
        
        return unique_results

    def _generate_evaluation_summary(self, research_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成评估摘要"""
        if not research_data:
            return {
                "total_sources": 0,
                "quality_distribution": {},
                "source_types": {},
                "average_scores": {},
                "recommendations": {}
            }
        
        # 质量分布
        quality_ranges = {
            "excellent": len([d for d in research_data if d.get('overall_score', 0) >= 0.9]),
            "good": len([d for d in research_data if 0.7 <= d.get('overall_score', 0) < 0.9]),
            "fair": len([d for d in research_data if 0.5 <= d.get('overall_score', 0) < 0.7]),
            "poor": len([d for d in research_data if d.get('overall_score', 0) < 0.5])
        }
        
        # 来源类型分布
        source_types = {}
        for data in research_data:
            source_type = data.get('source_type', 'unknown')
            source_types[source_type] = source_types.get(source_type, 0) + 1
        
        # 平均评分
        scores = ['authority_score', 'credibility_score', 'relevance_score', 
                 'quality_score', 'bias_score', 'factual_accuracy', 'overall_score']
        average_scores = {}
        for score in scores:
            values = [d.get(score, 0) for d in research_data]
            average_scores[score] = sum(values) / len(values) if values else 0
        
        # 建议分布
        recommendations = {}
        for data in research_data:
            rec = data.get('recommendation', 'unknown')
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        return {
            "total_sources": len(research_data),
            "quality_distribution": quality_ranges,
            "source_types": source_types,
            "average_scores": average_scores,
            "recommendations": recommendations,
            "top_domains": self._get_top_domains(research_data),
            "language_distribution": self._get_language_distribution(research_data)
        }

    def _get_top_domains(self, research_data: List[Dict[str, Any]]) -> Dict[str, int]:
        """获取顶级域名分布"""
        domains = {}
        for data in research_data:
            domain = data.get('domain', 'unknown')
            domains[domain] = domains.get(domain, 0) + 1
        
        # 返回前10个域名
        sorted_domains = sorted(domains.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_domains[:10])

    def _get_language_distribution(self, research_data: List[Dict[str, Any]]) -> Dict[str, int]:
        """获取语言分布"""
        languages = {}
        for data in research_data:
            lang = data.get('language', 'unknown')
            languages[lang] = languages.get(lang, 0) + 1
        
        return languages

    async def quick_source_check(self, urls: List[str], research_query: str) -> List[Dict[str, Any]]:
        """快速检查指定URL的质量"""
        
        await self._notify_progress("source_check", 0, "Starting quick source evaluation...")
        
        # 抓取内容
        scraped_data = []
        async with web_scraper:
            scraped_contents = await web_scraper.batch_scrape(urls)
            
            for scraped_content in scraped_contents:
                # 创建虚拟搜索结果
                search_result = SearchResult(
                    title=scraped_content.title,
                    url=scraped_content.url,
                    snippet=scraped_content.meta_description or scraped_content.content[:200],
                    domain=scraped_content.domain,
                    publish_date=scraped_content.publish_date,
                    relevance_score=0.8,  # 默认相关性
                    source_type=scraped_content.content_type,
                    authority_score=0.7   # 默认权威性
                )
                scraped_data.append((scraped_content, search_result))
        
        await self._notify_progress("source_check", 50, "Evaluating source quality...")
        
        # 评估内容
        evaluations = await content_evaluator.batch_evaluate(scraped_data, research_query)
        
        await self._notify_progress("source_check", 100, "Source evaluation completed!")
        
        # 编译结果
        results = []
        for evaluation in evaluations:
            original_content = next(
                (content for content, _ in scraped_data if content.url == evaluation.url),
                None
            )
            
            if original_content:
                result = {
                    "url": evaluation.url,
                    "title": original_content.title,
                    "domain": original_content.domain,
                    "overall_score": evaluation.overall_score,
                    "recommendation": evaluation.recommendation,
                    "strengths": evaluation.strengths,
                    "red_flags": evaluation.red_flags,
                    "authority_score": evaluation.authority_score,
                    "credibility_score": evaluation.credibility_score,
                    "relevance_score": evaluation.relevance_score
                }
                results.append(result)
        
        return results

# 全局实例
data_orchestrator = DataSourceOrchestrator()