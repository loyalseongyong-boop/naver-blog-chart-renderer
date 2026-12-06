# naver-blog-chart-renderer

Render bar/line charts and "big number" cards for Korean blog posts from small JSON specs, using matplotlib. The renderer draws only the display strings from the spec — it never computes values itself — and validates the displayed numbers against the spec values before drawing.

## What it renders

- **Bar / line charts** (`chart_type: "bar" | "line"`) with titles, subtitles, value labels, and a difference indicator between bars (dotted connector line with an arrowhead and a `+N` / `−N` label).
- **Big number cards** (`chart_type: "card"`, 1080x1080 by default) for representative images: a deep-navy gradient background, a gold category chip, thin gold rules, a double gold border, and a blog-name chip at the bottom.

## Install

```bash
pip install -r requirements.txt
```

Requires a Korean font for Hangul text: Malgun Gothic on Windows, or Noto Sans CJK / Nanum Gothic on Linux. If no Korean font is found, Hangul renders as boxes.

## Usage

```python
from chart_renderer import render_chart, render_card

render_chart({
    "chart_type": "bar",
    "title": "월 지출 비교",
    "subtitle": "2026년 1분기 기준",
    "categories": ["1월", "2월", "3월"],
    "series": [{"label": "지출", "values": [120, 95, 110], "color": "#0B3D62"}],
    "value_format": "{:,.0f}",
    "source_text": "출처: 가계부, 2026-03-31 기준",
}, "chart.png")

render_card({
    "chart_type": "card",
    "tag": "연말정산",
    "big_number": "-144만원",
    "line": "2월 월급에서 한 번에 빠진다",
    "sub": "미리 확인하고 준비하세요",
}, "card.png")
```

`render_chart_specs_in_folder(images_dir)` renders every `*.json` spec in a folder into a PNG next to it — useful for batch jobs.

## Spec schema

| Field | Required | Notes |
|---|---|---|
| `chart_type` | yes | `"bar"`, `"line"`, or `"card"` |
| `title` | yes | Chart title |
| `subtitle` | no | Subtitle under the title |
| `categories` | yes (charts) | X-axis labels |
| `series` | yes (charts) | List of `{"label", "values", "color?"}` |
| `value_format` | no | Python format string for value labels, default `"{:,.0f}"` |
| `source_text` | no | Caption at the bottom |
| `big_number` | yes (cards) | The headline number |
| `line` | yes (cards) | The one-line message under it |
| `tag` / `sub` | no (cards) | Category chip text / supporting line |
| `size` | no | `[width, height]` in px, default `[1080, 1080]` for cards |

## Number validation

Before drawing, the renderer extracts the numbers from the display strings and checks them against the spec values (including Korean units such as 억/만/원 and %). If they disagree, it stops instead of drawing a wrong chart.

## License

MIT
