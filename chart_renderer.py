# -*- coding: utf-8 -*-
"""
클라우드 세션(디바이스 브리지 없이 실행될 때)이 완성된 PNG를 base64로 직접
옮기다가 반복적으로 손상되던 문제를 피하기 위한 모듈.

기존 방식: 클라우드에서 PNG를 다 그린 뒤, 그 이미지를 base64로 인코딩해서
Google Drive에 업로드했다. 그런데 업로드 직전 로컬 검증은 통과해도 실제
드라이브에 올라간 파일이 매번 몇십 바이트씩 다르게 손상되는 문제가
반복됐다 — base64처럼 무작위에 가까운 긴 문자열을 도구 호출 파라미터로
그대로 옮기는 과정 자체가 손상 위험을 안고 있는 것으로 판단했다.

새 방식: 클라우드 세션은 완성된 이미지 대신, 숫자·라벨만 담긴 아주 작은
"차트 명세" JSON 파일을 만들어 원고의 Images 폴더(Google Drive)에 올린다.
JSON은 짧고 일반 텍스트라 같은 손상 위험이 사실상 없다. 그 다음 이 PC의
step13_process_all_ready.py / step14_scheduled_run.py가 READY 폴더를
처리할 때, 이 모듈로 그 JSON 명세를 읽어 실제 PNG를 이 PC에서 직접
matplotlib으로 그린다. 그 뒤는 기존 이미지 업로드 로직이 그대로 처리한다.

차트 명세(JSON) 스키마:
{
  "chart_type": "bar" | "line" | "card",     # 필수 ("card"는 대표 이미지용, render_card 참고)
  "title": "...",                             # 필수
  "subtitle": "...",                          # 선택
  "categories": ["...", "..."],               # 필수, x축 라벨
  "series": [                                 # 필수, 1개 이상
    {"label": "...", "values": [..], "color": "#0B3D62"}   # color는 선택
  ],
  "value_format": "{:.1f}%",                  # 선택, 데이터 라벨 서식(파이썬
                                               # format 문자열). 기본 "{:,.0f}"
  "source_text": "출처: 국세청, 2026-09-16 기준",   # 선택, 하단 캡션
  "size": [1200, 675],                         # 선택, 기본 [1200, 675]
  "show_max_gap": false                        # 선택, 기본 false (아래 참고)
}

"show_max_gap" (2026-09-20 신설, 2026-09-20 재설계, bar + 단일 series에서만 동작):
막대 간 차이(격차)를 강조하고 싶을 때 true로 설정한다.
- 1차 시도(폐기): 막대 꼭대기를 사선(대각선) 점선으로 이어서 격차를 표시했는데,
  막대 높이 차가 크지 않으면 이 사선이 막대 위 수치 라벨을 그대로 가로질러
  겹쳐 보이는 문제가 있었다("한미 기준금리 비교" 차트에서 실제 발견).
- 2차 시도(폐기): 가장 높은 막대 값에서 수평 점선을 전체 폭으로 긋고, 나머지
  막대 옆에 "차이 값" 라벨을 데이터 좌표 기준으로 붙이는 방식으로 바꿨지만,
  막대그래프는 보통 0부터 시작하므로 격차가 작을 때는 그 라벨이 여전히 옆
  막대의 수치 라벨과 시각적으로 가까워 보이는 문제가 남아 있었다.
- 현재 방식(사용자가 첨부한 참고 이미지의 구도를 반영): 막대와 막대 "사이의
  빈 공간"에 차이를 표시한다. 인접한 두 막대마다, 각 막대 꼭대기에서 그
  사이 빈 공간 쪽으로 짧은 수평 점선을 긋고, 그 두 점선이 만나는 위치(두
  막대 사이 가로 중간, 두 막대 높이의 세로 중간)에 동근 테두리 라벨("차이
  N")을 배치한다. 라벨이 막대와 막대 사이의 빈 공간에 놓이기 때문에, 어느
  막대의 수치 라벨과도 겹치지 않는다(격차 크기와 무관). 막대가 3개 이상이면
  인접한 막대 쌍마다(가장 높은 막대 기준이 아니라) 각각 표시한다. 색상은
  10번 팔레트의 골드(#C9A227)를 유지해 이 블로그의 톤을 그대로 따른다 —
  참고 이미지의 손그림풍 캐릭터·파스텔 색감은 이 블로그의 기존 스타일(정돈된
  데이터 차트, matplotlib)과 맞지 않아 가져오지 않았고, "막대 사이 빈 공간에
  격차를 배치한다"는 구도만 반영했다.
- 2026-09-20 추가 보완: 라벨 박스와 두 점선의 연결 관계가 점선만으로는
  약해 보인다는 피드백을 반영해, 박스 중심에서 위/아래 각 점선 높이까지
  화살표(점선 화살표)를 추가했다. 박스가 "이 구간(두 점선 사이)의 차이를
  가리킨다"는 것이 더 명확해진다.
- 2026-09-20 추가 보완(세로축 절단): 막대 값들이 서로 가까우면(예: 3.00%,
  3.75%, 4.00%) 0부터 시작하는 막대그래프에서는 "차이" 박스로 숫자를
  표시해도 막대 높이 자체의 시각적 차이가 잘 안 느껴진다는 피드백을
  반영했다. 이제 show_max_gap이 true면 세로축을 0이 아닌, 최솟값보다
  약간 아래인 지점부터 시작하도록 잘라서 막대 간 높이 차이를 시각적으로
  확대한다. 독자를 오도하지 않도록 출처 캡션에 "세로축은 0이 아닌
  지점부터 표시했다"는 안내 문구를 자동으로 덧붙인다(처음에는 막대
  아래에 절단 표시용 사선도 그렸는데, 이 차트는 세로축 자체가 화면에
  그려지지 않는 구조라 그 사선이 가로축이 끊긴 것으로 오해될 수 있다는
  지적을 받아 제거하고 캡션 문구만 남겼다).
- 2026-09-20 추가 보완(막대 색상 구분): show_max_gap이 true이고 series에
  color를 직접 지정하지 않았으면, 모든 막대를 한 색으로 칠하지 않고
  카테고리마다 팔레트 색을 순서대로 다르게 입힌다. 값 차이를 부각하는
  것과는 별개로, 애초에 서로 다른 대상(예: 국가·집단)을 비교하는 차트라면
  막대 색 자체로도 "이것들은 서로 다른 데이터"라는 게 드러나야 한다는
  피드백을 반영했다.
- 2026-09-27 수정(화살표 가시성): 기존에는 박스 중심에서 각 틱 쪽으로
  화살표를 그렸는데, 박스가 불투명해서 갭이 작을 때는 박스 자체가 갭
  대부분을 차지해 화살표가 박스 뒤에 완전히 숨어 "차이는 있는데 화살표가
  없는" 그림이 됐다(테스트 렌더링에서 재현 확인). 이제 박스의 실제
  렌더링 크기를 재서(get_bbox_patch().get_window_extent()), 박스
  가장자리에서 각 틱까지 화살표를 그린다 — 갭 크기와 무관하게 화살표가
  항상 보인다. 박스가 틱을 덮을 정도로 갭이 극단적으로 작으면 해당 방향
  화살표는 생략한다.
- 2026-10-07 교체(계단 연결선): 사용자가 첨부한 참고 차트의 "차이 표현
  방식"을 따른다. 골드 차이 박스 대신, 인접한 막대 꼭대기끼리 수평 점선 →
  막대 사이 가운데의 양방향 화살표 수직 점선 → 수평 점선으로 계단처럼 잇고,
  수직선 가운데에 "↑ +차이" 라벨을 얹는다. 연결선 색은 오른쪽 막대 색.
"""

