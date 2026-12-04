#!/usr/bin/env python3
"""픽셀아트가 아닌 게임(InkDrop처럼 펜화·수채 그림)의 에셋 모음 그림 — 폴더 하나 = 모음 그림 한 장.

사용법 (Pillow가 있는 파이썬으로)
  ../.venv/bin/python scripts/make-gallery-folders.py <slug> <게임 그림 폴더> [--bg #fbf5e8] [--cell 120] [--cols 8] 이름=하위폴더(또는 패턴,패턴)[@한 줄 칸 수] …
  예) ../.venv/bin/python scripts/make-gallery-folders.py inkdrop ../InkDrop/Assets/Resources/Art \\
        --bg '#fbf5e8' characters=Chars buildings=Buildings props=Props animals=Animals mountains=Mountains fills=Fills ui=UI

하는 일
  - 하위 폴더의 png를 이름순으로, 칸(--cell px) 안에 비율대로 맞춰(키우지는 않음) --cols 개씩 줄지어 놓는다. 칸 안에서는 왼쪽·바닥에 붙인다.
  - 바탕은 --bg 색으로 칠한다 (투명 그림의 검정 펜선이 보이게 — 게임 JSON theme.vars의 gallery-bg와 같은 색).
  - 결과는 public/games/<slug>/art/gallery_<이름>.webp. 게임 JSON "gallery"(제목·크기·설명)는 직접 적는다.
  - 픽셀아트 게임은 scripts/make-gallery.py (정수배 확대·파일 이름 앞머리로 나눔).
"""
import re
import sys
from pathlib import Path

from PIL import Image

# 프레임 꼬리: char_ink_move_01 → char_ink, char_villager_baker_idle → char_villager_baker
FRAME = re.compile(r"_(idle|walk|move|draw|erase|follow|run|atk|hurt|fall)(_\d+)?$|_\d+$")


def main():
    args = sys.argv[1:]

    def opt(name, default):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default

    bg = opt("--bg", "#fbf5e8")
    cell = int(opt("--cell", "120"))
    cols = int(opt("--cols", "8"))
    if len(args) < 3:
        sys.exit(__doc__)
    slug, folder, *pairs = args
    root = Path(__file__).resolve().parent.parent
    out = root / "public" / "games" / slug / "art"
    out.mkdir(parents=True, exist_ok=True)
    gap, pad = 10, 16
    for pair in pairs:
        name, sub = pair.split("=", 1)
        # 끝에 @숫자를 붙이면 그 모음만 한 줄에 그만큼 (예: 캐릭터 하나의 대기+걷기 5장이 한 줄에 둘씩 = @10)
        ncols = cols
        if "@" in sub:
            sub, n = sub.rsplit("@", 1)
            ncols = int(n)
        # 하위폴더 하나, 또는 쉼표로 이은 패턴들 (예: Chars/char_ink*.png,Chars/char_eraser*.png)
        pats = sub.split(",") if ("*" in sub or "," in sub) else [f"{sub}/*.png"]
        files, seen = [], set()
        for pat in pats:  # 패턴 순서대로, 패턴 안에서는 이름순
            for p in sorted(Path(folder).glob(pat)):
                if p not in seen:
                    seen.add(p)
                    files.append(p)
        if not files:
            print(f"  {name}: 그림 없음 ({sub})")
            continue
        # 같은 것끼리 모으고 그 안에서는 대기(_idle) 그림을 맨 앞에
        first = {}
        for i, p in enumerate(files):
            first.setdefault(FRAME.sub("", p.stem), i)
        files.sort(key=lambda p: (first[FRAME.sub("", p.stem)], 0 if "_idle" in p.stem else 1, p.name))
        n = len(files)
        # 자리 정하기: 같은 것의 여러 장(꼬리를 뗀 이름이 같은 그림 둘 이상)은 줄을 혼자 쓰고(잉크 한 줄, 지우개 한 줄),
        # 한 장뿐인 것(건물·소품 등)은 한 줄에 ncols개씩 이어 놓는다 (2026-12-05 사용자 결정)
        groups = {}
        for p in files:
            groups.setdefault(FRAME.sub("", p.stem), []).append(p)
        slots, r, col = [], 0, 0
        for p in files:
            key = FRAME.sub("", p.stem)
            many = len(groups[key]) > 1
            if many and groups[key][0] == p and col:   # 여러 장 묶음의 첫 장: 새 줄에서 시작
                r, col = r + 1, 0
            if col >= ncols:
                r, col = r + 1, 0
            slots.append((p, r, col))
            col += 1
            if many and groups[key][-1] == p:          # 여러 장 묶음의 끝: 다음은 새 줄
                r, col = r + 1, 0
        rows = (max(rr for _, rr, cc in slots) + 1) if slots else 0
        c = max(cc for _, rr, cc in slots) + 1
        W = pad * 2 + c * cell + (c - 1) * gap
        H = pad * 2 + rows * cell + (rows - 1) * gap
        sheet = Image.new("RGB", (W, H), bg)
        for p, rr, cc in slots:
            im = Image.open(p).convert("RGBA")
            k = min(1.0, cell / im.width, cell / im.height)
            if k < 1:
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
            x = pad + cc * (cell + gap)                        # 칸 왼쪽에 붙여 놓는다 (2026-12-05 사용자 결정 — 좌측 정렬)
            y = pad + rr * (cell + gap) + (cell - im.height)  # 칸 바닥에 맞춰 놓는다
            sheet.paste(im, (x, y), im)
        path = out / f"gallery_{name}.webp"
        sheet.save(path, quality=88, method=6)
        print(f"  {path.name}: {W}×{H}, {path.stat().st_size // 1024}KB, 그림 {n}장")


if __name__ == "__main__":
    main()
