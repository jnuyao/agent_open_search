from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import re
import asyncio
from urllib.parse import urlparse

from .web_scraper import ScrapedContent
from .search_engine import SearchResult
from ..ai_processing.llm_integration import llm

@dataclass
class ContentEvaluation:
    url: str
    authority_score: float
    credibility_score: float
    relevance_score: float
    quality_score: float
    bias_score: float  # 0 = highly biased, 1 = neutral
    factual_accuracy: float
    source_reliability: float
    content_depth: float
    overall_score: float
    evaluation_reasons: List[str]
    red_flags: List[str]
    strengths: List[str]
    recommendation: str  # "accept", "review", "reject"

class ContentEvaluator:
    def __init__(self):
        # 权威机构和可信来源
        self.trusted_sources = {
            'tier_1': {  # 最高权威 (0.9-1.0)
                'domains': [
                    'nature.com', 'science.org', 'cell.com', 'nejm.org',
                    'who.int', 'cdc.gov', 'fda.gov', 'nih.gov',
                    'worldbank.org', 'imf.org', 'oecd.org', 'un.org'
                ],
                'base_score': 0.95
            },
            'tier_2': {  # 高权威 (0.8-0.9)
                'domains': [
                    'arxiv.org', 'pubmed.ncbi.nlm.nih.gov', 'ieee.org',
                    'reuters.com', 'bbc.com', 'economist.com',
                    'ft.com', 'wsj.com', 'bloomberg.com'
                ],
                'base_score': 0.85
            },
            'tier_3': {  # 中等权威 (0.6-0.8)
                'domains': [
                    'nytimes.com', 'cnn.com', 'npr.org', 'apnews.com',
                    'springer.com', 'wiley.com', 'elsevier.com'
                ],
                'base_score': 0.7
            }
        }
        
        # 不可信来源标识
        self.unreliable_indicators = [
            'clickbait', 'sensational', 'conspiracy', 'fake news',
            'unverified', 'rumor', 'gossip', 'tabloid'
        ]
        
        # 偏见指标
        self.bias_indicators = {
            'political': ['liberal', 'conservative', 'partisan', 'biased'],
            'commercial': ['sponsored', 'advertisement', 'promoted', 'affiliate'],
            'emotional': ['shocking', 'outrageous', 'unbelievable', 'amazing']
        }

    async def evaluate_content(self, 
                             scraped_content: ScrapedContent, 
                             search_result: SearchResult,
                             research_query: str) -> ContentEvaluation:
        """全面评估内容质量和可信度"""
        
        # 1. 权威性评估
        authority_score = self._evaluate_authority(scraped_content.domain)
        
        # 2. 可信度评估
        credibility_score = await self._evaluate_credibility(scraped_content)
        
        # 3. 相关性评估
        relevance_score = await self._evaluate_relevance(scraped_content, research_query)
        
        # 4. 质量评估
        quality_score = self._evaluate_quality(scraped_content)
        
        # 5. 偏见评估
        bias_score = self._evaluate_bias(scraped_content)
        
        # 6. 事实准确性评估
        factual_accuracy = await self._evaluate_factual_accuracy(scraped_content)
        
        # 7. 来源可靠性评估
        source_reliability = self._evaluate_source_reliability(scraped_content)
        
        # 8. 内容深度评估
        content_depth = self._evaluate_content_depth(scraped_content)
        
        # 计算综合评分
        overall_score = self._calculate_overall_score(
            authority_score, credibility_score, relevance_score,
            quality_score, bias_score, factual_accuracy,
            source_reliability, content_depth
        )
        
        # 生成评估理由和建议
        evaluation_reasons, red_flags, strengths = self._generate_evaluation_details(
            scraped_content, authority_score, credibility_score,
            relevance_score, quality_score, bias_score
        )
        
        # 生成最终建议
        recommendation = self._generate_recommendation(overall_score, red_flags)
        
        return ContentEvaluation(
            url=scraped_content.url,
            authority_score=authority_score,
            credibility_score=credibility_score,
            relevance_score=relevance_score,
            quality_score=quality_score,
            bias_score=bias_score,
            factual_accuracy=factual_accuracy,
            source_reliability=source_reliability,
            content_depth=content_depth,
            overall_score=overall_score,
            evaluation_reasons=evaluation_reasons,
            red_flags=red_flags,
            strengths=strengths,
            recommendation=recommendation
        )

    def _evaluate_authority(self, domain: str) -> float:
        """评估域名权威性"""
        domain_lower = domain.lower()
        
        # 检查各个权威等级
        for tier, config in self.trusted_sources.items():
            if any(trusted_domain in domain_lower for trusted_domain in config['domains']):
                return config['base_score']
        
        # 基于域名后缀的默认评分
        if domain_lower.endswith('.edu'):
            return 0.8  # 教育机构
        elif domain_lower.endswith('.gov'):
            return 0.85  # 政府机构
        elif domain_lower.endswith('.org'):
            return 0.65  # 非营利组织
        elif domain_lower.endswith(('.com', '.net')):
            return 0.5   # 商业网站
        else:
            return 0.4   # 其他域名

    async def _evaluate_credibility(self, content: ScrapedContent) -> float:
        """评估内容可信度"""
        credibility_factors = []
        
        # 1. 作者信息
        if content.author:
            credibility_factors.append(0.8)
        else:
            credibility_factors.append(0.4)
        
        # 2. 发布日期
        if content.publish_date:
            days_old = (datetime.now() - content.publish_date).days
            if days_old <= 30:
                credibility_factors.append(0.9)
            elif days_old <= 365:
                credibility_factors.append(0.7)
            else:
                credibility_factors.append(0.5)
        else:
            credibility_factors.append(0.5)
        
        # 3. 内容长度和深度
        if content.word_count > 500:
            credibility_factors.append(0.8)
        elif content.word_count > 200:
            credibility_factors.append(0.6)
        else:
            credibility_factors.append(0.3)
        
        # 4. 结构化内容
        if len(content.headers) > 3:
            credibility_factors.append(0.8)
        elif len(content.headers) > 0:
            credibility_factors.append(0.6)
        else:
            credibility_factors.append(0.4)
        
        # 5. 引用和链接
        external_links = len([link for link in content.links if urlparse(link).netloc != content.domain])
        if external_links > 5:
            credibility_factors.append(0.8)
        elif external_links > 0:
            credibility_factors.append(0.6)
        else:
            credibility_factors.append(0.4)
        
        return sum(credibility_factors) / len(credibility_factors)

    async def _evaluate_relevance(self, content: ScrapedContent, query: str) -> float:
        """评估内容相关性"""
        try:
            relevance_prompt = f"""
            评估以下内容与研究查询的相关性：
            
            研究查询: {query}
            
            内容标题: {content.title}
            内容摘要: {content.meta_description}
            内容片段: {content.content[:500]}...
            
            请从以下维度评估相关性（0-1分）：
            1. 主题匹配度
            2. 内容深度
            3. 信息价值
            
            返回JSON格式：
            {{
                "topic_match": 0.8,
                "content_depth": 0.7,
                "information_value": 0.9,
                "overall_relevance": 0.8,
                "explanation": "详细解释"
            }}
            """
            
            response = await llm._call_openai(relevance_prompt)
            
            # 尝试解析JSON响应
            import json
            try:
                result = json.loads(response.content)
                return result.get('overall_relevance', 0.5)
            except:
                # 如果解析失败，使用简单的关键词匹配
                return self._simple_relevance_check(content, query)
                
        except Exception as e:
            print(f"Relevance evaluation error: {e}")
            return self._simple_relevance_check(content, query)

    def _simple_relevance_check(self, content: ScrapedContent, query: str) -> float:
        """简单的相关性检查"""
        query_words = set(query.lower().split())
        content_text = (content.title + " " + content.content).lower()
        
        matches = sum(1 for word in query_words if word in content_text)
        return min(matches / len(query_words), 1.0)

    def _evaluate_quality(self, content: ScrapedContent) -> float:
        """评估内容质量"""
        quality_factors = []
        
        # 1. 标题质量
        if len(content.title) > 10 and not any(indicator in content.title.lower() 
                                              for indicator in self.unreliable_indicators):
            quality_factors.append(0.8)
        else:
            quality_factors.append(0.4)
        
        # 2. 内容结构
        if len(content.headers) > 2:
            quality_factors.append(0.8)
        else:
            quality_factors.append(0.5)
        
        # 3. 内容长度适中
        if 300 <= content.word_count <= 5000:
            quality_factors.append(0.8)
        elif content.word_count > 100:
            quality_factors.append(0.6)
        else:
            quality_factors.append(0.3)
        
        # 4. 语言质量（简单检查）
        sentences = content.content.split('.')
        avg_sentence_length = sum(len(s.split()) for s in sentences) / max(len(sentences), 1)
        if 10 <= avg_sentence_length <= 30:
            quality_factors.append(0.8)
        else:
            quality_factors.append(0.6)
        
        return sum(quality_factors) / len(quality_factors)

    def _evaluate_bias(self, content: ScrapedContent) -> float:
        """评估内容偏见程度"""
        bias_score = 1.0  # 开始假设无偏见
        content_text = (content.title + " " + content.content).lower()
        
        # 检查各种偏见指标
        for bias_type, indicators in self.bias_indicators.items():
            bias_count = sum(1 for indicator in indicators if indicator in content_text)
            if bias_count > 0:
                bias_score -= 0.1 * bias_count
        
        # 检查极端词汇
        extreme_words = ['always', 'never', 'all', 'none', 'everyone', 'nobody']
        extreme_count = sum(1 for word in extreme_words if word in content_text)
        bias_score -= 0.05 * extreme_count
        
        return max(bias_score, 0.0)

    async def _evaluate_factual_accuracy(self, content: ScrapedContent) -> float:
        """评估事实准确性"""
        try:
            accuracy_prompt = f"""
            评估以下内容的事实准确性和可验证性：
            
            标题: {content.title}
            内容: {content.content[:1000]}...
            
            请评估：
            1. 是否包含可验证的事实
            2. 是否有明显的错误信息
            3. 数据和统计是否合理
            4. 引用是否充分
            
            返回0-1的准确性评分，其中1表示完全准确。
            只返回数字，不要其他文字。
            """
            
            response = await llm._call_openai(accuracy_prompt)
            
            # 尝试提取数字
            import re
            match = re.search(r'0\.\d+|1\.0|0|1', response.content)
            if match:
                return float(match.group())
            else:
                return 0.7  # 默认中等准确性
                
        except Exception as e:
            print(f"Factual accuracy evaluation error: {e}")
            return 0.7

    def _evaluate_source_reliability(self, content: ScrapedContent) -> float:
        """评估信息源可靠性"""
        reliability_factors = []
        
        # 1. 域名可靠性
        domain_score = self._evaluate_authority(content.domain)
        reliability_factors.append(domain_score)
        
        # 2. 内容类型
        if content.content_type in ['academic', 'government']:
            reliability_factors.append(0.9)
        elif content.content_type == 'news':
            reliability_factors.append(0.7)
        else:
            reliability_factors.append(0.5)
        
        # 3. 发布者信息
        if content.author:
            reliability_factors.append(0.8)
        else:
            reliability_factors.append(0.5)
        
        return sum(reliability_factors) / len(reliability_factors)

    def _evaluate_content_depth(self, content: ScrapedContent) -> float:
        """评估内容深度"""
        depth_factors = []
        
        # 1. 内容长度
        if content.word_count > 1000:
            depth_factors.append(0.9)
        elif content.word_count > 500:
            depth_factors.append(0.7)
        else:
            depth_factors.append(0.4)
        
        # 2. 结构复杂性
        if len(content.headers) > 5:
            depth_factors.append(0.9)
        elif len(content.headers) > 2:
            depth_factors.append(0.7)
        else:
            depth_factors.append(0.4)
        
        # 3. 外部引用
        external_links = len([link for link in content.links if urlparse(link).netloc != content.domain])
        if external_links > 10:
            depth_factors.append(0.9)
        elif external_links > 3:
            depth_factors.append(0.7)
        else:
            depth_factors.append(0.4)
        
        return sum(depth_factors) / len(depth_factors)

    def _calculate_overall_score(self, *scores) -> float:
        """计算综合评分"""
        # 权重分配
        weights = [0.2, 0.15, 0.15, 0.1, 0.1, 0.15, 0.1, 0.05]  # 对应各个评分维度
        
        weighted_sum = sum(score * weight for score, weight in zip(scores, weights))
        return min(weighted_sum, 1.0)

    def _generate_evaluation_details(self, content: ScrapedContent, *scores) -> Tuple[List[str], List[str], List[str]]:
        """生成评估详情"""
        authority_score, credibility_score, relevance_score, quality_score, bias_score = scores[:5]
        
        reasons = []
        red_flags = []
        strengths = []
        
        # 权威性分析
        if authority_score > 0.8:
            strengths.append(f"来源权威性高 ({content.domain})")
        elif authority_score < 0.5:
            red_flags.append(f"来源权威性较低 ({content.domain})")
        
        # 可信度分析
        if credibility_score > 0.7:
            strengths.append("内容可信度较高")
        elif credibility_score < 0.5:
            red_flags.append("内容可信度存疑")
        
        # 相关性分析
        if relevance_score > 0.8:
            strengths.append("与研究主题高度相关")
        elif relevance_score < 0.5:
            red_flags.append("与研究主题相关性较低")
        
        # 质量分析
        if quality_score > 0.7:
            strengths.append("内容质量良好")
        elif quality_score < 0.5:
            red_flags.append("内容质量有待提高")
        
        # 偏见分析
        if bias_score > 0.8:
            strengths.append("内容相对客观中立")
        elif bias_score < 0.6:
            red_flags.append("内容可能存在偏见")
        
        # 生成综合评估理由
        reasons.append(f"权威性: {authority_score:.2f}")
        reasons.append(f"可信度: {credibility_score:.2f}")
        reasons.append(f"相关性: {relevance_score:.2f}")
        reasons.append(f"质量: {quality_score:.2f}")
        reasons.append(f"客观性: {bias_score:.2f}")
        
        return reasons, red_flags, strengths

    def _generate_recommendation(self, overall_score: float, red_flags: List[str]) -> str:
        """生成最终建议"""
        if overall_score >= 0.8 and len(red_flags) == 0:
            return "accept"  # 接受
        elif overall_score >= 0.6 and len(red_flags) <= 1:
            return "review"  # 需要审查
        else:
            return "reject"  # 拒绝

    async def batch_evaluate(self, 
                           contents: List[Tuple[ScrapedContent, SearchResult]], 
                           research_query: str) -> List[ContentEvaluation]:
        """批量评估内容"""
        tasks = []
        for scraped_content, search_result in contents:
            task = self.evaluate_content(scraped_content, search_result, research_query)
            tasks.append(task)
        
        evaluations = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 过滤异常结果
        valid_evaluations = []
        for evaluation in evaluations:
            if isinstance(evaluation, ContentEvaluation):
                valid_evaluations.append(evaluation)
            elif isinstance(evaluation, Exception):
                print(f"Content evaluation error: {evaluation}")
        
        return valid_evaluations

    def filter_by_quality(self, 
                         evaluations: List[ContentEvaluation], 
                         min_score: float = 0.6) -> List[ContentEvaluation]:
        """根据质量过滤内容"""
        return [eval for eval in evaluations if eval.overall_score >= min_score]

    def rank_by_relevance(self, evaluations: List[ContentEvaluation]) -> List[ContentEvaluation]:
        """按相关性排序"""
        return sorted(evaluations, key=lambda x: x.overall_score, reverse=True)

# 全局实例
content_evaluator = ContentEvaluator()