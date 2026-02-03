"""
AI 원고 생성 모듈
Claude API를 사용하여 블로그 글 자동 생성
XML 기반 SEO 규칙 및 글쓰기 스타일 적용
"""

from config import Config
from database import get_prompts
import json
import os
import xml.etree.ElementTree as ET
import random

# anthropic은 API 키가 있을 때만 import (데모 모드 지원)
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

# XML 파일 경로
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO_RULES_PATH = os.path.join(BASE_DIR, 'seo_rules.xml')
WRITING_STYLE_PATH = os.path.join(BASE_DIR, 'writing_style.xml')
TITLE_PATTERNS_PATH = os.path.join(BASE_DIR, 'title_patterns.xml')

def load_xml_rules():
    """XML 파일에서 규칙 로드"""
    rules = {
        'seo': None,
        'writing': None,
        'titles': None
    }

    try:
        if os.path.exists(SEO_RULES_PATH):
            rules['seo'] = ET.parse(SEO_RULES_PATH).getroot()
        if os.path.exists(WRITING_STYLE_PATH):
            rules['writing'] = ET.parse(WRITING_STYLE_PATH).getroot()
        if os.path.exists(TITLE_PATTERNS_PATH):
            rules['titles'] = ET.parse(TITLE_PATTERNS_PATH).getroot()
    except Exception as e:
        print(f"XML 로드 오류: {e}")

    return rules

def get_title_patterns_text(xml_root):
    """제목 패턴을 텍스트로 변환"""
    if xml_root is None:
        return ""

    patterns_text = "## 효과적인 제목 패턴\n\n"

    for pattern in xml_root.findall('.//pattern'):
        name = pattern.find('name')
        template = pattern.find('template')
        examples = pattern.findall('.//example')

        if name is not None and template is not None:
            patterns_text += f"### {name.text}\n"
            patterns_text += f"패턴: {template.text}\n"
            if examples:
                patterns_text += "예시:\n"
                for ex in examples[:2]:
                    patterns_text += f"- {ex.text}\n"
            patterns_text += "\n"

    return patterns_text

def get_seo_rules_text(xml_root):
    """SEO 규칙을 텍스트로 변환"""
    if xml_root is None:
        return ""

    rules_text = "## SEO 최적화 규칙\n\n"

    # 키워드 배치 규칙
    keyword_rules = xml_root.findall('.//keyword_placement/rule')
    if keyword_rules:
        rules_text += "### 키워드 배치\n"
        for rule in keyword_rules[:5]:
            name = rule.find('name')
            desc = rule.find('description')
            if name is not None and desc is not None:
                rules_text += f"- **{name.text}**: {desc.text}\n"
        rules_text += "\n"

    # 콘텐츠 구조 규칙
    structure_rules = xml_root.findall('.//content_structure/rule')
    if structure_rules:
        rules_text += "### 콘텐츠 구조\n"
        for rule in structure_rules[:4]:
            name = rule.find('name')
            if name is not None:
                for child in rule:
                    if child.tag not in ['name', 'reason']:
                        rules_text += f"- {name.text}: {child.text}\n"
                        break
        rules_text += "\n"

    return rules_text

