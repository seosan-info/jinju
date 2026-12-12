#!/usr/bin/env python3
"""010 휴대폰번호 비노출 처리 (seosan-info 공개 저장소 대상).

치환 규칙
- JSON-LD `"telephone": "010-..."`  -> 속성 자체 제거
- JSON 데이터 `"tel"/"phone"/...: "010-..."` -> 빈 문자열 (템플릿이 이미 빈 값 처리)
- `<a href="tel:010...">010-...</a>` -> `매장 문의` (사이트에 이미 쓰는 문구)
- 문장 속 번호 -> 문맥에 맞는 문구/삭제
- 남은 번호 -> `매장 문의`
유선(041·063·061·1588 등)은 건드리지 않는다.
"""
import os, re, sys, json

APPLY = '--apply' in sys.argv

# 구분자 있는 표기(010-****-**** / 010.****.**** / 010 **** ****) 또는 11자리 연속 표기
PH = r'(?:01[016789][-. ·]\d{3,4}[-. ·]\d{4}|01[016789]\d{7,8})'
phone = re.compile(r'(?<![\d.])' + PH + r'(?!\d)')
exts = {'.html', '.htm', '.js', '.json', '.md', '.txt', '.xml', '.css', '.csv', '.yml', '.yaml'}

def transform(t):
    orig = t
    n = [0]
    def rep(m):
        n[0] += 1
        return m.group(0)

    # 1) JSON-LD telephone 속성 제거 (앞에 붙은 쉼표까지)
    t2 = re.sub(r',\s*"telephone"\s*:\s*"' + PH + r'"', '', t)
    if t2 != t: n[0] += 1
    t = t2
    t2 = re.sub(r'"telephone"\s*:\s*"' + PH + r'"\s*,\s*', '', t)
    if t2 != t: n[0] += 1
    t = t2

    # 2) JSON 데이터 필드 비우기
    t2 = re.sub(r'("(?:tel|phone|mobile|hp|cell|contact|telNo|phoneNumber)"\s*:\s*")' + PH + r'(")',
                lambda m: m.group(1) + m.group(2), t)
    if t2 != t: n[0] += 1
    t = t2

    # 3) tel: 링크 앵커 통째로 문구 교체
    t2 = re.sub(r'<a\s+href="tel:\+?[0-9\-]+"[^>]*>\s*' + PH + r'\s*</a>', '매장 문의', t)
    if t2 != t: n[0] += 1
    t = t2

    # 4) 문장 속 문맥별 처리
    rules = [
        (r'\s*·\s*전화\s*' + PH, ''),                    # "카카오맵 장소 123 · 전화 010-..."
        (r'문의\s*' + PH + r'\s*\.', '문의는 매장으로.'),   # "... 문의 010-****-****."
        (r'문의\s*' + PH, '문의는 매장으로'),                # "문의 010-..."
        (r'\(\s*' + PH + r'\s*\)', ''),                    # "매장(010-...)에"
        (r'\(\s*전화\s*' + PH + r'\s*\)', ''),              # "목록(전화 010-...)"
        (r'전화\s*' + PH, '전화 문의는 매장으로'),          # "전화 010-..."
        (PH + r'\s*(으로|로)\s*예약', '매장으로 예약'),     # "010-...으로 예약 문의"
    ]
    for pat, sub in rules:
        t2 = re.sub(pat, sub, t)
        if t2 != t: n[0] += 1
        t = t2

    # 5) 남은 번호
    t2 = phone.sub('매장 문의', t)
    if t2 != t: n[0] += 1
    return t2, (t2 != orig)

total_files = 0
changed = []
for root, dirs, files in os.walk('.'):
    if '/.git' in root or root.endswith('/.git'):
        continue
    for f in files:
        p = os.path.join(root, f)
        if os.path.splitext(f)[1].lower() not in exts:
            continue
        try:
            t = open(p, encoding='utf-8').read()
        except UnicodeDecodeError:
            continue
        new, ch = transform(t)
        if not ch:
            continue
        total_files += 1
        remaining = phone.findall(new)
        changed.append((p, len(phone.findall(t)), len(remaining)))
        if APPLY:
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(new)

print(('APPLIED ' if APPLY else 'DRY-RUN ') + f'files={total_files} occ_before={sum(c[1] for c in changed)} occ_after={sum(c[2] for c in changed)}')
for p, a, b in changed[:400]:
    print(f'  {p}\t{a}->{b}')