import json
import os

# 10번 운영지침의 색상 팔레트: 딥네이비/딥그린을 메인으로, 골드는 포인트만.
PALETTE = ["#0B3D62", "#0F6B4C", "#C9A227", "#6E7A8A", "#8C5E2A"]
# show_max_gap에서 카테고리별로 막대 색을 다르게 줄 때 쓰는 팔레트. 골드
# (#C9A227)는 "차이" 표시(박스·화살표)에서만 쓰는 강조색으로 예약해두고,
# 막대 색으로는 쓰지 않는다 — 골드 막대가 나오면 그 막대 옆의 골드색
# 차이 박스와 색이 겹쳐서 "이 골드가 막대 색인지 차이 표시인지" 헷갈릴 수
# 있다(2026-09-20).
GAP_BAR_CYCLE_PALETTE = [c for c in PALETTE if c != "#C9A227"]
BG_COLOR = "#F7F5F0"
TITLE_COLOR = "#1A1A1A"

# 모바일 가독성 기준(2026-10-18): 네이버 모바일에서 1200px 차트는 약 0.78배로 보인다.
REF_W = 1200
DEFAULT_SIZE = [1600, 1200]
FS_TITLE, FS_SUBTITLE, FS_VALUE, FS_TICK = 26, 15, 19, 16
FS_LEGEND, FS_GAP, FS_SOURCE, FS_NOTE = 15, 14, 11, 11   # FS_GAP 17→14: 값 라벨(19 굵은 글씨)보다 한 단계 낮춤 (2026-10-21)
LABEL_PAD_RATIO = 0.16   # 값 라벨이 들어갈 y축 여유 비율


def _darken(color, factor=0.62):
    """밝은 막대색(골드 등)을 글씨용 어두운 톤으로. 골드 명암비 2.2:1 → 약 5:1."""
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(color)
    return (r * factor, g * factor, b * factor)


