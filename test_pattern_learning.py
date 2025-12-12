#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
패턴 학습 기능 테스트 스크립트

사용법:
    python test_pattern_learning.py
"""

from pidmini.pattern_learning import (
    text_to_pattern,
    learn_patterns,
    compile_patterns,
    validate_with_patterns,
    get_pattern_stats
)


def test_text_to_pattern():
    """텍스트 → 패턴 변환 테스트"""
    print("\n=== 텍스트 → 패턴 변환 테스트 ===")

    test_cases = [
        ("12-AB-1234", r"\d+-[A-Z]+-\d+"),
        ("P-100-XY-01", r"[A-Z]-\d+-[A-Z]+-\d+"),
        ("ABC-123-def", r"[A-Z]+-\d+-[a-z]+"),
        ("LINE-001", r"[A-Z]+-\d+"),
        ("EQ-P-01A", r"[A-Z]+-[A-Z]-\d+[A-Z]"),
        ("123 ABC 456", r"\d+\s+[A-Z]+\s+\d+"),
    ]

    for text, expected in test_cases:
        pattern = text_to_pattern(text)
        status = "✅" if pattern == expected else "❌"
        print(f"{status} '{text}' → '{pattern}' (예상: '{expected}')")


def test_learn_patterns():
    """패턴 학습 테스트"""
    print("\n=== 패턴 학습 테스트 ===")

    # LINE NO 샘플 데이터
    line_samples = [
        "12-AB-1234-C1",
        "12-AB-1235-C2",
        "12-AB-1236-C3",
        "12-CD-5678-D1",
        "12-CD-5679-D2",
        "15-EF-9999-A1",
        "L-100-P-01",
        "L-100-P-02",
        "ABC-123",
        "DEF-456",
    ]

    print(f"\n샘플 데이터 ({len(line_samples)}개):")
    for i, text in enumerate(line_samples[:5], 1):
        print(f"  {i}. {text}")
    print("  ...")

    # 패턴 학습
    patterns = learn_patterns(line_samples, top_n=100, min_frequency=2)

    print(f"\n학습된 패턴 ({len(patterns)}개):")
    for i, (pattern, freq) in enumerate(patterns, 1):
        print(f"  {i}. {pattern} (빈도: {freq})")

    # 통계
    stats = get_pattern_stats(line_samples, patterns, top_display=5)
    print(f"\n📊 통계:")
    print(f"  총 텍스트: {stats['total_texts']}")
    print(f"  고유 패턴: {stats['total_unique_patterns']}")
    print(f"  커버리지: {stats['coverage_count']}/{stats['total_texts']} ({stats['coverage_ratio']*100:.1f}%)")


def test_pattern_validation():
    """패턴 검증 테스트"""
    print("\n=== 패턴 검증 테스트 ===")

    # 학습된 패턴
    learned_patterns = [
        (r"\d+-[A-Z]+-\d+-[A-Z]\d+", 5),
        (r"[A-Z]-\d+-[A-Z]-\d+", 2),
    ]

    compiled = compile_patterns(learned_patterns)

    # 테스트 케이스
    test_cases = [
        ("12-AB-1234-C1", True),   # 패턴 1 매칭
        ("15-XY-9999-Z9", True),   # 패턴 1 매칭
        ("L-100-P-01", True),      # 패턴 2 매칭
        ("ABC-123", False),        # 매칭 안됨
        ("random text", False),    # 매칭 안됨
    ]

    for text, expected in test_cases:
        result = validate_with_patterns(text, compiled)
        status = "✅" if result == expected else "❌"
        match_str = "매칭" if result else "불일치"
        print(f"{status} '{text}' → {match_str} (예상: {'매칭' if expected else '불일치'})")


def test_real_world_scenario():
    """실제 시나리오 테스트"""
    print("\n=== 실제 시나리오 테스트 ===")

    # 프로젝트 A 스타일 LINE NO
    project_a_lines = [
        f"12-AB-{1000+i}-C{i%5}" for i in range(50)
    ] + [
        f"15-XY-{2000+i}-D{i%3}" for i in range(30)
    ]

    # 노이즈 데이터 (잘못 분류된 것들)
    noise_data = [
        "LINE NO",
        "Page 1",
        "Drawing Title",
        "Notes:",
        "See detail A",
    ]

    # 전체 데이터
    all_data = project_a_lines + noise_data

    print(f"\n총 데이터: {len(all_data)}개")
    print(f"  정상 LINE NO: {len(project_a_lines)}개")
    print(f"  노이즈: {len(noise_data)}개")

    # 패턴 학습
    patterns = learn_patterns(all_data, top_n=100, min_frequency=2)

    print(f"\n학습된 패턴: {len(patterns)}개")
    for i, (pattern, freq) in enumerate(patterns[:5], 1):
        print(f"  {i}. {pattern} (빈도: {freq})")

    # 검증
    compiled = compile_patterns(patterns)

    accepted = 0
    rejected = 0

    for text in all_data:
        if validate_with_patterns(text, compiled):
            accepted += 1
        else:
            rejected += 1

    print(f"\n검증 결과:")
    print(f"  승인: {accepted}/{len(all_data)} ({accepted/len(all_data)*100:.1f}%)")
    print(f"  거부: {rejected}/{len(all_data)} ({rejected/len(all_data)*100:.1f}%)")

    # 거부된 샘플
    rejected_samples = [
        text for text in all_data
        if not validate_with_patterns(text, compiled)
    ]

    print(f"\n거부된 샘플 (상위 {min(5, len(rejected_samples))}개):")
    for i, sample in enumerate(rejected_samples[:5], 1):
        print(f"  {i}. '{sample}'")


def main():
    """메인 테스트 실행"""
    print("=" * 60)
    print("패턴 학습 기능 단위 테스트")
    print("=" * 60)

    test_text_to_pattern()
    test_learn_patterns()
    test_pattern_validation()
    test_real_world_scenario()

    print("\n" + "=" * 60)
    print("테스트 완료!")
    print("=" * 60)


if __name__ == "__main__":
    main()
