"""
AI 이미지 생성 모듈
FLUX (nano-banana-pro) 모델을 사용한 이미지 생성
"""

from config import Config
import time
import re

# replicate와 anthropic은 API 키가 있을 때만 import (데모 모드 지원)
try:
    import replicate
    REPLICATE_AVAILABLE = True
except ImportError:
    REPLICATE_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

def generate_images(article_content, count=5, quality='Pro'):
    """
    글 내용 기반 이미지 생성

    Args:
        article_content: 블로그 글 내용
        count: 생성할 이미지 수
        quality: 품질 설정 (Pro/Standard)

    Returns:
        dict: 생성된 이미지 정보
    """
    result = {
        'success': False,
        'images': [],
        'error': None
    }

    try:
        if not Config.REPLICATE_API_KEY:
            # 데모 모드: 샘플 이미지 URL 반환
            return generate_demo_images(count)

        # 1. 글 내용에서 이미지 프롬프트 추출
        image_prompts = extract_image_prompts(article_content, count)

        if not image_prompts:
            result['error'] = '이미지 프롬프트를 생성할 수 없습니다.'
            return result

        # 2. 각 프롬프트로 이미지 생성
        for i, prompt in enumerate(image_prompts):
            try:
                image_url = generate_single_image(prompt, quality)
                if image_url:
                    result['images'].append({
                        'index': i + 1,
                        'prompt': prompt,
                        'url': image_url
                    })

                # API 제한 방지를 위한 딜레이
                time.sleep(1)

            except Exception as e:
                print(f"Image {i+1} generation failed: {e}")
                continue

        result['success'] = len(result['images']) > 0

    except Exception as e:
        result['error'] = f'이미지 생성 오류: {str(e)}'

    return result

def extract_image_prompts(article_content, count=5):
    """
    글 내용에서 이미지 프롬프트 추출

    Claude를 사용하여 글의 주요 포인트를 이미지 프롬프트로 변환
    """
    try:
        if not Config.ANTHROPIC_API_KEY:
            # API 키 없으면 기본 프롬프트 생성
            return generate_default_prompts(article_content, count)

        client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

        prompt = f"""다음 블로그 글을 읽고, 글의 내용에 맞는 이미지 {count}장을 생성하기 위한 영어 프롬프트를 작성해주세요.

## 블로그 글
{article_content[:2000]}

## 요구사항
1. 각 프롬프트는 영어로 작성
2. 블로그 글의 주요 섹션/포인트를 시각화
3. 전문적이고 깔끔한 이미지 스타일
4. 한국 의료/비즈니스 환경에 적합한 이미지

## 출력 형식
각 프롬프트를 줄바꿈으로 구분하여 출력하세요.
번호나 설명 없이 프롬프트만 출력하세요.

예시:
Professional dermatology clinic interior, modern and clean design, soft lighting
Close-up of healthy skin texture, beauty concept, high quality photography
"""

        message = client.messages.create(
            model=Config.CLAUDE_MODEL,
            max_tokens=1000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response = message.content[0].text
        prompts = [p.strip() for p in response.strip().split('\n') if p.strip()]

        return prompts[:count]

    except Exception as e:
        print(f"Prompt extraction error: {e}")
        return generate_default_prompts(article_content, count)

def generate_default_prompts(article_content, count):
    """기본 이미지 프롬프트 생성"""
    # 글에서 키워드 추출
    keywords = re.findall(r'[가-힣]{2,4}', article_content)
    keyword_set = list(set(keywords))[:5]

    base_prompts = [
        "Professional business meeting, modern office interior, soft natural lighting, high quality photography",
        "Clean and modern workspace, minimalist design, bright atmosphere",
        "Professional consultation scene, friendly atmosphere, Korean business setting",
        "Modern clinic or office reception area, welcoming environment",
        "Professional service concept, trust and expertise visualization"
    ]

    return base_prompts[:count]

def generate_single_image(prompt, quality='Pro'):
    """
    단일 이미지 생성

    Args:
        prompt: 이미지 프롬프트
        quality: 품질 설정

    Returns:
        str: 생성된 이미지 URL
    """
    try:
        # Replicate API 클라이언트 설정
        client = replicate.Client(api_token=Config.REPLICATE_API_KEY)

        # FLUX 모델 사용 (nano-banana-pro)
        output = client.run(
            "google/nano-banana-pro",
            input={
                "prompt": prompt,
                "aspect_ratio": Config.DEFAULT_ASPECT_RATIO,
                "resolution": "2K" if quality == 'Pro' else "1K",
            }
        )

        # output은 보통 이미지 URL 리스트
        if isinstance(output, list) and len(output) > 0:
            return output[0]
        elif isinstance(output, str):
            return output

        return None

    except Exception as e:
        print(f"Single image generation error: {e}")
        return None

def generate_image_with_reference(prompt, reference_image_path, quality='Pro'):
    """
    참조 이미지를 사용한 이미지 생성

    Args:
        prompt: 이미지 프롬프트
        reference_image_path: 참조 이미지 경로
        quality: 품질 설정

    Returns:
        str: 생성된 이미지 URL
    """
    try:
        client = replicate.Client(api_token=Config.REPLICATE_API_KEY)

        with open(reference_image_path, 'rb') as f:
            output = client.run(
                "google/nano-banana-pro",
                input={
                    "prompt": prompt,
                    "image_input": f,
                    "aspect_ratio": Config.DEFAULT_ASPECT_RATIO,
                    "resolution": "2K" if quality == 'Pro' else "1K",
                }
            )

        if isinstance(output, list) and len(output) > 0:
            return output[0]
        elif isinstance(output, str):
            return output

        return None

    except Exception as e:
        print(f"Reference image generation error: {e}")
        return None

def generate_demo_images(count=5):
    """
    데모 모드: 샘플 이미지 URL 반환

    Args:
        count: 생성할 이미지 수

    Returns:
        dict: 샘플 이미지 정보
    """
    # Unsplash 무료 이미지 사용 (데모용)
    demo_images = [
        {
            'index': 1,
            'prompt': 'Professional clinic interior, modern design',
            'url': 'https://images.unsplash.com/photo-1629909613654-28e377c37b09?w=800'
        },
        {
            'index': 2,
            'prompt': 'Medical consultation, doctor and patient',
            'url': 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800'
        },
        {
            'index': 3,
            'prompt': 'Clean skincare products, beauty concept',
            'url': 'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=800'
        },
        {
            'index': 4,
            'prompt': 'Modern office workspace, professional',
            'url': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800'
        },
        {
            'index': 5,
            'prompt': 'Business meeting, teamwork concept',
            'url': 'https://images.unsplash.com/photo-1552664730-d307ca884978?w=800'
        },
        {
            'index': 6,
            'prompt': 'Healthcare technology, medical innovation',
            'url': 'https://images.unsplash.com/photo-1576091160550-2173dba999ef?w=800'
        },
        {
            'index': 7,
            'prompt': 'Wellness and self-care concept',
            'url': 'https://images.unsplash.com/photo-1544161515-4ab6ce6db874?w=800'
        }
    ]

    return {
        'success': True,
        'images': demo_images[:count],
        'demo_mode': True
    }


if __name__ == '__main__':
    # 테스트 (API 키 없어도 데모 모드로 동작)
    test_content = """
    부평 피부과에서 피부 관리를 받아보세요.
    전문의가 직접 상담하고 맞춤 시술을 제공합니다.
    깨끗하고 현대적인 시설에서 편안하게 치료받으실 수 있습니다.
    """
    result = generate_images(test_content, count=2)
    print(result)
