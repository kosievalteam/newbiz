# -*- coding: utf-8 -*-
"""기존 경상북도_신규사업4건_직접비교/render_fig.py 와 동일한 방식(report_figure.build_html + 하단 문장 치환).
chrome 실행 경로만 인자로 받는다. 기존 파일은 수정하지 않는다."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "/home/user/newbiz/similarity")
import report_figure as RF

spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rows_src = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
out = Path(sys.argv[3])
chrome = sys.argv[4]
notes = spec["행주석"]
rows = [{"label": notes[k]["축약"], "value": v, "name": notes[k]["이름"],
         "desc": notes[k]["설명"], "cat": notes[k]["분류"]} for k, v in rows_src["rows"].items()]
rows.sort(key=lambda z: -z["value"])
stats = rows_src["stats"]
html = RF.build_html(spec, rows, stats, RF.FONT_DIR)
old = (f"기존사업 {stats['n']:,}개 단위 전체 평균 {RF.f1(stats['mean'])} · "
       f"전체 1위는 {RF.esc(stats['top'])} {RF.f1(stats['topv'])}")
assert old in html, "하단 문장 치환 실패"
html = html.replace(old, RF.esc(rows_src["foot"]))
with tempfile.TemporaryDirectory() as td:
    h = Path(td) / "f.html"; h.write_text(html, encoding="utf-8")
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                    "--force-device-scale-factor=2", "--default-background-color=FCFCFBFF",
                    f"--screenshot={out}", f"--window-size=1680,{spec.get('세로', 1400)}",
                    h.as_uri()], check=True, capture_output=True)
RF.trim(out, int(spec.get("아래여백", 26)))
print(f"저장 {out} ({out.stat().st_size // 1024}KB), 행 {len(rows)}개")