def _fit_text(fig, t, max_frac=0.90, min_size=9):
    """텍스트가 그림 폭의 max_frac를 넘으면 min_size까지 줄인다.
    min_size에서도 넘치면 줄바꿈으로 2줄까지 접는다 (2026-10-19)."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    max_px = fig.get_figwidth() * fig.dpi * max_frac
    while t.get_fontsize() > min_size and t.get_window_extent(renderer).width > max_px:
        t.set_fontsize(t.get_fontsize() - 0.5)
        fig.canvas.draw()
    # min_size까지 줄였는데도 넘치면 줄바꿈 시도
    if t.get_window_extent(renderer).width > max_px and "\n" not in t.get_text():
        text = t.get_text()
        # " — " 또는 " · " 기준으로 2줄로 나누기
        for sep in [" — ", " · ", " "]:
            if sep in text:
                parts = text.split(sep, 1)
                # 앞부분이 전체의 40~70% 지점에서 나누기
                if len(parts[0]) > len(text) * 0.3:
                    t.set_text(parts[0] + sep.strip() + "\n" + parts[1])
                    fig.canvas.draw()
                    break
        # 2줄로도 넘치면 폰트 더 줄이기 (최소 14pt for title)
        while t.get_window_extent(renderer).width > max_px and t.get_fontsize() > 14:
            t.set_fontsize(t.get_fontsize() - 0.5)
            fig.canvas.draw()


def _label_bars(ax, rects, values, colors, value_fmt):
    """양수는 막대 위, 음수는 막대 아래에 값 라벨을 단다."""
    import matplotlib.patheffects as pe
    out = []
    for rect, v, c in zip(rects, values, colors):
        neg = v < 0
        t = ax.annotate(
            value_fmt.format(v),
            (rect.get_x() + rect.get_width() / 2, v),
            textcoords="offset points", xytext=(0, -5 if neg else 5),
            ha="center", va="top" if neg else "bottom",
            fontsize=FS_VALUE, fontweight="bold", color=_darken(c),
            path_effects=[pe.withStroke(linewidth=3, foreground=BG_COLOR)],
            zorder=5, annotation_clip=False)
        out.append((t, neg))
    return out


def _declutter_labels(fig, labels, pad_pt=3):
    """겹친 값 라벨을 분리한다.
    - 세로 겹침: 바깥쪽(양수=위, 음수=아래)으로 밀기
    - 가로 겹침 (그룹 막대): 세로 엇갈림으로 분리 (2026-10-19)
    - 바운딩 박스에 여백을 두어 시각적으로 너무 가까운 경우도 분리 (2026-10-19)
    """
    renderer = fig.canvas.get_renderer()

    def _step():
        for i in range(len(labels)):
            for j in range(i + 1, len(labels)):
                (ti, ni), (tj, _nj) = labels[i], labels[j]
                bi = ti.get_window_extent(renderer)
                bj = tj.get_window_extent(renderer)
                if not bi.overlaps(bj):
                    continue
                # 겹침 방향 판단: 세로 겹침이 크면 세로로, 가로 겹침이 크면 세로 엇갈림으로
                overlap_x = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
                overlap_y = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
                # 이동할 라벨과 이동량 결정
                if overlap_x > overlap_y:
                    # 가로 겹침이 더 큼 (그룹 막대): 낮은 쪽 라벨을 더 위로 올려 엇갈리게 배치
                    if bi.y0 < bj.y0:
                        m, mb, ob = ti, bi, bj
                    else:
                        m, mb, ob = tj, bj, bi
                    dy_px = ob.y1 - mb.y0 + pad_pt * fig.dpi / 72
                    dy_pt = dy_px * 72 / fig.dpi
                    dx_pt = 0
                elif ni:
                    m, mb, ob = (ti, bi, bj) if bi.y0 < bj.y0 else (tj, bj, bi)
                    dy_px = -(mb.y1 - ob.y0)
                    dy_pt = dy_px * 72 / fig.dpi - pad_pt
                    dx_pt = 0
                else:
                    m, mb, ob = (ti, bi, bj) if bi.y0 > bj.y0 else (tj, bj, bi)
                    dy_px = ob.y1 - mb.y0
                    dy_pt = dy_px * 72 / fig.dpi + pad_pt
                    dx_pt = 0
                # 경계 검사: 이동 후 라벨이 그림 안에 남아있는지 확인 (2026-10-19)
                x, y = m.xyann
                new_x, new_y = x + dx_pt, y + dy_pt
                # 임시로 이동해서 경계 확인
                old_xyann = m.xyann
                m.xyann = (new_x, new_y)
                fig.canvas.draw()
                new_extent = m.get_window_extent(renderer)
                fig_w_px = fig.get_figwidth() * fig.dpi
                fig_h_px = fig.get_figheight() * fig.dpi
                # 그림 경계를 벗어나면 이동 취소
                if (new_extent.x0 < 0 or new_extent.x1 > fig_w_px or
                    new_extent.y0 < 0 or new_extent.y1 > fig_h_px):
                    m.xyann = old_xyann
                    fig.canvas.draw()
                    # 경계를 벗어나면 해당 쌍은 건너뛰고 다음 쌍으로
                    continue
                return True
        return False

    for _ in range(30):
        fig.canvas.draw()
        if not _step():
            break

def _resolve_gap_label_overlaps(fig, ax, gap_items, value_texts):
    """차이 라벨(↑ +N)이 양옆 막대 값 라벨과 겹치면 해소한다.
    gap_items: [(text, 왼쪽 막대 인덱스, 수직 연결선 x, 왼쪽 막대 오른쪽 x, 오른쪽 막대 왼쪽 x, v_lo), ...]
    value_texts: 막대 값 라벨 Text 리스트 (막대 순서)
    1) 두 값 라벨 사이 빈 구간에 맞춰 줄바꿈·폰트 축소 후 가로 중심을 맞춘다.
    2) 빈 구간이 10px 이하이거나 맞춰도 겹치면 막대 사이 빈 열에서 v_lo 6pt 아래로 내린다
       (열보다 넓으면 폰트 축소, 최소 11pt). 거기서도 값 라벨과 겹칠 때만 값 라벨 위로 올린다.
    라벨당 반복은 최대 12회."""
    margin = 3
    min_gap_px = 10
    min_font = 11

    def _ext(t):
        patch = t.get_bbox_patch()
        return (patch if patch is not None else t).get_window_extent(renderer)

    def _near(a, b):
        return (a.x0 < b.x1 + margin and b.x0 < a.x1 + margin and
                a.y0 < b.y1 + margin and b.y0 < a.y1 + margin)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for t, i, xv, x1, x2, v_lo in gap_items:
        if i + 1 >= len(value_texts):
            continue
        vl, vr = value_texts[i], value_texts[i + 1]
        for _ in range(12):
            bt, bl, br = _ext(t), _ext(vl), _ext(vr)
            if not (_near(bt, bl) or _near(bt, br)):
                break
            gap_x0, gap_x1 = bl.x1 + margin, br.x0 - margin
            gap_w = gap_x1 - gap_x0
            fallback = gap_w <= min_gap_px
            if not fallback:
                if bt.width > gap_w:
                    if " " in t.get_text() and "\n" not in t.get_text():
                        t.set_text(t.get_text().replace(" ", "\n", 1))
                    elif t.get_fontsize() > min_font:
                        t.set_fontsize(max(min_font, t.get_fontsize() - 0.5))
                    else:
                        fallback = True
                else:
                    # 가로 중심을 빈 구간 중심에 맞춘다 (x만 이동, y·transform 유지)
                    dx = (gap_x0 + gap_x1) / 2 - (bt.x0 + bt.x1) / 2
                    if abs(dx) < 0.5:
                        fallback = True    # 이미 중심인데 겹침 → 세로 이동 필요
                    else:
                        px = ax.transData.transform((t.get_position()[0], 0))[0]
                        t.set_x(ax.transData.inverted().transform((px + dx, 0))[0])
            if fallback:
                t.set_transform(ax.transData)
                t.set_va("top")
                inv = ax.transData.inverted()
                xpx = ax.transData.transform((xv, 0))[0]
                # 2026-10-21: 1순위 = 막대 사이 빈 열 아래, 수직선 아래 끝(v_lo) 6pt 아래.
                # 라벨이 빈 열(x1~x2)보다 넓으면 0.5pt씩 줄여 열 안에 넣는다(최소 min_font).
                t.set_fontsize(FS_GAP)
                col_px = ax.transData.transform((x2, 0))[0] - ax.transData.transform((x1, 0))[0]
                lo_px = ax.transData.transform((xv, v_lo))[1]
                while _ext(t).width > col_px and t.get_fontsize() > min_font:
                    t.set_fontsize(max(min_font, t.get_fontsize() - 0.5))
                    fig.canvas.draw()
                while True:
                    t.set_position((xv, v_lo))
                    fig.canvas.draw()
                    dy = (lo_px - 6 * fig.dpi / 72) - _ext(t).y1
                    t.set_position((xv, inv.transform((xpx, lo_px + dy))[1]))
                    fig.canvas.draw()
                    bt = _ext(t)
                    if not (_near(bt, _ext(vl)) or _near(bt, _ext(vr))):
                        break
                    if t.get_fontsize() <= min_font:
                        break
                    t.set_fontsize(max(min_font, t.get_fontsize() - 0.5))
                bt = _ext(t)
                if not (_near(bt, _ext(vl)) or _near(bt, _ext(vr))):
                    break
                # 최후 수단: 기존 위쪽 배치 (값 라벨 위)
                t.set_va("center")
                fig.canvas.draw()
                bt = _ext(t)
                top = max(bl.y1, br.y1) + margin
                t.set_position((xv, inv.transform((xpx, top + bt.height / 2))[1]))
                fig.canvas.draw()
                break
            fig.canvas.draw()


_FONT_REGISTERED = False


def _register_korean_font():
    """Windows 기본 폰트(맑은 고딕)를 matplotlib에 등록한다. 없으면 나눔고딕을 시도한다."""
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return
    import matplotlib
    import matplotlib.font_manager as fm

    candidates = [
        r"C:\Windows\Fonts\malgun.ttf",
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\NanumGothic.ttf",
        # Linux VM (hatch): 발행 차트와 같은 Noto Sans CJK를 우선한다 (2026-10-21)
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    ]
    # (참고: 이 목록에 없는 경로에 한글 폰트가 있다면 여기에 추가하면 된다.
    # 없으면 matplotlib 기본 폰트로 그려져 한글이 네모(tofu)로 나올 수 있다.)
    family_name = None
    for path in candidates:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            if family_name is None:
                family_name = fm.FontProperties(fname=path).get_name()
    if family_name:
        matplotlib.rcParams["font.family"] = family_name
    _FONT_REGISTERED = True


def render_card(spec, out_path):
    """대표 이미지용 "큰 숫자 카드"를 그린다 (chart_type == "card", 2026-10-26 신설).

    명세: {"chart_type":"card", "tag":"연말정산"(선택), "big_number":"-144만원"(필수),
           "line":"2월 월급에서 한 번에 빠진다"(필수), "sub":"보조 문구"(선택),
           "size":[1080,1080](선택), "new_angle":"대표 이미지 카드"(선택, 검사 대상 아님)}

    v3 디자인 (2026-11-07 사용자 승인·적용, 첫 적용 2026-11-08 작성분부터):
    딥네이비 단색 그라데이션 고정 배경 + 상단 골드 카테고리 칩 + 골드 가는 선 +
    가장자리 골드 이중 테두리 + 하단 블로그명 칩. 핵심 숫자·문구는 세로 중앙
    56% 띠(y 0.22~0.78) 안에 두고, 칩·테두리 등 장식은 띠 밖·가장자리에 둔다.
    되돌리기: 백업 chart_renderer_백업_20261107.py (md5 595b029744e0c88e15610968bee2d36e)의
    render_card로 교체하면 v2(웜 페이퍼) 디자인으로 복원된다.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import FancyBboxPatch, Rectangle

    _register_korean_font()
    plt.rcParams["axes.unicode_minus"] = False

    big = str(spec["big_number"])
    line = str(spec["line"])
    tag = str(spec.get("tag", ""))
    sub = str(spec.get("sub", ""))
    size_px = spec.get("size", [1080, 1080])
    fig_w = 8.0
    fig_h = fig_w * size_px[1] / size_px[0]
    dpi = size_px[0] / fig_w
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=dpi)
    fig.patch.set_facecolor("#082C4A")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    GOLD = "#C9A227"
    GOLD_LIGHT = "#E8C55C"
    CREAM = "#F0ECE0"
    BLOG_NAME = "2030 직장인 재테크 실전노트"

    def _hex_rgb(h):
        return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

    # 배경: 딥네이비 세로 그라데이션 (위 #0D426B → 아래 #082C4A)
    top = np.array(_hex_rgb("#0D426B"))
    bot = np.array(_hex_rgb("#082C4A"))
    grad = np.linspace(0, 1, 256).reshape(-1, 1, 1)
    img_arr = (top[None, None, :] * (1 - grad) + bot[None, None, :] * grad)
    img_arr = np.repeat(img_arr, 2, axis=1)
    ax.imshow(img_arr, extent=[0, 1, 0, 1], aspect="auto", zorder=0,
              interpolation="bilinear")

    # 가장자리 골드 이중 테두리 (장식, 띠 밖)
    ax.add_patch(Rectangle((0.024, 0.024), 0.952, 0.952, fill=False,
                           edgecolor=GOLD, lw=2.2, zorder=3))
    ax.add_patch(Rectangle((0.037, 0.037), 0.926, 0.926, fill=False,
                           edgecolor=GOLD, lw=0.8, alpha=0.45, zorder=3))

    def _chip(text, y, fs, face, edge, tcolor, lw=0.0, alpha=1.0):
        t = ax.text(0.5, y, text, ha="center", va="center", fontsize=fs,
                    fontweight="bold", color=tcolor, zorder=6)
        fig.canvas.draw()
        bb = t.get_window_extent(fig.canvas.get_renderer())
        fw = fig.get_figwidth() * fig.dpi
        fh = fig.get_figheight() * fig.dpi
        w_frac = bb.width / fw + 0.055
        h_frac = bb.height / fh + 0.020
        ax.add_patch(FancyBboxPatch(
            (0.5 - w_frac / 2, y - h_frac / 2), w_frac, h_frac,
            boxstyle="round,pad=0,rounding_size=0.028",
            facecolor=face, edgecolor=edge, lw=lw, alpha=alpha, zorder=5,
            transform=ax.transAxes, mutation_aspect=fig_w / fig_h))
        return t

    # 상단 카테고리 칩 (띠 밖) + 아래 짧은 골드 선
    if tag:
        _chip(tag, 0.868, 22, GOLD, GOLD, "#0A263E")
        ax.add_patch(Rectangle((0.435, 0.791), 0.130, 0.006,
                               color=GOLD_LIGHT, lw=0, zorder=4))

    # 핵심 숫자 (중앙 56% 띠 안)
    big_t = ax.text(0.5, 0.537, big, ha="center", va="center", fontsize=120,
                    fontweight="bold", color="white", zorder=6)
    _fit_text(fig, big_t, max_frac=0.85, min_size=40)
    # 숫자 아래 골드 구분선
    ax.add_patch(Rectangle((0.361, 0.400), 0.278, 0.0075,
                           color=GOLD, lw=0, zorder=4))
    # 한 줄 문구
    line_t = ax.text(0.5, 0.330, line, ha="center", va="center", fontsize=30,
                     fontweight="bold", color=CREAM, zorder=6)
    _fit_text(fig, line_t, max_frac=0.85, min_size=14)
    if sub:
        sub_t = ax.text(0.5, 0.245, sub, ha="center", va="center", fontsize=16,
                        color="#D8D3C3", zorder=6)
        _fit_text(fig, sub_t, max_frac=0.85, min_size=10)

    # 하단 블로그명 칩 (띠 밖, 투명 바탕 + 흰 테두리)
    _chip(BLOG_NAME, 0.132, 17, "none", "white", "white", lw=1.4, alpha=0.9)

    fig.savefig(out_path, facecolor="#082C4A")
    plt.close(fig)


