"""
AI 원고 생성 모듈
Claude API를 사용하여 블로그 글 자동 생성
"""

from config import Config
from database import get_prompts
import json

# anthropic은 API 키가 있을 때만 import (데모 모드 지원)
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

def generate_article(keyword, industry='business', seo_data=None, custom_prompt=''):
    """
    AI로 블로그 원고 생성

    Args:
        keyword: 타겟 키워드
        industry: 업종 (medical/business)
        seo_data: SEO 분석 데이터
        custom_prompt: 사용자 추가 프롬프트

    Returns:
        dict: 생성된 글 정보
    """
    result = {
        'success': False,
        'title': '',
        'content': '',
        'error': None
    }

    try:
        # API 키 확인 - 없거나 모듈 없으면 데모 모드
        if not Config.ANTHROPIC_API_KEY or not ANTHROPIC_AVAILABLE:
            return generate_demo_article(keyword, industry, seo_data)

        client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

        # 프롬프트 구성
        system_prompt = build_system_prompt(industry)
        user_prompt = build_user_prompt(keyword, seo_data, custom_prompt)

        # Claude API 호출
        message = client.messages.create(
            model=Config.CLAUDE_MODEL,
            max_tokens=4000,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # 응답 파싱
        response_text = message.content[0].text

        # 제목과 본문 분리
        title, content = parse_article_response(response_text)

        result['success'] = True
        result['title'] = title
        result['content'] = content

    except anthropic.APIError as e:
        result['error'] = f'Claude API 오류: {str(e)}'
    except Exception as e:
        result['error'] = f'원고 생성 오류: {str(e)}'

    return result

def build_system_prompt(industry):
    """시스템 프롬프트 구성"""

    # DB에서 프롬프트 가져오기
    common_prompts = get_prompts('common')
    industry_prompts = get_prompts(industry)

    system_prompt = """당신은 네이버 블로그 SEO 전문가이자 콘텐츠 작가입니다.
상위노출을 위한 최적화된 블로그 글을 작성합니다.

## 기본 규칙
1. 키워드를 자연스럽게 제목과 본문에 배치
2. 독자가 공감할 수 있는 도입부 작성
3. 3~5개의 소제목으로 구조화
4. 각 섹션에 구체적이고 유용한 정보 제공
5. 마지막에 CTA(행동 유도) 포함

## 출력 형식
반드시 아래 형식으로 출력하세요:

[제목]
여기에 제목 작성

[본문]
여기에 본문 작성

"""

    # 공통 프롬프트 추가
    for prompt in common_prompts:
        system_prompt += f"\n\n### {prompt['name']}\n{prompt['content']}"

    # 업종별 프롬프트 추가
    for prompt in industry_prompts:
        system_prompt += f"\n\n### {prompt['name']}\n{prompt['content']}"

    return system_prompt

def build_user_prompt(keyword, seo_data, custom_prompt):
    """사용자 프롬프트 구성"""

    prompt = f"""다음 키워드로 블로그 글을 작성해주세요.

## 타겟 키워드
{keyword}

"""

    # SEO 분석 데이터가 있으면 추가
    if seo_data:
        if seo_data.get('related_keywords'):
            prompt += f"\n## 연관 키워드\n{', '.join(seo_data['related_keywords'][:10])}\n"

        if seo_data.get('common_words'):
            words = [w[0] for w in seo_data['common_words'][:10]]
            prompt += f"\n## 자주 사용되는 단어\n{', '.join(words)}\n"

        if seo_data.get('title_patterns'):
            prompt += "\n## 상위 블로그 제목 예시\n"
            for pattern in seo_data['title_patterns'][:5]:
                prompt += f"- {pattern.get('title', '')}\n"

        if seo_data.get('analysis', {}).get('avg_length'):
            avg_length = seo_data['analysis']['avg_length']
            prompt += f"\n## 권장 글 길이\n약 {avg_length}자 내외\n"

    # 사용자 추가 프롬프트
    if custom_prompt:
        prompt += f"\n## 추가 요청사항\n{custom_prompt}\n"

    prompt += """
## 작성 요청
위 정보를 참고하여 SEO에 최적화된 블로그 글을 작성해주세요.
반드시 [제목]과 [본문] 형식을 지켜주세요.
"""

    return prompt

def parse_article_response(response_text):
    """응답에서 제목과 본문 분리"""
    title = ''
    content = ''

    # [제목] 파싱
    if '[제목]' in response_text:
        parts = response_text.split('[제목]')
        if len(parts) > 1:
            title_part = parts[1]
            if '[본문]' in title_part:
                title = title_part.split('[본문]')[0].strip()
            else:
                title = title_part.split('\n')[0].strip()

    # [본문] 파싱
    if '[본문]' in response_text:
        content = response_text.split('[본문]')[1].strip()
    elif title:
        # [본문] 태그 없이 제목 다음이 본문인 경우
        content = response_text.split(title)[1].strip() if title in response_text else response_text

    # 제목이 없으면 첫 줄 사용
    if not title and content:
        lines = content.split('\n')
        title = lines[0].strip()
        content = '\n'.join(lines[1:]).strip()

    return title, content

def regenerate_section(keyword, section_title, section_content, feedback):
    """
    특정 섹션만 재생성

    Args:
        keyword: 키워드
        section_title: 섹션 제목
        section_content: 기존 섹션 내용
        feedback: 개선 요청사항

    Returns:
        str: 재생성된 섹션 내용
    """
    try:
        if not Config.ANTHROPIC_API_KEY:
            return section_content

        client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

        prompt = f"""다음 블로그 섹션을 개선해주세요.

## 키워드
{keyword}

## 섹션 제목
{section_title}

## 기존 내용
{section_content}

## 개선 요청
{feedback}

개선된 섹션 내용만 출력해주세요.
"""

        message = client.messages.create(
            model=Config.CLAUDE_MODEL,
            max_tokens=1000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return message.content[0].text

    except Exception as e:
        return section_content

def generate_demo_article(keyword, industry, seo_data):
    """
    데모 모드: API 키 없이 샘플 원고 생성

    Args:
        keyword: 타겟 키워드
        industry: 업종
        seo_data: SEO 분석 데이터

    Returns:
        dict: 샘플 원고
    """
    # 업종별 샘플 원고
    if industry == 'medical':
        title = f"{keyword} 추천! 전문의가 알려주는 피부 관리 비법"
        content = f"""안녕하세요, 오늘은 **{keyword}**에 대해 알려드리려고 합니다.

피부 고민이 있으신 분들이라면 이 글이 도움이 되실 거예요.

## ✔ {keyword}를 선택할 때 확인해야 할 3가지

### 1. 전문의 직접 상담 여부

피부과를 선택할 때 가장 중요한 것은 **전문의가 직접 상담**하는지 여부입니다.
피부 상태는 개인마다 다르기 때문에, 전문가의 정확한 진단이 필수입니다.

### 2. 시술 장비 및 시설

최신 장비를 보유하고 있는지, 위생 관리는 철저한지 확인해보세요.
좋은 장비는 시술 효과와 안전성에 직접적인 영향을 미칩니다.

### 3. 사후 관리 프로그램

시술 후 관리가 어떻게 이루어지는지도 중요합니다.
**체계적인 사후 관리**가 있는 곳을 선택하시는 것이 좋습니다.

## ✔ 이런 분들께 추천드려요

- 피부 트러블로 고민이신 분
- 안티에이징 시술을 고려하시는 분
- 전문적인 피부 상담이 필요하신 분

## 마무리

{keyword}에서 여러분의 피부 고민을 해결해보세요.
궁금하신 점이 있으시면 언제든 상담 문의 주세요!

---
*본 글은 정보 제공 목적으로 작성되었으며, 개인차가 있을 수 있습니다.*
*의료법을 준수하여 작성되었습니다.*"""

    else:  # business
        title = f"{keyword} 완벽 가이드 | 전문가가 알려드립니다"
        content = f"""안녕하세요! 오늘은 **{keyword}**에 대해 자세히 알아보겠습니다.

이 글을 끝까지 읽으시면 {keyword}에 대한 모든 것을 이해하실 수 있을 거예요.

## ✔ {keyword}란?

{keyword}는 많은 분들이 관심을 가지고 계신 주제입니다.
최근 트렌드와 함께 그 중요성이 더욱 부각되고 있죠.

### 핵심 포인트 3가지

**1. 전문성**
해당 분야의 전문 지식과 경험이 중요합니다.
꼼꼼하게 비교하고 선택하세요.

**2. 신뢰성**
검증된 서비스인지 확인해보세요.
후기와 평판을 참고하시는 것이 좋습니다.

**3. 가성비**
가격 대비 품질을 고려하세요.
무조건 저렴한 것보다 **가치 있는 선택**이 중요합니다.

## ✔ 이용 방법

1. 먼저 상담을 통해 니즈를 파악합니다
2. 맞춤 솔루션을 제안받습니다
3. 서비스를 이용하고 피드백을 남깁니다

## ✔ 자주 묻는 질문

**Q. 비용은 얼마나 드나요?**
A. 상황에 따라 다르지만, 상담을 통해 정확한 견적을 받아보실 수 있습니다.

**Q. 기간은 얼마나 걸리나요?**
A. 일반적으로 2주~4주 정도 소요됩니다.

## 마무리

{keyword}에 대해 더 궁금하신 점이 있으시면 문의해주세요!
전문가가 친절하게 안내해드립니다.

**지금 바로 상담받아보세요!**"""

    # 연관 키워드가 있으면 추가
    if seo_data and seo_data.get('related_keywords'):
        related = ', '.join(seo_data['related_keywords'][:5])
        content += f"\n\n---\n**연관 키워드**: {related}"

    return {
        'success': True,
        'title': title,
        'content': content,
        'demo_mode': True
    }


if __name__ == '__main__':
    # 테스트 (API 키 없어도 데모 모드로 동작)
    result = generate_article(
        keyword='부평 피부과',
        industry='medical',
        seo_data={
            'related_keywords': ['부평 피부과 추천', '부평역 피부과', '인천 피부과'],
            'common_words': [('피부', 10), ('시술', 8), ('관리', 7)]
        }
    )
    print(result)
