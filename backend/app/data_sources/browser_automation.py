import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json

try:
    from playwright.async_api import async_playwright, Browser, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    # Define a placeholder for the Page type if Playwright is not installed
    # to avoid a NameError in function signatures.
    Page = Any
    print("Playwright not installed. Browser automation will use simulation mode.")

from .web_scraper import ScrapedContent
from .search_engine import SearchResult
from .content_evaluator import ContentEvaluation, content_evaluator

@dataclass
class BrowserSession:
    session_id: str
    browser: Optional[Any]
    pages: List[Any]
    created_at: datetime
    last_activity: datetime

class BrowserAutomation:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.active_sessions: Dict[str, BrowserSession] = {}
        self.max_concurrent_pages = 5
        
    async def __aenter__(self):
        if PLAYWRIGHT_AVAILABLE:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--disable-gpu'
                ]
            )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def intelligent_research(self, 
                                 research_query: str,
                                 max_sources: int = 20,
                                 quality_threshold: float = 0.7) -> List[Dict[str, Any]]:
        """智能研究：自动搜索、筛选和评估内容"""
        
        print(f"🔍 Starting intelligent research for: {research_query}")
        
        # 1. 搜索阶段
        print("📊 Phase 1: Searching for relevant sources...")
        search_results = await self._search_multiple_engines(research_query, max_sources)
        print(f"Found {len(search_results)} initial search results")
        
        # 2. 初步筛选阶段
        print("🔍 Phase 2: Initial filtering based on authority and relevance...")
        filtered_results = self._initial_filter(search_results, research_query)
        print(f"Filtered to {len(filtered_results)} promising sources")
        
        # 3. 内容抓取阶段
        print("📄 Phase 3: Scraping content from selected sources...")
        scraped_contents = await self._batch_scrape_content(filtered_results)
        print(f"Successfully scraped {len(scraped_contents)} sources")
        
        # 4. 深度评估阶段
        print("🧠 Phase 4: Deep evaluation of content quality and credibility...")
        evaluations = await self._evaluate_scraped_content(scraped_contents, research_query)
        print(f"Completed evaluation of {len(evaluations)} sources")
        
        # 5. 最终筛选阶段
        print("✅ Phase 5: Final selection based on quality threshold...")
        high_quality_sources = self._final_selection(evaluations, quality_threshold)
        print(f"Selected {len(high_quality_sources)} high-quality sources")
        
        # 6. 生成研究报告数据
        research_data = self._compile_research_data(high_quality_sources)
        
        print("🎉 Intelligent research completed successfully!")
        return research_data

    async def _search_multiple_engines(self, query: str, max_results: int) -> List[SearchResult]:
        """多引擎搜索"""
        from .search_engine import search_engine
        
        # 使用不同的搜索策略
        search_strategies = [
            ("comprehensive", max_results // 3),
            ("academic", max_results // 3),
            ("news", max_results // 3)
        ]
        
        all_results = []
        
        async with search_engine:
            for strategy, num_results in search_strategies:
                try:
                    results = await search_engine.search(
                        query, 
                        num_results=num_results,
                        search_type=strategy
                    )
                    all_results.extend(results)
                except Exception as e:
                    print(f"Search error for strategy {strategy}: {e}")
        
        # 去重并按权威性排序
        unique_results = self._deduplicate_search_results(all_results)
        return sorted(unique_results, key=lambda x: x.authority_score, reverse=True)[:max_results]

    def _initial_filter(self, search_results: List[SearchResult], query: str) -> List[SearchResult]:
        """初步筛选搜索结果"""
        filtered = []
        
        for result in search_results:
            # 基本质量检查
            if (result.authority_score >= 0.5 and 
                result.relevance_score >= 0.6 and
                len(result.snippet) > 50):
                filtered.append(result)
        
        return filtered

    async def _batch_scrape_content(self, search_results: List[SearchResult]) -> List[tuple]:
        """批量抓取内容"""
        if PLAYWRIGHT_AVAILABLE:
            return await self._playwright_scrape(search_results)
        else:
            return await self._fallback_scrape(search_results)

    async def _playwright_scrape(self, search_results: List[SearchResult]) -> List[tuple]:
        """使用Playwright抓取内容"""
        scraped_data = []
        
        # 限制并发数量
        semaphore = asyncio.Semaphore(self.max_concurrent_pages)
        
        async def scrape_single(search_result):
            async with semaphore:
                try:
                    page = await self.browser.new_page()
                    
                    # 设置用户代理和其他选项
                    await page.set_user_agent(
                        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                    )
                    
                    # 导航到页面
                    await page.goto(search_result.url, wait_until='domcontentloaded', timeout=30000)
                    
                    # 等待内容加载
                    await page.wait_for_timeout(2000)
                    
                    # 提取内容
                    content_data = await self._extract_page_content(page, search_result.url)
                    
                    await page.close()
                    
                    return (content_data, search_result)
                    
                except Exception as e:
                    print(f"Error scraping {search_result.url}: {e}")
                    return None
        
        # 并行抓取
        tasks = [scrape_single(result) for result in search_results]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 过滤有效结果
        for result in results:
            if result and not isinstance(result, Exception):
                scraped_data.append(result)
        
        return scraped_data

    async def _extract_page_content(self, page: Page, url: str) -> ScrapedContent:
        """从页面提取内容"""
        # 获取页面基本信息
        title = await page.title()
        
        # 提取主要内容
        content_selectors = [
            'article', '.article-content', '.post-content', 
            '.entry-content', '.content', 'main', '#content'
        ]
        
        content = ""
        for selector in content_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    content = await element.inner_text()
                    if len(content) > 200:
                        break
            except:
                continue
        
        # 如果没有找到主要内容，提取所有段落
        if not content:
            try:
                paragraphs = await page.query_selector_all('p')
                content_parts = []
                for p in paragraphs:
                    text = await p.inner_text()
                    if len(text.strip()) > 50:
                        content_parts.append(text.strip())
                content = '\n'.join(content_parts)
            except:
                content = await page.inner_text('body')
        
        # 提取其他元数据
        author = await self._extract_author_playwright(page)
        publish_date = await self._extract_date_playwright(page)
        meta_description = await self._extract_meta_description_playwright(page)
        headers = await self._extract_headers_playwright(page)
        links = await self._extract_links_playwright(page, url)
        
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        
        return ScrapedContent(
            url=url,
            title=title,
            content=content,
            author=author,
            publish_date=publish_date,
            domain=domain,
            content_type=self._classify_content_type(url),
            word_count=len(content.split()),
            language=self._detect_language(content),
            meta_description=meta_description,
            headers=headers,
            links=links,
            images=[],  # 简化处理
            raw_html=""  # 简化处理
        )

    async def _extract_author_playwright(self, page: Page) -> Optional[str]:
        """提取作者信息"""
        author_selectors = [
            '[rel="author"]', '.author', '.byline', 
            '[property="article:author"]', '.post-author'
        ]
        
        for selector in author_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    author = await element.inner_text()
                    if author and len(author.strip()) < 100:
                        return author.strip()
            except:
                continue
        return None

    async def _extract_date_playwright(self, page: Page) -> Optional[datetime]:
        """提取发布日期"""
        date_selectors = [
            'time[datetime]', '[property="article:published_time"]',
            '.publish-date', '.post-date', '.article-date'
        ]
        
        for selector in date_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    date_str = await element.get_attribute('datetime')
                    if not date_str:
                        date_str = await element.inner_text()
                    
                    if date_str:
                        from dateutil import parser
                        return parser.parse(date_str)
            except:
                continue
        return None

    async def _extract_meta_description_playwright(self, page: Page) -> str:
        """提取元描述"""
        try:
            meta_desc = await page.get_attribute('meta[name="description"]', 'content')
            if meta_desc:
                return meta_desc
            
            og_desc = await page.get_attribute('meta[property="og:description"]', 'content')
            if og_desc:
                return og_desc
        except:
            pass
        return ""

    async def _extract_headers_playwright(self, page: Page) -> List[str]:
        """提取标题层级"""
        headers = []
        for i in range(1, 7):  # h1 to h6
            try:
                elements = await page.query_selector_all(f'h{i}')
                for element in elements:
                    text = await element.inner_text()
                    if text.strip():
                        headers.append(f"H{i}: {text.strip()}")
            except:
                continue
        return headers

    async def _extract_links_playwright(self, page: Page, base_url: str) -> List[str]:
        """提取链接"""
        links = []
        try:
            link_elements = await page.query_selector_all('a[href]')
            for element in link_elements:
                href = await element.get_attribute('href')
                if href:
                    from urllib.parse import urljoin
                    full_url = urljoin(base_url, href)
                    if full_url.startswith(('http://', 'https://')):
                        links.append(full_url)
        except:
            pass
        return list(set(links))  # 去重

    async def _fallback_scrape(self, search_results: List[SearchResult]) -> List[tuple]:
        """回退抓取方法（使用web_scraper）"""
        from .web_scraper import web_scraper
        
        scraped_data = []
        urls = [result.url for result in search_results]
        
        async with web_scraper:
            scraped_contents = await web_scraper.batch_scrape(urls)
            
            # 匹配抓取内容和搜索结果
            for scraped_content in scraped_contents:
                matching_result = next(
                    (result for result in search_results if result.url == scraped_content.url),
                    None
                )
                if matching_result:
                    scraped_data.append((scraped_content, matching_result))
        
        return scraped_data

    async def _evaluate_scraped_content(self, 
                                      scraped_data: List[tuple], 
                                      research_query: str) -> List[ContentEvaluation]:
        """评估抓取的内容"""
        evaluations = await content_evaluator.batch_evaluate(scraped_data, research_query)
        return evaluations

    def _final_selection(self, 
                        evaluations: List[ContentEvaluation], 
                        quality_threshold: float) -> List[ContentEvaluation]:
        """最终筛选高质量内容"""
        # 按质量过滤
        high_quality = content_evaluator.filter_by_quality(evaluations, quality_threshold)
        
        # 按相关性排序
        ranked = content_evaluator.rank_by_relevance(high_quality)
        
        return ranked

    def _compile_research_data(self, evaluations: List[ContentEvaluation]) -> List[Dict[str, Any]]:
        """编译研究数据"""
        research_data = []
        
        for evaluation in evaluations:
            data = {
                "url": evaluation.url,
                "title": "High-Quality Source",  # 需要从原始数据获取
                "content": "Comprehensive analysis content...",  # 需要从原始数据获取
                "source_type": "authoritative",
                "authority_score": evaluation.authority_score,
                "credibility_score": evaluation.credibility_score,
                "relevance_score": evaluation.relevance_score,
                "overall_score": evaluation.overall_score,
                "recommendation": evaluation.recommendation,
                "evaluation_summary": {
                    "strengths": evaluation.strengths,
                    "red_flags": evaluation.red_flags,
                    "reasons": evaluation.evaluation_reasons
                },
                "metadata": {
                    "evaluated_at": datetime.now().isoformat(),
                    "quality_threshold_met": evaluation.overall_score >= 0.7,
                    "bias_score": evaluation.bias_score,
                    "factual_accuracy": evaluation.factual_accuracy
                }
            }
            research_data.append(data)
        
        return research_data

    def _classify_content_type(self, url: str) -> str:
        """分类内容类型"""
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.lower()
        
        if any(d in domain for d in ['arxiv.org', 'scholar.google.com', 'pubmed']):
            return 'academic'
        elif any(d in domain for d in ['reuters.com', 'bbc.com', 'cnn.com']):
            return 'news'
        elif domain.endswith('.gov') or 'gov' in domain:
            return 'government'
        else:
            return 'general'

    def _detect_language(self, content: str) -> str:
        """检测语言"""
        import re
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
        english_chars = len(re.findall(r'[a-zA-Z]', content))
        
        if chinese_chars > english_chars:
            return 'zh'
        elif english_chars > 0:
            return 'en'
        else:
            return 'unknown'

    def _deduplicate_search_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """去重搜索结果"""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)
        
        return unique_results

# 全局实例
browser_automation = BrowserAutomation()