def render_chart(spec, out_path):
    """차트 명세(dict)를 받아 out_path에 PNG로 저장한다."""
    if spec.get("chart_type") == "card":      # 대표 이미지 카드(2026-10-26)
        return render_card(spec, out_path)
    if spec.get("chart_type") == "calc":      # 계산 예시 카드(2026-11-07 설계안)
        return render_calc(spec, out_path)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    _register_korean_font()
    plt.rcParams["axes.unicode_minus"] = False

    chart_type = spec.get("chart_type", "bar")
    title = spec.get("title", "")
    subtitle = spec.get("subtitle", "")
    categories = spec["categories"]
    series_list = spec["series"]
    # value_format이 없으면 값에서 소수점 자릿수 자동 감지 (2026-10-19)
    if "value_format" in spec:
        value_fmt = spec["value_format"]
    else:
        all_vals = [v for s in series_list for v in s["values"]]
        max_decimals = 0
        for v in all_vals:
            if isinstance(v, float) and v != int(v):
                # 소수점 자릿수 계산 (부동소수점 오차 고려)
                s = f"{v:.10f}".rstrip('0')
                if '.' in s:
                    decimals = len(s.split('.')[1])
                    max_decimals = max(max_decimals, min(decimals, 2))
        if max_decimals > 0:
            value_fmt = "{:,.%df}" % max_decimals
        else:
            value_fmt = "{:,.0f}"
    source_text = spec.get("source_text", "")
    size_px = spec.get("size", DEFAULT_SIZE)
    fig_w = REF_W / 150                       # 8.0in 고정: size가 바뀌어도 글자 상대 크기 동일
    fig_h = fig_w * size_px[1] / size_px[0]
    dpi = size_px[0] / fig_w                  # size는 해상도·비율만 결정
    H = REF_W * size_px[1] / size_px[0]       # 1200px 기준 높이(레이아웃 계산용)
    def y_top(px): return 1 - px / H
    def y_bot(px): return px / H
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=dpi)
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    n_series = len(series_list)
    n_cat = len(categories)
    all_labels = []
    gap_label_items = []   # show_max_gap 차이 라벨: (Text, 왼쪽 막대 인덱스, 수직선 x)
    axis_truncated_note = None  # show_max_gap + 세로축 절단 시 안내 문구가 채워진다

    if chart_type == "line":
        x = list(range(n_cat))
        for i, s in enumerate(series_list):
            color = s.get("color") or PALETTE[i % len(PALETTE)]
            values = s["values"]
            ax.plot(x, values, color=color, marker="o", linewidth=2.5,
                    markersize=6, label=s.get("label", ""))
            last_val = values[-1]
            ax.annotate(
                value_fmt.format(last_val),
                (x[-1], last_val),
                textcoords="offset points", xytext=(10, 0),
                fontsize=FS_VALUE, fontweight="bold", color=color, va="center",
            )
        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=FS_TICK)
        ax.margins(x=0.08)
    else:  # bar (기본)
        x = np.arange(n_cat)
        width = 0.8 / max(n_series, 1)
        # 격차 라벨(둥근 테두리)이 막대와 막대 사이 빈 공간에 들어갈 자리가
        # 필요하므로, 그 자리를 표시할 때는 막대를 좀 더 좁게 그려 공간을
        # 확보한다(2026-09-20 — 기본 폭 0.8은 카테고리 간격이 1일 때 막대
        # 사이 여백이 0.2뿐이라 라벨이 막대에 겹쳤다).
        if spec.get("show_max_gap") and n_series == 1:
            width = 0.46
        for i, s in enumerate(series_list):
            values = s["values"]
            offset = (i - (n_series - 1) / 2) * width
            explicit_color = s.get("color")
            if spec.get("show_max_gap") and n_series == 1 and not explicit_color:
                # 카테고리마다 다른 색을 써서 "서로 다른 데이터(대상)"라는
                # 것을 색상으로도 구분한다(2026-09-20, 사용자 요청 — 차이를
                # 부각하는 것과 별개로, 애초에 서로 다른 대상을 비교하는
                # 차트라면 막대 자체도 하나의 색으로 뭉뚱그리지 말고 구분되게
                # 보여야 한다는 피드백 반영). series에 color를 직접 지정한
                # 경우는 그 지정을 존중해 단색으로 그린다.
                bar_colors = [
                    GAP_BAR_CYCLE_PALETTE[j % len(GAP_BAR_CYCLE_PALETTE)]
                    for j in range(n_cat)
                ]
            else:
                bar_colors = [explicit_color or PALETTE[i % len(PALETTE)]] * n_cat
            bars = ax.bar(x + offset, values, width=width, color=bar_colors,
                           label=s.get("label", ""))
            all_labels += _label_bars(ax, bars, values, bar_colors, value_fmt)

        # 막대 간 격차 강조 — 2026-10-07 "계단 연결선" 방식으로 교체.
        # 사용자가 첨부한 참고 차트의 표현 방식을 따른다: 인접한 두 막대마다
        # (1) 왼쪽 막대 꼭대기 오른쪽 끝에서 막대 사이 빈 공간 가운데까지
        #     수평 점선,
        # (2) 그 지점에서 오른쪽 막대 높이까지 양쪽 화살촉이 달린 수직 점선,
        # (3) 수직선 위끝에서 오른쪽 막대 꼭대기 왼쪽 끝까지 수평 점선을 그어
        #     두 막대를 계단처럼 잇고,
        # 수직선 가운데에 "↑ +차이" 라벨을 배경색으로 선을 가리며 얹는다.
        # 연결선 색은 오른쪽(다음) 막대 색을 따른다. 예전의 골드 "차이" 박스
        # 방식(2026-09-20~09-27)은 이 방식으로 대체했다.
        if spec.get("show_max_gap") and n_series == 1 and n_cat >= 2:
            values = series_list[0]["values"]
            explicit = series_list[0].get("color")
            conn_colors = (
                [explicit] * n_cat if explicit else
                [GAP_BAR_CYCLE_PALETTE[j % len(GAP_BAR_CYCLE_PALETTE)] for j in range(n_cat)]
            )
            dot = (0, (1, 1.8))
            step_labels = []
            for i in range(n_cat - 1):
                v1, v2 = values[i], values[i + 1]
                if v1 == v2:
                    continue
                c = conn_colors[i + 1]
                x1 = x[i] + width / 2       # 왼쪽 막대의 오른쪽 가장자리
                x2 = x[i + 1] - width / 2   # 오른쪽 막대의 왼쪽 가장자리
                xv = (x1 + x2) / 2          # 수직 연결선 위치(막대 사이 가운데)
                v_lo, v_hi = min(v1, v2), max(v1, v2)
                ax.plot([x1, xv], [v1, v1], color=c, linestyle=dot,
                        linewidth=1.6, zorder=2)
                ax.plot([xv, x2], [v2, v2], color=c, linestyle=dot,
                        linewidth=1.6, zorder=2)
                ax.plot([xv, xv], [v_lo, v_hi], color=c, linestyle=dot,
                        linewidth=1.6, zorder=2)
                # 양쪽 화살촉(점선 화살표는 촉까지 점선이 되므로 마커로 따로 그림)
                ax.plot([xv], [v_hi], marker="^", markersize=6, color=c,
                        zorder=3, clip_on=False)
                ax.plot([xv], [v_lo], marker="v", markersize=6, color=c,
                        zorder=3, clip_on=False)
                # 2026-10-21 표기 재설계: 화살촉이 방향을 이미 보여 주므로 글자 화살표는 빼고
                # 부호만 쓴다("+0.27%p"/"-0.27%p"). 한 줄·연결선 색(어둡게)·
                # 보통 굵기로 값 라벨(굵은 글씨 19pt)과 위계를 나눈다.
                # 2026-10-23 개정: 부호는 일반 하이픈(U+002D)으로 쓴다. 진짜 마이너스
                # 기호(U+2212)는 PC 렌더링 폰트에 없어 네모로 찍힌 사고가 있었다
                # (2026-10-22 리츠 차트). 렌더러가 만드는 기호는 모든 폰트에 있는
                # 문자만 쓴다.
                sign = "+" if v2 > v1 else "-"
                t = ax.text(xv, (v1 + v2) / 2, sign + value_fmt.format(abs(v2 - v1)),
                            ha="center", va="center", fontsize=FS_GAP,
                            fontweight="medium", color=_darken(c, 0.8),
                            zorder=7,
                            bbox=dict(boxstyle="square,pad=0.25", facecolor=BG_COLOR,
                                      edgecolor="none"))
                step_labels.append((t, x1, x2, v_lo, v_hi))
                gap_label_items.append((t, i, xv, x1, x2, v_lo))
            ax.set_xlim(x[0] - 0.6, x[-1] + 0.6)

            # 세로축 절단(2026-09-20) — 값들이 서로 가까우면 0부터 시작하는
            # 막대에서는 높이 차가 잘 안 보이므로 최솟값 아래부터 그린다.
            # 그래프에 세로축이 그려지지 않으므로 절단 표시선 대신 캡션
            # 문구로만 알린다.
            lo, hi = min(values), max(values)
            if hi > lo:
                rng = hi - lo
                axis_bottom = max(0, lo - rng * 0.5)
                axis_top = hi + rng * 0.45 if axis_bottom > 0 else hi * 1.18
                if axis_bottom > 0:
                    ax.set_ylim(axis_bottom, axis_top)
                    axis_truncated_note = (
                        "※ 막대 간 차이를 뚜렷하게 보여주기 위해 세로축은 "
                        "0이 아닌 지점부터 표시했습니다."
                    )
                else:
                    ax.set_ylim(0, axis_top)

            # 차이 라벨이 막대 사이 빈 공간보다 넓으면 글자를 줄여 막대를
            # 침범하지 않게 한다(최소 8pt).
            if step_labels:
                fig.canvas.draw()
                inv = ax.transData.inverted()
                for t, x1, x2, v_lo, v_hi in step_labels:
                    for _ in range(8):
                        (bx0, _y0), (bx1, _y1) = inv.transform(
                            t.get_window_extent().get_points())
                        if bx1 - bx0 <= (x2 - x1) or t.get_fontsize() <= 13:
                            break
                        if " " in t.get_text():     # "↓ -13만원" → "↓\n-13만원"
                            t.set_text(t.get_text().replace(" ", "\n", 1))
                        else:
                            t.set_fontsize(t.get_fontsize() - 0.5)
                        fig.canvas.draw()
                    # 라벨은 항상 수직 연결선 열(막대 사이 가운데)에 둔다. 화살표가 충분히
                    # 길면 선 중앙, 짧으면(라벨 높이의 1.6배 미만) 아래쪽 화살촉 바로 밑에
                    # 붙인다. 아래쪽은 막대 사이가 비어 값 라벨과 부딪히지 않고, 숫자가
                    # 화살표와 한 덩어리로 읽힌다 (2026-10-21, 기존 '윗줄 분리' 폐기).
                    (_x0, by0), (_x1, by1) = inv.transform(
                        t.get_window_extent().get_points())
                    if (v_hi - v_lo) < (by1 - by0) * 1.6:
                        from matplotlib.transforms import offset_copy
                        t.set_va("top")
                        t.set_position((t.get_position()[0], v_lo))
                        t.set_transform(offset_copy(ax.transData, fig=fig, y=-7, units="points"))
                fig.canvas.draw()

        if not (spec.get("show_max_gap") and n_series == 1):
            all_vals = [v for s in series_list for v in s["values"]]
            vmax, vmin = max(max(all_vals), 0), min(min(all_vals), 0)
            span = (vmax - vmin) or 1
            ax.set_ylim(vmin - (span * LABEL_PAD_RATIO if vmin < 0 else 0),
                        vmax + span * LABEL_PAD_RATIO)
            if vmin < 0:   # 음수가 있으면 0 기준선을 따로 긋고 아래 spine은 숨김
                ax.axhline(0, color="#555555", linewidth=1.5, zorder=1)
                ax.spines["bottom"].set_visible(False)

        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=FS_TICK)
        # X축 라벨 겹침 방지 (2026-10-19, 2026-10-27 두 줄 접기 신설): 라벨이 겹치면 폰트 축소 → 두 줄 접기(수평 유지) → 그래도 겹치면 45도 회전(마지막 수단)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        tick_labels = ax.get_xticklabels()
        if len(tick_labels) > 1:
            # 인접 라벨 간 겹침 검사
            def _ticks_overlap():
                for k in range(len(tick_labels) - 1):
                    b1 = tick_labels[k].get_window_extent(renderer)
                    b2 = tick_labels[k + 1].get_window_extent(renderer)
                    if b1.overlaps(b2):
                        return True
                return False
            # 1단계: 폰트 축소 (최소 11pt)
            cur_fs = FS_TICK
            while _ticks_overlap() and cur_fs > 11:
                cur_fs -= 1
                for tl in tick_labels:
                    tl.set_fontsize(cur_fs)
                fig.canvas.draw()
            # 2단계: 그래도 겹치면 두 줄로 접어 수평을 유지한다 (2026-10-27)
            if _ticks_overlap():
                wrapped = []
                for tl in tick_labels:
                    words = tl.get_text().split()
                    if len(words) > 1:
                        best_i, best_diff = 1, None
                        for i in range(1, len(words)):
                            d = abs(len(" ".join(words[:i])) - len(" ".join(words[i:])))
                            if best_diff is None or d < best_diff:
                                best_i, best_diff = i, d
                        wrapped.append(" ".join(words[:best_i]) + "\n" + " ".join(words[best_i:]))
                    else:
                        wrapped.append(tl.get_text())
                # tick 라벨 문자열은 Text 직접 수정이 draw 때 포맷터로 되돌아가므로 set_xticklabels로 다시 설정한다
                ax.set_xticklabels(wrapped, fontsize=FS_TICK)
                tick_labels = ax.get_xticklabels()
                for tl in tick_labels:
                    tl.set_rotation(0)
                    tl.set_ha("center")
                fig.canvas.draw()
                # 접은 뒤에도 겹치면 폰트 축소 (최소 11pt)
                cur_fs = FS_TICK
                while _ticks_overlap() and cur_fs > 11:
                    cur_fs -= 1
                    for tl in tick_labels:
                        tl.set_fontsize(cur_fs)
                    fig.canvas.draw()
            # 3단계: 그래도 겹치면 45도 회전 (마지막 수단)
            if _ticks_overlap():
                for tl in tick_labels:
                    tl.set_rotation(45)
                    tl.set_ha("right")
                fig.canvas.draw()

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", left=False, labelleft=False)
    ax.tick_params(axis="x", length=0)

    # 2026-10-18: 제목·부제 자동 축소 (_fit_text)
    t_title = fig.text(0.06, y_top(26), title, fontsize=FS_TITLE, fontweight="bold",
                       color=TITLE_COLOR, ha="left", va="top")
    _fit_text(fig, t_title, 0.90, min_size=20)
    # 제목이 2줄로 접히면 부제·범례 위치를 아래로 조정 (2026-10-19)
    title_lines = t_title.get_text().count("\n") + 1
    sub_y = y_top(96) if title_lines == 1 else y_top(96 + 32 * (title_lines - 1))
    legend_y = y_top(138) if title_lines == 1 else y_top(138 + 32 * (title_lines - 1))
    if subtitle:
        t_sub = fig.text(0.06, sub_y, subtitle, fontsize=FS_SUBTITLE,
                         color="#555555", ha="left", va="top")
        _fit_text(fig, t_sub, 0.90, min_size=12)

    if n_series > 1:   # 범례: 오른쪽 바깥 → 부제 아래 가로 배치 (2026-10-18)
        handles, lbls = ax.get_legend_handles_labels()
        fig.legend(handles, lbls, loc="upper left", bbox_to_anchor=(0.06, legend_y),
                   ncol=min(n_series, 3), frameon=False, fontsize=FS_LEGEND,
                   handlelength=1.2, handleheight=1.2, columnspacing=1.8)

    if axis_truncated_note:
        t_n = fig.text(0.06, y_bot(46), axis_truncated_note, fontsize=FS_NOTE, color="#777777")
        _fit_text(fig, t_n, 0.90, min_size=9)
    if source_text:
        t_s = fig.text(0.06, y_bot(12), source_text, fontsize=FS_SOURCE, color="#777777")
        _fit_text(fig, t_s, 0.90, min_size=9)

    top_px = 210 if n_series > 1 else 150
    top_px += 32 * (title_lines - 1)  # 2줄 제목이면 상단 여백 추가 (2026-10-19)
    bottom_px = 95 if axis_truncated_note else 70
    fig.tight_layout(rect=[0.02, y_bot(bottom_px), 0.98, y_top(top_px)])
    if chart_type == "bar":
        _declutter_labels(fig, all_labels)     # 최종 레이아웃 기준으로 겹침 해소
        if gap_label_items:                    # 값 라벨 위치 확정 후 차이 라벨 겹침 해소
            _resolve_gap_label_overlaps(fig, ax, gap_label_items,
                                        [t for t, _neg in all_labels])
    fig.savefig(out_path, facecolor=BG_COLOR)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 계산 예시 카드 (chart_type == "calc", 2026-11-07 설계안 기준 시안 구현)
