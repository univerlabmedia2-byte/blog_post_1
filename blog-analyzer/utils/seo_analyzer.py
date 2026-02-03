"""
SEO 키워드 분석 모듈
네이버 검색 결과를 분석하여 키워드 관련 정보 추출
"""

import requests
from bs4 import BeautifulSoup
import re
from collections import Counter
import time

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def analyze_keyword(keyword, count=5):
    """
    키워드 분석 수행

    Args:
        keyword: 분석할 키워드
        count: 분석할 상위 블로그 수

    Returns:
        dict: 분석 결과
    """
    result = {
        'keyword': keyword,
        'success': True,
        'related_keywords': [],
        'keyword_frequency': {},
        'common_words': [],
        'avg_content_length': 0,
        'title_patterns': [],
        'top_blogs': []
    }

    try:
        # 1. 네이버 검색 결과 가져오기
        search_url = f'https://search.naver.com/search.naver?where=view&query={keyword}'
        response = requests.get(search_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        # 2. 연관 검색어 추출
        related = soup.select('.keyword_list .item')
        result['related_keywords'] = [item.get_text(strip=True) for item in related[:10]]

        # 3. 상위 블로그 목록 추출
        blog_items = soup.select('.view_wrap')[:count]

        for item in blog_items:
            blog_info = extract_blog_info(item)
            if blog_info:
                result['top_blogs'].append(blog_info)

        # 4. 제목 패턴 분석
        titles = [blog.get('title', '') for blog in result['top_blogs']]
        result['title_patterns'] = analyze_title_patterns(titles, keyword)

        # 5. 키워드 빈도 분석 (제목 기준)
        all_titles = ' '.join(titles)
        words = re.findall(r'[가-힣]+', all_titles)
        word_counts = Counter(words)
        # 키워드 자체와 일반적인 단어 제외
        stopwords = {'있는', '하는', '되는', '위한', '대한', '통한', '있다', '하다', '것', '수', '등', '및', '의', '에', '를', '은', '는'}
        for word in list(word_counts.keys()):
            if word in stopwords or len(word) < 2:
                del word_counts[word]

        result['common_words'] = word_counts.most_common(15)
        result['keyword_frequency'] = dict(word_counts.most_common(20))

    except Exception as e:
        result['success'] = False
        result['error'] = str(e)

    return result

def extract_blog_info(item):
    """블로그 아이템에서 정보 추출"""
    try:
        title_elem = item.select_one('.title_link')
        desc_elem = item.select_one('.dsc_txt')
        source_elem = item.select_one('.source_txt')
        date_elem = item.select_one('.sub_time')

        title = title_elem.get_text(strip=True) if title_elem else ''
        url = title_elem.get('href', '') if title_elem else ''
        description = desc_elem.get_text(strip=True) if desc_elem else ''
        source = source_elem.get_text(strip=True) if source_elem else ''
        date = date_elem.get_text(strip=True) if date_elem else ''

        return {
            'title': title,
            'url': url,
            'description': description,
            'source': source,
            'date': date
        }
    except:
        return None

def analyze_title_patterns(titles, keyword):
    """제목 패턴 분석"""
    patterns = []

    for title in titles:
        pattern_info = {
            'title': title,
            'has_keyword': keyword in title,
            'has_question': '?' in title,
            'has_numbers': bool(re.search(r'\d+', title)),
            'length': len(title),
            'keywords_found': []
        }

        # 키워드 위치 분석
        if keyword in title:
            idx = title.find(keyword)
            if idx == 0:
                pattern_info['keyword_position'] = 'start'
            elif idx < len(title) // 2:
                pattern_info['keyword_position'] = 'early'
            else:
                pattern_info['keyword_position'] = 'late'

        patterns.append(pattern_info)

    return patterns

def get_naver_suggestions(keyword):
    """네이버 자동완성 키워드 가져오기"""
    try:
        url = f'https://ac.search.naver.com/nx/ac?q={keyword}&con=1&frm=nv&ans=2&r_format=json&r_enc=UTF-8&r_unicode=0&t_koreng=1&run=2&rev=4&q_enc=UTF-8'
        response = requests.get(url, headers=HEADERS, timeout=5)
        data = response.json()

        suggestions = []
        if 'items' in data and len(data['items']) > 0:
            for item in data['items'][0]:
                if isinstance(item, list) and len(item) > 0:
                    suggestions.append(item[0])

        return suggestions[:10]
    except:
        return []

if __name__ == '__main__':
    # 테스트
    result = analyze_keyword('부평 피부과')
    print(result)
