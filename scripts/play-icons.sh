#!/usr/bin/env bash
# 게임 플레이 페이지(public/games/<slug>/play/index.html)에 그 게임의 탭·홈 화면 아이콘을 건다.
# Unity가 만든 index.html에는 아이콘 줄이 없어서, 휴대폰 홈 화면에 추가하면 사이트 맨 위의 블로그 아이콘이 나오기 때문.
# 아이콘은 게임 JSON의 theme.icon(탭)·theme.iconTouch(홈 화면), 이름은 title. 이미 넣은 줄은 바꿔 쓴다.
# publish-webgl.sh가 빌드를 복사한 뒤 부른다. 따로: scripts/play-icons.sh <slug>
set -euo pipefail
SLUG=${1:?사용법: scripts/play-icons.sh <slug>}
BLOG=$(cd "$(dirname "$0")/.." && pwd)
GAME_JSON="$BLOG/src/data/games/$SLUG.json"
PAGE="$BLOG/public/games/$SLUG/play/index.html"
V=4   # src/layouts/Base.astro 의 ICON_V 와 같게 (아이콘 그림을 바꾸면 둘 다 올린다)
[ -f "$PAGE" ] || { echo "[play-icons] 플레이 페이지가 없습니다: $PAGE" >&2; exit 1; }
jfield() { sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" "$GAME_JSON" | head -1; }
ICON=$(jfield icon); TOUCH=$(jfield iconTouch); TITLE=$(jfield title)
[ -n "$ICON" ] || { echo "[play-icons] $SLUG.json에 theme.icon이 없어 그대로 둡니다." >&2; exit 0; }
TOUCH=${TOUCH:-$ICON}
LINES=$(printf '    <!-- play-icons -->\n    <link rel="icon" href="%s?v=%s" type="image/png">\n    <link rel="apple-touch-icon" href="%s?v=%s">\n    <meta name="apple-mobile-web-app-title" content="%s">\n    <!-- /play-icons -->' "$ICON" "$V" "$TOUCH" "$V" "$TITLE")
# 예전에 넣은 묶음은 지우고 </head> 앞에 새로 넣는다.
LINES="$LINES" perl -0pi -e 's#[ \t]*<!-- play-icons -->.*?<!-- /play-icons -->\n##s; s#([ \t]*</head>)#$ENV{LINES}\n$1#' "$PAGE"
grep -q 'rel="apple-touch-icon"' "$PAGE" && echo "[play-icons] $SLUG 플레이 페이지에 아이콘 걸음 ($TOUCH)"
