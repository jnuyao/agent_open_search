import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import json

@dataclass
class ScrapedContent:
    url: str
    title: str
    content: str
    author: Optional[str]
    publish_date: Optional[datetime]
    domain: str
    content_type: str  # article, paper, news, blog, etc.
    word_count: int
    language: str
    meta_description: str
    headers: List[str]
    links: List[str]
    images: List[str]
    raw_html: str

class WebScraper:
    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # 权威域名列表
        self.authoritative_domains = {
            'academic': [
                'arxiv.org', 'scholar.google.com', 'pubmed.ncbi.nlm.nih.gov',
                'ieee.org', 'acm.org', 'springer.com', 'nature.com',
                'science.org', 'cell.com', 'nejm.org', 'bmj.com'
            ],
            'news': [
                'reuters.com', 'bbc.com', 'cnn.com', 'nytimes.com',
                'wsj.com', 'ft.com', 'economist.com', 'bloomberg.com',
                'apnews.com', 'npr.org'
            ],
            'government': [
                'gov', 'edu', 'who.int', 'worldbank.org', 'imf.org',
                'oecd.org', 'un.org', 'europa.eu'
            ],
            'tech': [
                'github.com', 'stackoverflow.com', 'medium.com',
                'techcrunch.com', 'wired.com', 'arstechnica.com'
            ]
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def scrape_url(self, url: str) -> Optional[ScrapedContent]:
        """抓取单个URL的内容"""
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    print(f"Failed to fetch {url}: HTTP {response.status}")
                    return None
                
                html = await response.text()
                return self._parse_html(url, html)
                
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return None

    def _parse_html(self, url: str, html: str) -> ScrapedContent:
        """解析HTML内容"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # 移除脚本和样式标签
        for script in soup(["script", "style", "nav", "footer", "aside"]):
            script.decompose()
        
        # 提取基本信息
        title = self._extract_title(soup)
        content = self._extract_main_content(soup)
        author = self._extract_author(soup)
        publish_date = self._extract_publish_date(soup)
        meta_description = self._extract_meta_description(soup)
        
        # 提取结构化信息
        headers = self._extract_headers(soup)
        links = self._extract_links(soup, url)
        images = self._extract_images(soup, url)
        
        # 分析内容
        domain = urlparse(url).netloc
        content_type = self._classify_content_type(url, soup)
        word_count = len(content.split())
        language = self._detect_language(content)
        
        return ScrapedContent(
            url=url,
            title=title,
            content=content,
            author=author,
            publish_date=publish_date,
            domain=domain,
            content_type=content_type,
            word_count=word_count,
            language=language,
            meta_description=meta_description,
            headers=headers,
            links=links,
            images=images,
            raw_html=html
        )

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取标题"""
        # 尝试多种标题提取方法
        title_selectors = [
            'h1',
            'title',
            '[property="og:title"]',
            '[name="twitter:title"]',
            '.article-title',
            '.post-title',
            '.entry-title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if len(title) > 10:  # 确保标题有意义
                    return title
        
        return "Untitled"

    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """提取主要内容"""
        # 尝试多种内容提取方法
        content_selectors = [
            'article',
            '.article-content',
            '.post-content',
            '.entry-content',
            '.content',
            'main',
            '.main-content',
            '#content'
        ]
        
        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                content = element.get_text(separator='\n', strip=True)
                if len(content) > 200:  # 确保内容充实
                    return content
        
        # 如果没有找到特定容器，提取所有段落
        paragraphs = soup.find_all('p')
        content = '\n'.join([p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 50])
        
        return content if content else soup.get_text(separator='\n', strip=True)

    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """提取作者信息"""
        author_selectors = [
            '[rel="author"]',
            '.author',
            '.byline',
            '[property="article:author"]',
            '[name="author"]',
            '.post-author',
            '.article-author'
        ]
        
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                author = element.get_text(strip=True)
                if author and len(author) < 100:  # 合理的作者名长度
                    return author
        
        return None

    def _extract_publish_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """提取发布日期"""
        date_selectors = [
            '[property="article:published_time"]',
            '[property="article:modified_time"]',
            'time[datetime]',
            '.publish-date',
            '.post-date',
            '.article-date'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                date_str = element.get('datetime') or element.get('content') or element.get_text(strip=True)
                if date_str:
                    try:
                        # 尝试解析多种日期格式
                        from dateutil import parser
                        return parser.parse(date_str)
                    except:
                        continue
        
        return None

    def _extract_meta_description(self, soup: BeautifulSoup) -> str:
        """提取元描述"""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            return meta_desc.get('content', '')
        
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc:
            return og_desc.get('content', '')
        
        return ''

    def _extract_headers(self, soup: BeautifulSoup) -> List[str]:
        """提取标题层级"""
        headers = []
        for i in range(1, 7):  # h1 to h6
            for header in soup.find_all(f'h{i}'):
                text = header.get_text(strip=True)
                if text:
                    headers.append(f"H{i}: {text}")
        return headers

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """提取链接"""
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            if full_url.startswith(('http://', 'https://')):
                links.append(full_url)
        return list(set(links))  # 去重

    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """提取图片"""
        images = []
        for img in soup.find_all('img', src=True):
            src = img['src']
            full_url = urljoin(base_url, src)
            if full_url.startswith(('http://', 'https://')):
                images.append(full_url)
        return list(set(images))  # 去重

    def _classify_content_type(self, url: str, soup: BeautifulSoup) -> str:
        """分类内容类型"""
        domain = urlparse(url).netloc.lower()
        
        # 基于域名分类
        for category, domains in self.authoritative_domains.items():
            if any(auth_domain in domain for auth_domain in domains):
                return category
        
        # 基于URL路径分类
        path = urlparse(url).path.lower()
        if any(keyword in path for keyword in ['paper', 'article', 'research', 'study']):
            return 'academic'
        elif any(keyword in path for keyword in ['news', 'press', 'breaking']):
            return 'news'
        elif any(keyword in path for keyword in ['blog', 'post', 'opinion']):
            return 'blog'
        
        # 基于HTML结构分类
        if soup.find('meta', attrs={'property': 'article:published_time'}):
            return 'article'
        
        return 'general'

    def _detect_language(self, content: str) -> str:
        """检测语言（简单实现）"""
        # 简单的中英文检测
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
        english_chars = len(re.findall(r'[a-zA-Z]', content))
        
        if chinese_chars > english_chars:
            return 'zh'
        elif english_chars > 0:
            return 'en'
        else:
            return 'unknown'

    async def batch_scrape(self, urls: List[str], max_concurrent: int = 5) -> List[ScrapedContent]:
        """批量抓取URL"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_with_semaphore(url):
            async with semaphore:
                return await self.scrape_url(url)
        
        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 过滤掉异常和None结果
        scraped_contents = []
        for result in results:
            if isinstance(result, ScrapedContent):
                scraped_contents.append(result)
            elif isinstance(result, Exception):
                print(f"Scraping error: {result}")
        
        return scraped_contents

# 全局实例
web_scraper = WebScraper()