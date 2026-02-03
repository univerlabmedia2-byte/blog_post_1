"""
네이버 블로그 크롤러
상위노출 블로그의 상세 내용 분석
"""

import requests
from bs4 import BeautifulSoup
import re
from collections import Counter
import time

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def analyze_top_blogs(keyword, count=5):
    """
    상위 블로그 상세 분석

    Args:
        keyword: 검색 키워드
        count: 분석할 블로그 수 (3~7 권장)

    Returns:
        dict: 분석 결과
    """
    result = {
        'keyword': keyword,
        'success': True,
        'blogs': [],
        'analysis': {
            'avg_length': 0,
            'avg_images': 0,
            'common_structure': [],
            'keyword_density': 0,
            'common_phrases': [],
            'heading_patterns': []
        }
    }

    try:
        # 1. 네이버 VIEW 탭 검색
        search_url = f'https://search.naver.com/search.naver?where=view&query={keyword}'
        response = requests.get(search_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        # 2. 블로그 URL 추출
        blog_items = soup.select('.view_wrap')[:count]
        blog_urls = []

        for item in blog_items:
            link = item.select_one('.title_link')
            if link and 'blog.naver.com' in link.get('href', ''):
                blog_urls.append(link.get('href'))

        # 3. 각 블로그 상세 분석
        total_length = 0
        total_images = 0
        all_headings = []
        all_words = []

        for i, url in enumerate(blog_urls[:count]):
            blog_data = analyze_single_blog(url)
            if blog_data:
                result['blogs'].append(blog_data)
                total_length += blog_data.get('content_length', 0)
                total_images += blog_data.get('image_count', 0)
                all_headings.extend(blog_data.get('headings', []))
                all_words.extend(blog_data.get('keywords', []))

            # 요청 간 딜레이
            time.sleep(0.5)

        # 4. 종합 분석
        blog_count = len(result['blogs'])
        if blog_count > 0:
            result['analysis']['avg_length'] = total_length // blog_count
            result['analysis']['avg_images'] = total_images // blog_count

            # 자주 사용되는 단어
            word_counts = Counter(all_words)
            result['analysis']['common_phrases'] = word_counts.most_common(20)

            # 소제목 패턴
            heading_counts = Counter(all_headings)
            result['analysis']['heading_patterns'] = heading_counts.most_common(10)

            # 키워드 밀도 계산
            keyword_count = sum(1 for word in all_words if keyword in word)
            if len(all_words) > 0:
                result['analysis']['keyword_density'] = round(keyword_count / len(all_words) * 100, 2)

    except Exception as e:
        result['success'] = False
        result['error'] = str(e)

    return result

def analyze_single_blog(url):
    """
    단일 블로그 글 상세 분석

    Args:
        url: 블로그 URL

    Returns:
        dict: 블로그 분석 결과
    """
    try:
        # 네이버 블로그 모바일 버전으로 접근 (더 간단한 구조)
        mobile_url = url.replace('blog.naver.com', 'm.blog.naver.com')

        response = requests.get(mobile_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        # 제목 추출
        title = ''
        title_elem = soup.select_one('.se-title-text, .tit_h3, .__se_title')
        if title_elem:
            title = title_elem.get_text(strip=True)

        # 본문 추출
        content = ''
        content_elem = soup.select_one('.se-main-container, .post_ct, .__se_component_area')
        if content_elem:
            content = content_elem.get_text(separator=' ', strip=True)

        # 이미지 수
        images = soup.select('.se-image-resource, .post_ct img, .__se_component_area img')
        image_count = len(images)

        # 소제목 추출
        headings = []
        heading_elems = soup.select('.se-text-paragraph-align-center, .se-section-subTitle, strong')
        for h in heading_elems:
            text = h.get_text(strip=True)
            if 10 < len(text) < 50:  # 적절한 길이의 소제목만
                headings.append(text)

        # 키워드 추출 (명사)
        words = re.findall(r'[가-힣]{2,}', content)
        # 불용어 제거
        stopwords = {'있는', '하는', '되는', '위한', '대한', '통한', '있다', '하다', '것', '수', '등', '및', '그리고', '하지만', '그래서', '때문에'}
        keywords = [w for w in words if w not in stopwords and len(w) >= 2]

        # 글 구조 분석
        structure = analyze_structure(content)

        return {
            'url': url,
            'title': title,
            'content_length': len(content),
            'image_count': image_count,
            'headings': headings[:10],
            'keywords': keywords[:100],
            'structure': structure,
            'preview': content[:300] + '...' if len(content) > 300 else content
        }

    except Exception as e:
        return None

def analyze_structure(content):
    """글 구조 분석"""
    structure = {
        'has_intro': False,
        'has_conclusion': False,
        'paragraph_count': 0,
        'has_list': False,
        'has_emphasis': False
    }

    # 문단 수 추정
    paragraphs = content.split('\n\n')
    structure['paragraph_count'] = len([p for p in paragraphs if len(p) > 50])

    # 도입부/결론 확인
    intro_keywords = ['안녕하세요', '오늘은', '이번에는', '소개해', '알아보']
    conclusion_keywords = ['감사합니다', '도움이', '궁금하', '문의', '상담', '였습니다']

    for kw in intro_keywords:
        if kw in content[:200]:
            structure['has_intro'] = True
            break

    for kw in conclusion_keywords:
        if kw in content[-300:]:
            structure['has_conclusion'] = True
            break

    # 리스트/강조 확인
    if '1.' in content or '①' in content or '•' in content:
        structure['has_list'] = True

    if '**' in content or '!!' in content:
        structure['has_emphasis'] = True

    return structure

def get_blog_content_for_learning(url):
    """
    학습용 블로그 콘텐츠 추출 (좋은글/나쁜글 분석용)

    Returns:
        dict: 원본 포맷 포함 상세 정보
    """
    try:
        mobile_url = url.replace('blog.naver.com', 'm.blog.naver.com')
        response = requests.get(mobile_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        # HTML 구조 그대로 추출
        content_elem = soup.select_one('.se-main-container, .post_ct')
        if content_elem:
            return {
                'url': url,
                'html': str(content_elem),
                'text': content_elem.get_text(separator='\n', strip=True),
                'success': True
            }
        return {'success': False, 'error': 'Content not found'}

    except Exception as e:
        return {'success': False, 'error': str(e)}

if __name__ == '__main__':
    # 테스트
    result = analyze_top_blogs('부평 피부과', 3)
    print(f"분석된 블로그 수: {len(result['blogs'])}")
    print(f"평균 글 길이: {result['analysis']['avg_length']}")
    print(f"평균 이미지 수: {result['analysis']['avg_images']}")