# 설계: ~/workspace/blog/calc_card_design_20261107/설계안.md
# 숫자는 명세 JSON이 유일한 출처다. 렌더러는 값을 계산해 표시 문자열을
# 만들지 않고 표시 문자열을 그대로만 찍는다. 그리기 전 입력 검증에서
# 표시 문자열의 숫자가 입력값·결과값·식 계수와 어긋나면 중단한다.
# ---------------------------------------------------------------------------

import re as _re

_CALC_EVAL_ALLOWED = _re.compile(r"^[0-9.+\-*/() ]+$")
_CALC_NUM_TOKEN = _re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*억(?:\s*(\d[\d,]*(?:\.\d+)?)\s*만)?"
    r"|(\d[\d,]*(?:\.\d+)?)\s*만(?:\s*(\d[\d,]*(?:\.\d+)?))?"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(%|퍼센트|원)?"
)


def extract_display_numbers(text):
    """표시 문자열에서 숫자를 뽑아 원 단위 값(비율은 소수) 목록으로 돌려준다.

    "2,300만원" -> 23000000, "354만2,000원" -> 3542000, "15.4%" -> 0.154.
    """
    values = []
    for m in _CALC_NUM_TOKEN.finditer(str(text)):
        if m.group(1) is not None:            # 억 단위
            v = float(m.group(1).replace(",", "")) * 100000000
            if m.group(2):
                v += float(m.group(2).replace(",", "")) * 10000
            values.append(v)
        elif m.group(3) is not None:          # 만 단위 (354만2,000원 합산 포함)
            v = float(m.group(3).replace(",", "")) * 10000
            if m.group(4):
                v += float(m.group(4).replace(",", ""))
            values.append(v)
        else:                                  # 일반 숫자
            v = float(m.group(5).replace(",", ""))
            if m.group(6) in ("%", "퍼센트"):
                values.append(v / 100.0)
            else:
                values.append(v)
    return values