def get_writing_style_text(xml_root, industry):
    """글쓰기 스타일을 텍스트로 변환"""
    if xml_root is None:
        return ""

    style_text = "## 글쓰기 스타일\n\n"

    # 글 구조
    sections = xml_root.findall('.//article_structure/section')
    if sections:
        style_text += "### 글 구조\n"
        for section in sections:
            name = section.find('name')
            length = section.find('length')
            purpose = section.find('purpose')
            if name is not None:
                style_text += f"- **{name.text}**"
                if length is not None:
                    style_text += f" ({length.text})"
                if purpose is not None:
                    style_text += f": {purpose.text}"
                style_text += "\n"
        style_text += "\n"

    # 업종별 톤앤매너
    industry_elem = xml_root.find(f'.//industry[@id="{industry}"]')
    if industry_elem is not None:
        tone = industry_elem.find('tone')
        if tone is not None:
            style_text += f"### 톤앤매너\n{tone.text}\n\n"

        chars = industry_elem.findall('.//characteristics/char')
        if chars:
            style_text += "### 특징\n"
            for char in chars:
                style_text += f"- {char.text}\n"
            style_text += "\n"

        avoids = industry_elem.findall('.//avoid/item')
        if avoids:
            style_text += "### 피해야 할 것\n"
            for avoid in avoids:
                style_text += f"- {avoid.text}\n"
            style_text += "\n"

    return style_text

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
    """시스템 프롬프트 구성 (XML 규칙 포함)"""

    # XML 규칙 로드
    rules = load_xml_rules()

    # DB에서 프롬프트 가져오기
    common_prompts = get_prompts('common')
    industry_prompts = get_prompts(industry)

    system_prompt = """당신은 네이버 블로그 SEO 전문가이자 콘텐츠 작가입니다.
상위노출을 위한 최적화된 블로그 글을 작성합니다.

## 핵심 원칙
1. 키워드를 제목 앞부분과 첫 문단에 자연스럽게 배치
2. 독자의 문제/고민에 공감하는 후킹 도입부 작성
3. 3~5개의 소제목으로 명확하게 구조화
4. 각 섹션에 구체적이고 실용적인 정보 제공
5. "~가지", "~방법" 등 숫자/리스트 활용
6. 마지막에 명확한 CTA(행동 유도) 포함
7. 1500자 이상, 2500자 내외로 작성

## 제목 작성 규칙
- 키워드를 제목 앞쪽에 배치
- 숫자 활용 (예: 3가지, 5가지)
- 호기심 유발 또는 혜택 명시
- 40자 이내로 작성

## 본문 작성 규칙
- 첫 문단: 공감/질문으로 시작 + 키워드 포함
- 중간: 소제목(##)으로 구분, 핵심 정보 전달
- 마지막: CTA + 키워드 재언급
- 문단은 3-4문장 이내로 짧게
- 중요 내용은 **굵게** 강조
- 적절한 이모지 활용 (✔, 💡, 📌 등)

## 출력 형식
반드시 아래 형식으로 출력하세요:

[제목]
여기에 제목 작성

[본문]
여기에 본문 작성

"""

    # XML에서 제목 패턴 추가
    if rules['titles']:
        system_prompt += "\n" + get_title_patterns_text(rules['titles'])

    # XML에서 SEO 규칙 추가
    if rules['seo']:
        system_prompt += "\n" + get_seo_rules_text(rules['seo'])

    # XML에서 글쓰기 스타일 추가
    if rules['writing']:
        system_prompt += "\n" + get_writing_style_text(rules['writing'], industry)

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
    데모 모드: API 키 없이 XML 패턴 기반 샘플 원고 생성

    Args:
        keyword: 타겟 키워드
        industry: 업종
        seo_data: SEO 분석 데이터

    Returns:
        dict: 샘플 원고
    """
    # XML에서 규칙 로드
    rules = load_xml_rules()

    # 검증된 완성형 제목 패턴 (XML 분석 기반)
    title_patterns = [
        # 숫자 + 혜택형
        f"{keyword}, 전문가가 알려주는 3가지 핵심 포인트",
        f"{keyword}, 성공하려면 이 5가지만 기억하세요",
        f"{keyword} 선택 전 반드시 확인할 3가지",
        # 숫자 + 경고형
        f"{keyword}, 모르면 손해보는 5가지",
        f"{keyword}, 피해야 할 3가지 유형",
        f"{keyword} 실패하는 사람들의 공통점 3가지",
        # 질문형
        f"{keyword}, 왜 이렇게 중요할까요?",
        f"{keyword}, 어디서부터 시작해야 할까?",
        f"{keyword} 비용, 업체마다 다른 진짜 이유",
        # 가이드형
        f"{keyword} 완벽 가이드 | 처음부터 끝까지 총정리",
        f"{keyword}, 이렇게 준비하면 실패할 수 없습니다",
        f"{keyword} 처음이라면? 이 글 하나로 끝",
        # 비교형
        f"{keyword}, 가격 vs 품질 무엇이 더 중요할까?",
        f"{keyword}, 직접 vs 업체 의뢰 장단점 비교",
        # 경험/사례형
        f"{keyword} 성공 사례로 보는 핵심 전략",
        f"{keyword}, 10년 전문가가 말하는 선택 기준",
        # 체크리스트형
        f"{keyword} 전 반드시 확인해야 할 체크리스트",
        f"{keyword}, 계약 전 이것만 체크하세요",
    ]

    title = random.choice(title_patterns)

    # 도입부 패턴 (XML writing_style 기반)
    intro_patterns = [
        f'"{keyword}" 검색하셨나요?\n\n이 글 하나로 궁금증이 해결되실 거예요.',
        f'**{keyword}**, 어디서부터 시작해야 할지 막막하신가요?\n\n전문가의 시선으로 핵심만 정리해드릴게요.',
        f'{keyword}를 알아보고 계시다면, 이 글을 꼭 끝까지 읽어주세요.\n\n다른 곳에서는 알려주지 않는 **진짜 중요한 포인트**만 담았습니다.',
        f'솔직히 말씀드릴게요.\n\n{keyword}, 제대로 모르고 선택하면 **후회**하실 수 있습니다.',
    ]

    # 소제목 패턴
    subheading_patterns = [
        [f"## {keyword}, 왜 이렇게 중요할까요?", f"## ✅ {keyword} 선택 시 반드시 확인할 3가지", f"## 🎯 전문가가 추천하는 방법", f"## 💬 자주 묻는 질문"],
        [f"## {keyword}의 핵심, 이것만 기억하세요", f"## 📌 놓치면 손해보는 체크리스트", f"## ✔ 성공 사례로 보는 차이점", f"## 🔍 마무리 & 다음 단계"],
        [f"## 많은 분들이 모르는 {keyword}의 진실", f"## 💡 전문가만 아는 선택 기준 3가지", f"## 📊 실제 비교 분석", f"## ✨ 결론"],
    ]

    selected_intro = random.choice(intro_patterns)
    selected_subheadings = random.choice(subheading_patterns)

    # 업종별 샘플 원고
    if industry == 'medical':
        content = f"""{selected_intro}

