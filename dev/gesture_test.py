#!/usr/bin/env python3
"""미니 그래프 탭/더블탭 제스처 런타임 검증.

배포된 index.html에서 **실제 소스 조각**을 그대로 떼어내 quickjs로 실행한다.
DOM·앱 전역 함수는 스텁으로 바꾸고, 터치 이벤트 객체만 손으로 만든다.

  python3 dev/gesture_test.py [index.html 경로]
"""
import re
import sys

import quickjs

SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/asset-monitor/index.html"
html = open(SRC, encoding="utf-8").read()


def cut(start_marker, end_marker, after=0):
    i = html.index(start_marker, after)
    j = html.index(end_marker, i) + len(end_marker)
    return html[i:j], j


spk_vars, p = cut("var spkTap = null, spkGuard = 0, lastSpkTap = null;",
                  "function spkClear(){ spkTap = null; spkMark(false); }")
ts, p = cut('L.addEventListener("touchstart", function(e){', "}, {passive:true});", p)
tm, p = cut('L.addEventListener("touchmove", function(e){', "}, {passive:false});", p)
td, p = cut("function touchDone(e){", "if(swEnd() && e.cancelable) e.preventDefault();\n    }", p)
dc, p = cut('L.addEventListener("dblclick", function(e){', "});", p)

PRELUDE = r"""
var opened = [];
var now = 1000;
Date.now = function(){ return now; };
function setNow(v){ now = v; }
var drag = null, swNow = null, pinchSeen = false, gestureLockUntil = 0;
var lp = {el:null, t:0, y0:0, x0:0};
var TOUCH_SLOP = 4, HOLD_MS = 450, PINCH_LOCK_MS = 400;
var swGuard = 0, swOpen = false;
function gestureBlocked(){ return false; }
function dragPick(e){ return rowEl; }
function ordPick(e){ return null; }
function isZoomed(){ return false; }
function beginPinch(){}
function zoomAbort(){}
function syncZoom(){}
function bigRelease(){ return false; }
function bigArm(id, x, y){}
function bigMoved(x, y){}
function cancelLp(){ if(lp.t){ clearTimeout(lp.t); lp.t = 0; } lp.el = null; }
function swBegin(el, x, y){}
function swMove(x, y){ return false; }
function swEnd(){ return false; }
function closeSwipeOpen(){}
function dragStart(kind, el, x, y){ return null; }
function dragEngage(d){}
function dragMove(d, y){}
function dragDrop(d, commit){}
function zoomWriteBlocked(){ return false; }
function swClose(){ swOpen = false; }
function cvOpenById(id){ opened.push(id); }
function spkMark(on){}
var L = { h:{} };
L.addEventListener = function(t, f, o){ if(!L.h[t]) L.h[t] = []; L.h[t].push(f); };
var document = {
  querySelector: function(){ return null; },
  getElementById: function(){ return null; },
  addEventListener: function(){}
};
function fire(type, ev){
  (L.h[type] || []).forEach(function(f){ f(ev); });
  return ev;
}
function touchEv(type, pts, target){
  var arr = pts.map(function(p){ return {clientX:p[0], clientY:p[1]}; });
  return {touches: arr, targetTouches: arr, changedTouches: arr,
          target: target, cancelable: true,
          preventDefault: function(){ this.defaultPrevented = true; }};
}
var rowEl = { id: 'R1', getAttribute: function(n){ return 'ID1'; } };
var targetEl = { closest: function(sel){
  if(sel === '.spk') return spkEl; if(sel === '.row') return rowEl; return null; } };
var spkEl = targetEl;
function state(){ return {spkTap: spkTap, last: lastSpkTap, guard: spkGuard, opened: opened.slice()}; }
function reset(){
  opened.length = 0; spkTap = null; lastSpkTap = null; spkGuard = 0; swGuard = 0;
  pinchSeen = false; gestureLockUntil = 0; drag = null; swNow = null;
  lp.el = null; if(lp.t){ clearTimeout(lp.t); lp.t = 0; }
}
// 한 번 침: touchstart → (move?) → touchend
function tap(x, y, downAt, upAt){
  setNow(downAt);
  fire('touchstart', touchEv('touchstart', [[x, y]], targetEl));
  setNow(upAt);
  fire('touchend', touchEv('touchend', [], targetEl));
}
function tapWithMove(x, y, downAt, upAt, moveAt, mx, my){
  setNow(downAt);
  fire('touchstart', touchEv('touchstart', [[x, y]], targetEl));
  setNow(moveAt);
  fire('touchmove', touchEv('touchmove', [[mx, my]], targetEl));
  setNow(upAt);
  fire('touchend', touchEv('touchend', [], targetEl));
}
"""

