import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import re
from urllib.parse import quote_plus, urljoin
import os

@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    domain: str
    publish_date: Optional[datetime]
    relevance_score: float
    source_type: str  # academic, news, government, commercial
    authority_score: float

class SearchEngine:
    def __init__(self):
        self.session = None
        
        # 搜索引擎配置
        self.search_engines = {
            'google': {
                'url': 'https://www.googleapis.com/customsearch/v1',
                'api_key': os.getenv('GOOGLE_SEARCH_API_KEY'),
                'cx': os.getenv('GOOGLE_SEARCH_CX')
            },
            'bing': {
                'url': 'https://api.bing.microsoft.com/v7.0/search',
                'api_key': os.getenv('BING_SEARCH_API_KEY')
            }
        }
        
        # 权威性评分规则
        self.authority_scores = {
            # 学术机构
            'arxiv.org': 0.95,
            'scholar.google.com': 0.9,
            'pubmed.ncbi.nlm.nih.gov': 0.95,
            'ieee.org': 0.9,
            'acm.org': 0.9,
            'springer.com': 0.85,
            'nature.com': 0.95,
            'science.org': 0.95,
            'cell.com': 0.9,
            'nejm.org': 0.95,
            
            # 新闻机构
            'reuters.com': 0.9,
            'bbc.com': 0.85,
            'cnn.com': 0.8,
            'nytimes.com': 0.85,
            'wsj.com': 0.85,
            'ft.com': 0.85,
            'economist.com': 0.9,
            'bloomberg.com': 0.85,
            'apnews.com': 0.9,
            'npr.org': 0.8,
            
            # 政府和国际组织
            'who.int': 0.95,
            'worldbank.org': 0.9,
            'imf.org': 0.9,
            'oecd.org': 0.9,
            'un.org': 0.9,
            'europa.eu': 0.85,
            
            # 技术平台
            'github.com': 0.8,
            'stackoverflow.com': 0.75,
            'medium.com': 0.6,
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def search(self, 
                    query: str, 
                    num_results: int = 20,
                    search_type: str = 'comprehensive',
                    time_filter: Optional[str] = None) -> List[SearchResult]:
        """执行搜索"""
        
        # 根据搜索类型调整查询
        enhanced_queries = self._enhance_query(query, search_type)
        
        all_results = []
        
        # 并行搜索多个引擎
        search_tasks = []
        for enhanced_query in enhanced_queries:
            if self.search_engines['google']['api_key']:
                search_tasks.append(self._search_google(enhanced_query, num_results // len(enhanced_queries)))
            if self.search_engines['bing']['api_key']:
                search_tasks.append(self._search_bing(enhanced_query, num_results // len(enhanced_queries)))
        
        if not search_tasks:
            # 如果没有API密钥，使用模拟搜索
            return await self._simulate_search(query, num_results)
        
        search_results = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        # 合并结果
        for results in search_results:
            if isinstance(results, list):
                all_results.extend(results)
        
        # 去重和排序
        unique_results = self._deduplicate_results(all_results)
        scored_results = self._score_and_rank_results(unique_results, query)
        
        return scored_results[:num_results]

    def _enhance_query(self, query: str, search_type: str) -> List[str]:
        """增强搜索查询"""
        base_query = query
        enhanced_queries = [base_query]
        
        if search_type == 'academic':
            enhanced_queries.extend([
                f'{query} site:arxiv.org OR site:scholar.google.com',
                f'{query} research paper study',
                f'{query} academic journal article'
            ])
        elif search_type == 'news':
            enhanced_queries.extend([
                f'{query} site:reuters.com OR site:bbc.com OR site:nytimes.com',
                f'{query} news latest breaking',
                f'{query} current events recent'
            ])
        elif search_type == 'government':
            enhanced_queries.extend([
                f'{query} site:gov OR site:who.int OR site:worldbank.org',
                f'{query} official government policy',
                f'{query} regulatory official report'
            ])
        elif search_type == 'comprehensive':
            enhanced_queries.extend([
                f'{query} research study analysis',
                f'{query} expert opinion professional',
                f'{query} data statistics report'
            ])
        
        return enhanced_queries[:3]  # 限制查询数量

    async def _search_google(self, query: str, num_results: int) -> List[SearchResult]:
        """Google搜索"""
        try:
            params = {
                'key': self.search_engines['google']['api_key'],
                'cx': self.search_engines['google']['cx'],
                'q': query,
                'num': min(num_results, 10)  # Google API限制
            }
            
            async with self.session.get(self.search_engines['google']['url'], params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_google_results(data)
                else:
                    print(f"Google search failed: {response.status}")
                    return []
        except Exception as e:
            print(f"Google search error: {e}")
            return []

    async def _search_bing(self, query: str, num_results: int) -> List[SearchResult]:
        """Bing搜索"""
        try:
            headers = {
                'Ocp-Apim-Subscription-Key': self.search_engines['bing']['api_key']
            }
            params = {
                'q': query,
                'count': min(num_results, 50),  # Bing API限制
                'responseFilter': 'webpages'
            }
            
            async with self.session.get(
                self.search_engines['bing']['url'], 
                headers=headers, 
                params=params
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_bing_results(data)
                else:
                    print(f"Bing search failed: {response.status}")
                    return []
        except Exception as e:
            print(f"Bing search error: {e}")
            return []

    def _parse_google_results(self, data: Dict[str, Any]) -> List[SearchResult]:
        """解析Google搜索结果"""
        results = []
        items = data.get('items', [])
        
        for item in items:
            result = SearchResult(
                title=item.get('title', ''),
                url=item.get('link', ''),
                snippet=item.get('snippet', ''),
                domain=self._extract_domain(item.get('link', '')),
                publish_date=self._extract_date_from_snippet(item.get('snippet', '')),
                relevance_score=0.8,  # Google结果通常相关性较高
                source_type=self._classify_source_type(item.get('link', '')),
                authority_score=self._calculate_authority_score(item.get('link', ''))
            )
            results.append(result)
        
        return results

    def _parse_bing_results(self, data: Dict[str, Any]) -> List[SearchResult]:
        """解析Bing搜索结果"""
        results = []
        webpages = data.get('webPages', {}).get('value', [])
        
        for item in webpages:
            result = SearchResult(
                title=item.get('name', ''),
                url=item.get('url', ''),
                snippet=item.get('snippet', ''),
                domain=self._extract_domain(item.get('url', '')),
                publish_date=self._extract_date_from_snippet(item.get('snippet', '')),
                relevance_score=0.75,  # Bing结果相关性稍低
                source_type=self._classify_source_type(item.get('url', '')),
                authority_score=self._calculate_authority_score(item.get('url', ''))
            )
            results.append(result)
        
        return results

    async def _simulate_search(self, query: str, num_results: int) -> List[SearchResult]:
        """模拟搜索结果（用于演示）"""
        # 模拟权威来源的搜索结果
        simulated_results = [
            SearchResult(
                title=f"Research Study on {query}: Comprehensive Analysis",
                url="https://arxiv.org/abs/2024.12345",
                snippet=f"This comprehensive study examines {query} through multiple perspectives, providing detailed analysis and evidence-based conclusions.",
                domain="arxiv.org",
                publish_date=datetime.now() - timedelta(days=30),
                relevance_score=0.95,
                source_type="academic",
                authority_score=0.95
            ),
            SearchResult(
                title=f"Latest Developments in {query} - Nature",
                url="https://nature.com/articles/nature2024-12345",
                snippet=f"Recent breakthroughs in {query} research reveal new insights and potential applications across various fields.",
                domain="nature.com",
                publish_date=datetime.now() - timedelta(days=15),
                relevance_score=0.9,
                source_type="academic",
                authority_score=0.95
            ),
            SearchResult(
                title=f"{query}: Industry Report and Market Analysis",
                url="https://reuters.com/technology/2024/12/08/analysis",
                snippet=f"Industry experts analyze the current state and future prospects of {query}, highlighting key trends and challenges.",
                domain="reuters.com",
                publish_date=datetime.now() - timedelta(days=7),
                relevance_score=0.85,
                source_type="news",
                authority_score=0.9
            ),
            SearchResult(
                title=f"Government Policy on {query} - Official Report",
                url="https://who.int/publications/2024/report-analysis",
                snippet=f"Official government analysis of {query} policies and their impact on society and economy.",
                domain="who.int",
                publish_date=datetime.now() - timedelta(days=45),
                relevance_score=0.8,
                source_type="government",
                authority_score=0.95
            )
        ]
        
        return simulated_results[:num_results]

    def _extract_domain(self, url: str) -> str:
        """提取域名"""
        from urllib.parse import urlparse
        return urlparse(url).netloc

    def _extract_date_from_snippet(self, snippet: str) -> Optional[datetime]:
        """从摘要中提取日期"""
        # 简单的日期提取（可以改进）
        date_patterns = [
            r'(\d{4}-\d{2}-\d{2})',
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, snippet)
            if match:
                try:
                    from dateutil import parser
                    return parser.parse(match.group(1))
                except:
                    continue
        
        return None

    def _classify_source_type(self, url: str) -> str:
        """分类信息源类型"""
        domain = self._extract_domain(url).lower()
        
        academic_domains = ['arxiv.org', 'scholar.google.com', 'pubmed.ncbi.nlm.nih.gov', 'ieee.org', 'nature.com', 'science.org']
        news_domains = ['reuters.com', 'bbc.com', 'cnn.com', 'nytimes.com', 'wsj.com']
        government_domains = ['gov', 'who.int', 'worldbank.org', 'un.org']
        
        if any(d in domain for d in academic_domains):
            return 'academic'
        elif any(d in domain for d in news_domains):
            return 'news'
        elif any(d in domain for d in government_domains) or domain.endswith('.gov'):
            return 'government'
        else:
            return 'commercial'

    def _calculate_authority_score(self, url: str) -> float:
        """计算权威性评分"""
        domain = self._extract_domain(url).lower()
        
        # 精确匹配
        if domain in self.authority_scores:
            return self.authority_scores[domain]
        
        # 模糊匹配
        for auth_domain, score in self.authority_scores.items():
            if auth_domain in domain:
                return score
        
        # 基于域名后缀的默认评分
        if domain.endswith('.edu'):
            return 0.8
        elif domain.endswith('.gov'):
            return 0.85
        elif domain.endswith('.org'):
            return 0.7
        else:
            return 0.5  # 商业网站默认评分

    def _deduplicate_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """去重搜索结果"""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)
        
        return unique_results

    def _score_and_rank_results(self, results: List[SearchResult], query: str) -> List[SearchResult]:
        """评分和排序结果"""
        # 计算综合评分
        for result in results:
            # 综合评分 = 相关性 * 0.4 + 权威性 * 0.4 + 时效性 * 0.2
            time_score = self._calculate_time_score(result.publish_date)
            result.relevance_score = (
                result.relevance_score * 0.4 + 
                result.authority_score * 0.4 + 
                time_score * 0.2
            )
        
        # 按综合评分排序
        return sorted(results, key=lambda x: x.relevance_score, reverse=True)

    def _calculate_time_score(self, publish_date: Optional[datetime]) -> float:
        """计算时效性评分"""
        if not publish_date:
            return 0.5  # 未知日期给中等评分
        
        days_ago = (datetime.now() - publish_date).days
        
        if days_ago <= 7:
            return 1.0  # 一周内
        elif days_ago <= 30:
            return 0.8  # 一月内
        elif days_ago <= 90:
            return 0.6  # 三月内
        elif days_ago <= 365:
            return 0.4  # 一年内
        else:
            return 0.2  # 超过一年

# 全局实例
search_engine = SearchEngine()