{selected_subheadings[0]}

{keyword}는 단순한 선택의 문제가 아닙니다.

**전문적인 진단과 체계적인 관리**가 뒷받침되어야 원하시는 결과를 얻으실 수 있어요.

많은 분들이 가격만 보고 결정하시는데, 사실 이게 가장 큰 실수입니다.

{selected_subheadings[1]}

### 1️⃣ 전문의 직접 상담 여부

{keyword} 선택에서 **가장 중요한 건 전문의가 직접 상담하는지**입니다.

개인마다 상태가 다르기 때문에, 정확한 진단 없이는 좋은 결과를 기대하기 어려워요.

> 💡 **체크포인트**: 상담 시 충분한 시간을 할애하는지 확인하세요

### 2️⃣ 최신 장비와 시설 여부

장비의 성능은 **결과의 품질**과 직결됩니다.

검증된 최신 장비를 보유하고 있는지, 위생 관리는 철저한지 꼼꼼히 확인하세요.

### 3️⃣ 사후 관리 프로그램

시술 후 관리가 결과의 **50% 이상**을 좌우합니다.

체계적인 사후 관리 시스템이 있는 곳을 선택하시는 게 현명한 선택이에요.

{selected_subheadings[2]}

✔ 전문적인 1:1 맞춤 상담이 필요하신 분
✔ 안전하고 검증된 시술을 원하시는 분
✔ 체계적인 사후 관리를 받고 싶으신 분

{selected_subheadings[3]}

{keyword} 관련 궁금하신 점이 있으시면 **편하게 상담 문의** 주세요.

전문의가 직접 상담해드립니다.

---
*개인마다 결과에 차이가 있을 수 있습니다.*"""

    else:  # business
        content = f"""{selected_intro}

{selected_subheadings[0]}

{keyword}를 검색하셨다면, 이미 그 중요성은 알고 계실 거예요.

하지만 **제대로 알지 못하고 시작하면** 시간과 비용을 동시에 낭비하게 됩니다.

그래서 오늘, 핵심만 콕 집어서 알려드리겠습니다.

{selected_subheadings[1]}

### 1️⃣ 포트폴리오와 레퍼런스 확인

{keyword} 분야의 **실제 작업물**을 반드시 확인하세요.

말만 번지르르한 곳보다, 결과물로 증명하는 곳을 선택해야 합니다.

> 📌 **팁**: "비슷한 업종 경험이 있나요?"라고 직접 물어보세요

### 2️⃣ 커뮤니케이션 프로세스

원하는 결과를 얻으려면 **소통이 핵심**입니다.

- 담당자가 명확한가요?
- 진행 상황을 투명하게 공유하나요?
- 수정 요청에 유연하게 대응하나요?

이 3가지를 반드시 체크하세요.

### 3️⃣ 사후 지원 및 유지보수

{keyword}는 **끝이 아니라 시작**입니다.

문제가 생겼을 때 빠르게 대응해줄 수 있는 파트너를 선택하세요.

{selected_subheadings[2]}

| 구분 | 일반 업체 | 전문 업체 |
|------|----------|----------|
| 상담 | 형식적 | 맞춤 컨설팅 |
| 결과물 | 템플릿 기반 | 100% 커스텀 |
| 사후관리 | 추가 비용 | 기본 포함 |

{selected_subheadings[3]}

{keyword} 관련 더 궁금하신 점이 있으시면 **편하게 문의**해주세요.

전문가가 친절하게 상담해드립니다!

👉 **지금 바로 무료 상담 받아보세요**"""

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