BODY = PRELUDE + "\n" + spk_vars + "\n" + ts + "\n" + tm + "\n" + td + '\nL.addEventListener("touchend", touchDone, {passive:false});\n' + dc + "\n"

CHECKS = r"""
var R = [];
function chk(name, cond, detail){ R.push((cond ? 'PASS' : 'FAIL') + ' · ' + name + (detail ? ' — ' + detail : '')); }

// 1) 한 번 탭 → 아무것도 열리지 않는다
reset(); tap(100, 200, 100000, 100060);
chk('한 번 탭: 모달 안 열림', opened.length === 0, JSON.stringify(state()));
chk('한 번 탭: 첫 탭 후보만 기록', lastSpkTap && lastSpkTap.id === 'ID1' && spkTap === null, JSON.stringify(state()));

// 2) 120ms 뒤 같은 자리 두 번째 탭 → 모달 열림
setNow(100150); tap(102, 201, 100150, 100210);
chk('더블탭(120ms·같은 자리): 모달 열림', opened.length === 1 && opened[0] === 'ID1', JSON.stringify(state()));
chk('더블탭 후 lastSpkTap 비움', lastSpkTap === null, JSON.stringify(state()));

// 3) 400ms 간격 두 번 탭 → 안 열림(더블탭 아님)
reset(); tap(100, 200, 200000, 200060); tap(100, 200, 200460, 200520);
chk('400ms 간격 두 탭: 모달 안 열림', opened.length === 0, JSON.stringify(state()));

// 4) 120ms 간격이지만 40px 떨어진 두 탭 → 안 열림
reset(); tap(100, 200, 300000, 300060); tap(140, 200, 300150, 300210);
chk('40px 떨어진 두 탭: 모달 안 열림', opened.length === 0, JSON.stringify(state()));

// 5) 스크롤: .spk에서 누른 뒤 10px 움직이면 탭 후보 즉시 취소
reset(); tapWithMove(100, 200, 400000, 400100, 400040, 100, 214);
chk('스크롤 14px: touchend까지 가도 모달 안 열림', opened.length === 0, JSON.stringify(state()));
reset(); setNow(410000);
fire('touchstart', touchEv('touchstart', [[100, 200]], targetEl));
setNow(410050);
fire('touchmove', touchEv('touchmove', [[100, 209]], targetEl));
var afterMove = state();
setNow(410090);
fire('touchend', touchEv('touchend', [], targetEl));
chk('스크롤 9px: touchmove에서 spkTap 즉시 취소', afterMove.spkTap === null, JSON.stringify(afterMove));
chk('스크롤 9px: more move에도 lastSpkTap 후보 폐기', afterMove.last === null, JSON.stringify(afterMove));

// 6) 8px 이내 떨림은 탭으로 인정
reset(); tapWithMove(100, 200, 500000, 500100, 500030, 103, 205);
chk('3px 떨림은 탭 인정(첫 탭 기록)', lastSpkTap && lastSpkTap.id === 'ID1', JSON.stringify(state()));

// 7) 서로 다른 행 두 번 탭 → 안 열림
reset(); tap(100, 200, 600000, 600060);
rowEl.getAttribute = function(n){ return 'ID2'; };
setNow(600150); tap(100, 200, 600150, 600210);
rowEl.getAttribute = function(n){ return 'ID1'; };
chk('다른 행 두 번 탭: 모달 안 열림', opened.length === 0, JSON.stringify(state()));

// 8) PC dblclick: 터치 더블탭 직후(500ms 이내)의 중복 dblclick은 무시
reset(); tap(100, 200, 700000, 700060); setNow(700150); tap(100, 200, 700150, 700210);
var openedByTouch = opened.length;
setNow(700300);
var ev = touchEv('dblclick', [], targetEl);
fire('dblclick', ev);
chk('더블탭 직후 dblclick 중복 무시', opened.length === openedByTouch, JSON.stringify(state()));

// 9) PC dblclick 단독(가드 시간 경과)은 모달을 연다
reset(); spkGuard = 0; setNow(800000);
fire('dblclick', touchEv('dblclick', [], targetEl));
chk('PC dblclick 단독: 모달 열림', opened.length === 1 && opened[0] === 'ID1', JSON.stringify(state()));

// 10) 500ms 지난 dblclick은 정상 동작(가드 만료)
reset(); opened.length = 0; spkGuard = 900000; setNow(900600);
fire('dblclick', touchEv('dblclick', [], targetEl));
chk('500ms 지난 dblclick: 정상 열림', opened.length === 1, JSON.stringify(state()));

R.join('\n');
"""

ctx = quickjs.Context()
res = ctx.eval(BODY + CHECKS)
print(res)