def _calc_close(a, b):
    return abs(a - b) <= max(1e-9, abs(b) * 1e-9)


def _safe_eval_calc(expr):
    """허용 연산(더하기·빼기·곱하기·나누기·괄호)만으로 식을 계산한다."""
    import ast

    tree = ast.parse(str(expr), mode="eval")

    def _ev(node):
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
        ):
            left, right = _ev(node.left), _ev(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            return left / right
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -_ev(node.operand)
        raise ValueError(f"허용되지 않은 식입니다: {expr}")

    return _ev(tree)


def validate_calc_spec(spec):
    """calc 명세 입력 검증. 어긋나면 ValueError로 중단한다 (설계안 3절)."""
    if spec.get("chart_type") != "calc":
        raise ValueError("calc 명세가 아닙니다")
    for key in ("title", "base_date"):
        if not spec.get(key):
            raise ValueError(f"calc 명세 필수 항목 누락: {key}")
    inputs = spec.get("inputs") or []
    if not inputs:
        raise ValueError("calc 명세 필수 항목 누락: inputs")
    for inp in inputs:
        for key in ("name", "value", "unit", "display"):
            if key not in inp:
                raise ValueError(f"calc 입력값 필수 항목 누락: {key}")
    result = spec.get("result") or {}
    for key in ("name", "value", "unit", "display"):
        if key not in result:
            raise ValueError(f"calc 결과값 필수 항목 누락: {key}")
    steps = spec.get("steps") or []
    if not steps:
        raise ValueError("calc 명세 필수 항목 누락: steps (계산식)")
    if len(steps) > 4:
        raise ValueError("calc 단계는 최대 4개까지만 허용합니다")

    allowed = [float(inp["value"]) for inp in inputs]
    allowed.append(float(result["value"]))
    for step in steps:
        ev = str(step.get("eval", ""))
        if not _CALC_EVAL_ALLOWED.match(ev):
            raise ValueError(f"calc 평가 문자열에 허용되지 않은 기호가 있습니다: {ev}")
        allowed += [float(x) for x in _re.findall(r"\d+(?:\.\d+)?", ev)]
        allowed.append(_safe_eval_calc(ev))   # 단계 계산 결과도 식의 일부로 본다

    displays = [inp["display"] for inp in inputs]
    displays += [step.get("display", "") for step in steps]
    displays.append(result["display"])
    for disp in displays:
        for v in extract_display_numbers(disp):
            if not any(_calc_close(v, a) for a in allowed):
                raise ValueError(
                    f"calc 표시 문자열의 숫자 {v}가 입력값·결과값·식 계수와 "
                    f"어긋납니다: {disp}"
                )


def render_calc(spec, out_path):
    """계산 예시 카드를 그린다 (chart_type == "calc", 설계안 2026-11-07).

    가로 800픽셀 고정. 세로는 단계 수로 정한다 (1개 420, 2개 520, 3개 620,
    4개 720 안팎, 단계 한 줄 최소 100픽셀). 글자 하한: 제목 34, 입력값·식
    28, 결과 숫자 44. 자동 축소는 하지 않는다. 하한 크기에서 폭을 넘기면
    명세 오류로 중단한다 (명세를 고치는 것이 원칙).
    배경은 흰색, 테두리는 얇은 회색 한 줄. 강조는 결과값 한 곳만 굵게
    진한 남색(#0B3D62)으로 한다.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    validate_calc_spec(spec)
    _register_korean_font()
    plt.rcParams["axes.unicode_minus"] = False

    NAVY = "#0B3D62"
    GOLD = "#C9A227"
    INK = "#1A1A1A"
    GRAY = "#6E7A8A"

    steps = spec["steps"]
    n = len(steps)
    subtitle = str(spec.get("subtitle", ""))
    W = 800

    fig = plt.figure(figsize=(W / 72, 10), dpi=72)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, W)
    ax.set_ylim(720, 0)

    # 입력값 줄: 글자를 줄이지 않고, 한 줄에 다 들어가지 않으면 입력값
    # 경계에서 두 줄로 나눠 카드 높이를 그만큼 늘린다 (자동 축소 금지).
    parts = [f"{i['name']} {i['display']}" for i in spec["inputs"]]
    probe = ax.text(0, 0, "", fontsize=28)

    def _line_width(s):
        probe.set_text(s)
        fig.canvas.draw()
        return probe.get_window_extent(fig.canvas.get_renderer()).width

    full_line = " · ".join(parts)
    if _line_width(full_line) <= W - 72:
        input_lines = [full_line]
    else:
        input_lines = None
        for k in range(1, len(parts)):
            cand = [" · ".join(parts[:k]), " · ".join(parts[k:])]
            if all(_line_width(c) <= W - 72 for c in cand):
                input_lines = cand
                break
        if input_lines is None:
            plt.close(fig)
            raise ValueError(
                f"calc 입력값 줄이 폭을 넘깁니다 (자동 축소 금지, 명세를 "
                f"고쳐야 합니다): {full_line}"
            )
    probe.remove()

    H = 320 + 100 * n + (36 if subtitle else 0) + 44 * (len(input_lines) - 1)
    fig.set_figheight(H / 72)
    ax.set_ylim(H, 0)

    # 얇은 회색 테두리 한 줄
    ax.add_patch(Rectangle((5, 5), W - 10, H - 10, fill=False,
                           edgecolor="#C9C9C9", lw=1.2, zorder=3))

    texts = []

    def _t(x, y, s, fs, **kw):
        t = ax.text(x, y, s, ha="center", va="center", fontsize=fs, **kw)
        texts.append(t)
        return t

    y = 56
    _t(W / 2, y, str(spec["title"]), 34, fontweight="bold", color=NAVY)
    if subtitle:
        y += 38
        _t(W / 2, y, subtitle, 20, color=GRAY)
    y += 56
    for li, line in enumerate(input_lines):
        if li:
            y += 44
        _t(W / 2, y, line, 28, color=INK)
    y += 30
    ax.add_patch(Rectangle((64, y), W - 128, 2.2, color=GOLD, lw=0, zorder=2))

    steps_top = y + 8
    for si, step in enumerate(steps):
        slot = steps_top + si * 100
        if step.get("label"):
            _t(W / 2, slot + 28, str(step["label"]), 22, color=GRAY)
        _t(W / 2, slot + 70, str(step["display"]), 32, color=INK)

    result_top = steps_top + n * 100 + 6
    ax.add_patch(Rectangle((64, result_top), W - 128, 2.2, color=GOLD, lw=0, zorder=2))

    # 결과 줄: 이름(28) + 결과 표시(48, 굵게 남색)를 한 줄로 가운데 정렬
    res = spec["result"]
    name_t = ax.text(0, 0, f"{res['name']}  ", ha="left", va="center",
                     fontsize=28, color=INK)
    val_t = ax.text(0, 0, str(res["display"]), ha="left", va="center",
                    fontsize=48, fontweight="bold", color=NAVY)
    texts += [name_t, val_t]
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    nw = name_t.get_window_extent(rend).width
    vw = val_t.get_window_extent(rend).width
    if nw + vw > W - 72:
        plt.close(fig)
        raise ValueError(
            f"calc 결과 줄이 폭을 넘깁니다 (자동 축소 금지, 명세를 고쳐야 합니다): "
            f"{res['name']} {res['display']}"
        )
    x0 = (W - (nw + vw)) / 2
    ry = result_top + 44
    name_t.set_position((x0, ry))
    val_t.set_position((x0 + nw, ry))

    bottom = H - 26
    if spec.get("source_text"):
        _t(W / 2, bottom - 30, str(spec["source_text"]), 16, color=GRAY)
    _t(W / 2, bottom, str(spec["base_date"]), 18, color=GRAY)

    # 자동 축소 금지: 하한 크기에서 폭을 넘기는 글자가 있으면 중단한다
    fig.canvas.draw()
    fw = fig.get_figwidth() * fig.dpi
    for t in texts:
        bb = t.get_window_extent(fig.canvas.get_renderer())
        if bb.width > fw - 72:
            plt.close(fig)
            raise ValueError(
                f"calc 카드 글자가 폭을 넘깁니다 (자동 축소 금지, 명세를 "
                f"고쳐야 합니다): {t.get_text()}"
            )
    fig.savefig(out_path, facecolor="white")
    plt.close(fig)


def render_chart_specs_in_folder(images_dir, log_fn=print):
    """
    images_dir 안에서 차트 명세(*.json)를 찾아, 짝이 되는 이미지 파일(같은
    이름의 .png/.jpg/.jpeg)이 아직 없는 것만 matplotlib으로 렌더링해
    .png로 저장한다. 이미 이미지가 있는 명세는 건너뛴다(중복 렌더링 방지 -
    브리지가 연결된 회차처럼 이미 완성된 이미지가 와 있는 경우 그대로 둔다).
    렌더링에 실패한 명세는 그 명세 파일만 건너뛰고 계속 진행한다(로그만 남김,
    "손상된 이미지보다 이미지가 없는 편이 낫다"는 원칙과 동일하게 그 이미지
    1개만 포기한다).
    """
    if not images_dir or not os.path.isdir(images_dir):
        return

    spec_files = sorted(
        f for f in os.listdir(images_dir) if f.lower().endswith(".json")
    )
    for spec_filename in spec_files:
        base = os.path.splitext(spec_filename)[0]
        existing = [
            f for f in os.listdir(images_dir)
            if os.path.splitext(f)[0] == base
            and f.lower().endswith((".png", ".jpg", ".jpeg"))
        ]
        if existing:
            continue

        spec_path = os.path.join(images_dir, spec_filename)
        out_path = os.path.join(images_dir, base + ".png")
        try:
            with open(spec_path, "r", encoding="utf-8") as f:
                spec = json.load(f)
            render_chart(spec, out_path)
            log_fn(f"   [정보] 차트 명세 {spec_filename} -> {base}.png 렌더링 완료")
        except Exception as e:
            log_fn(
                f"   [경고] 차트 명세 {spec_filename} 렌더링에 실패해 이 "
                f"이미지는 건너뜁니다: {e}"
            )
