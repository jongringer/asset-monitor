#!/usr/bin/env python3
"""이름(.nm) 꾹 눌러 순서 변경 — 터치 경로 런타임 검증.

배포본 index.html에서 실제 소스 조각(touchstart/touchmove/touchDone, dragPick/ordPick/
dragStart/dragEngage/dragMove/dragDrop)을 그대로 떼어 quickjs로 실행한다.
setTimeout은 가로채서 원할 때 발화시킨다(450ms 롱프레스 타이머를 시간 기다림 없이 재현).

  python3 dev/longpress_test.py [index.html 경로]
"""
import sys

import quickjs

SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/asset-monitor/index.html"
html = open(SRC, encoding="utf-8").read()


def cut(start_marker, end_marker, after=0):
    i = html.index(start_marker, after)
    j = html.index(end_marker, i) + len(end_marker)
    return html[i:j], j


parts = []
p = 0
for s, e, tail in [
    ("var spkTap = null, spkGuard = 0, lastSpkTap = null;", "function spkClear(){ spkTap = null; spkMark(false); }", ""),
    ("function cancelLp(){", "lp.el = null; }", ""),
    ("function dragPick(e){", "return el;\n  }", ""),
    ("function ordPick(e){", "return el;\n  }", ""),
    ("function dragStart(kind, el, x, y){", "rowH:el.getBoundingClientRect().height, active:false};", "\n  }"),
    ("function dragEngage(d){", "if(!dragRAF) dragRAF = requestAnimationFrame(dragAutoScroll);", "\n  }"),
    ("function dragMove(d, y){", 'r.style.transform = off ? "translateY(" + off.toFixed(1) + "px)" : "";', "\n    }\n  }"),
    ("function dragDrop(d, keep){", "settleT = setTimeout(flushSettle, 150);", "\n    }\n  }"),
    ('L.addEventListener("touchstart", function(e){', "}, {passive:true});", ""),
    ('L.addEventListener("touchmove", function(e){', "}, {passive:false});", ""),
    ("function touchDone(e){", "if(swEnd() && e.cancelable) e.preventDefault();\n    }", ""),
]:
    chunk, p = cut(s, e, p)
    parts.append(chunk + tail)

PRELUDE = r"""
var now = 1000;
Date.now = function(){ return now; };
function setNow(v){ now = v; }

// 타이머 가로채기
var timers = [], timerSeq = 1;
function setTimeout(fn, ms){ var id = timerSeq++; timers.push({id:id, fn:fn, ms:ms, dead:false}); return id; }
function clearTimeout(id){ timers.forEach(function(t){ if(t.id === id) t.dead = true; }); }
function pendingTimers(){ return timers.filter(function(t){ return !t.dead; }); }
function fireTimer(ms){                       // 지정 ms 타이머 중 마지막 것을 발화
  var cands = pendingTimers().filter(function(t){ return t.ms === ms; });
  if(!cands.length) return false;
  var t = cands[cands.length - 1];
  t.dead = true;
  t.fn();
  return true;
}

function el(name, h){
  return {
    name: name, style: {}, parentNode: null, children: [],
    attrs: {'data-id': name},
    classList: { _s:{}, add:function(c){ this._s[c]=1; }, remove:function(c){ delete this._s[c]; },
                 contains:function(c){ return !!this._s[c]; } },
    getAttribute: function(n){ return this.attrs[n]; },
    getBoundingClientRect: function(){ return {height: h || 88, top:0, bottom:h || 88, left:0, right:400, width:400}; },
    contains: function(other){ return other === this || (other && other._owner === this); },
    querySelector: function(){ return null; },
    closest: function(){ return null; }
  };
}
var rowA = el('A'), rowB = el('B'), rowC = el('C');
var listNode = {id:'list', children:[rowA, rowB, rowC], scrollTop:0,
                getBoundingClientRect:function(){ return {top:0,bottom:800,left:0,right:400,width:400}; }};
[rowA, rowB, rowC].forEach(function(r){ r.parentNode = listNode; });
var nmEl = el('NM'); nmEl._owner = rowA;
var spkEl = el('SPK'); spkEl._owner = rowA;
var pxEl = el('PX'); pxEl._owner = rowA;

var targetNm = { closest: function(sel){ if(sel === '.nm') return nmEl; if(sel === '.row') return rowA;
                                          if(sel === '.spk') return null; return null; } };
var targetSpk = { closest: function(sel){ if(sel === '.spk') return spkEl; if(sel === '.row') return rowA;
                                           if(sel === '.nm') return null; return null; } };
var targetPx = { closest: function(sel){ if(sel === '.row') return rowA; return null; } };

var lp = {el:null, t:0, y0:0, x0:0};
var drag = null, settleT = 0, settleEl = null, settleTo = 0, dragRAF = 0, swNow = null;
var HOLD_MS = 450, LP_SLOP = 10, MOUSE_SLOP = 8;
var TOUCH_SLOP = LP_SLOP;   // 옛 이름 호환
var pinchSeen = false, gestureLockUntil = 0;
function gestureBlocked(){ return false; }
function isZoomed(){ return false; }
function zoomWriteBlocked(){ return false; }
function beginPinch(){}
function zoomAbort(){}
function syncZoom(){}
function bigRelease(){ return false; }
function bigArm(){}
function bigMoved(){}
function swBegin(){ return true; }
function swMove(){ return false; }
function swEnd(){ return false; }
function closeSwipeOpen(){}
function spkMark(){}
function delAsset(){}
function listRows(){ return listNode.children.slice(); }
var placed = [];
function placeAt(e, t){ placed.push({el:e.name, target:t}); clearDrag(); }
function clearDrag(rows){
  (rows || listNode.children).forEach(function(r){ r.style = {}; r.classList.remove('dragging'); r.classList.remove('ghost'); });
  document.body.classList.remove('dragging');
}
function stopDragScroll(){}
function dragAutoScroll(){}
function flushSettle(){
  if(!settleT) return;
  clearTimeout(settleT); settleT = 0;
  var e = settleEl, to = settleTo; settleEl = null;
  if(e && !zoomWriteBlocked()) placeAt(e, to);
}
var engaged = [];
function noteEngage(){}
var document = { body:{ classList:{ _s:{}, add:function(c){this._s[c]=1;}, remove:function(c){delete this._s[c];} } },
                 querySelector:function(){ return null; }, getElementById:function(){ return null; },
                 addEventListener:function(){} };
var navigator = { vibrate:function(){} };
function requestAnimationFrame(fn){ return 1; }
function cancelAnimationFrame(){}
var L = { h:{} };
L.addEventListener = function(t, f){ if(!L.h[t]) L.h[t] = []; L.h[t].push(f); };
function fire(type, ev){ (L.h[type] || []).forEach(function(f){ f(ev); }); return ev; }
function touchEv(type, x, y, target){
  var arr = (x == null) ? [] : [{clientX:x, clientY:y}];
  return {touches: arr, targetTouches: arr, changedTouches: arr, target: target, cancelable: true,
          defaultPrevented: false, preventDefault: function(){ this.defaultPrevented = true; }};
}
function reset(){
  timers = []; timerSeq = 1; placed.length = 0; engaged.length = 0;
  lp.el = null; lp.t = 0; drag = null; settleT = 0; settleEl = null; settleTo = 0;
  spkTap = null; lastSpkTap = null; spkGuard = 0; pinchSeen = false; gestureLockUntil = 0;
  listNode.children = [rowA, rowB, rowC];
  [rowA, rowB, rowC].forEach(function(r){ r.style = {}; r.classList.remove('dragging'); r.classList.remove('ghost'); });
}
"""

BODY = PRELUDE + "\n" + "\n".join(parts) + '\nL.addEventListener("touchend", touchDone, {passive:false});\n'

CHECKS = r"""
var R = [];
function chk(name, cond, detail){ R.push((cond?'PASS':'FAIL') + ' · ' + name + (detail ? ' — ' + detail : '')); }

// 1) 이름(.nm)을 누르면 롱프레스 타이머(450ms)가 걸린다
reset(); setNow(100000);
fire('touchstart', touchEv('touchstart', 60, 200, targetNm));
var armed = pendingTimers().filter(function(t){ return t.ms === 450; });
chk('이름 누름: lp.el 예약', lp.el === rowA, 'lp.el=' + (lp.el && lp.el.name));
chk('이름 누름: 450ms 타이머 걸림', armed.length === 1, 'timers=' + JSON.stringify(pendingTimers().map(function(t){return t.ms;})));

// 2) 손가락 떨림 9px 까지는 유지, 11px 이면 취소
setNow(100120); fire('touchmove', touchEv('touchmove', 60, 209, targetNm));
chk('9px 떨림: 롱프레스 유지', lp.el === rowA && pendingTimers().some(function(t){return t.ms===450;}), 'lp.el=' + (lp.el && lp.el.name));
setNow(100180); fire('touchmove', touchEv('touchmove', 60, 215, targetNm));
chk('15px 이동: 롱프레스 취소', lp.el === null && !pendingTimers().some(function(t){return t.ms===450;}), '');

// 3) 가만히 450ms → 드래그 붙음(drag.active === true, kind=touch)
reset(); setNow(200000);
fire('touchstart', touchEv('touchstart', 60, 200, targetNm));
chk('타이머 발화 전 drag 없음', drag === null, '');
setNow(200450); fireTimer(450);
chk('롱프레스 발화: drag 생성', drag !== null, '');
chk('롱프레스 발화: drag.active === true', !!drag && drag.active === true, 'active=' + (drag && drag.active));
chk('롱프레스 발화: kind=touch·행 A', !!drag && drag.kind === 'touch' && drag.el === rowA, '');
chk('롱프레스 발화: .dragging 클래스', rowA.classList.contains('dragging'), '');

// 4) 아래로 40px 끌기 → 자리 계산(-1행 이동)
setNow(200700); fire('touchmove', touchEv('touchmove', 60, 300, targetNm));
chk('끌기: dragMove로 y 반영', !!drag && drag.y === 300, 'y=' + (drag && drag.y));
chk('끌기: target 계산(아래 1칸)', !!drag && drag.target === 1, 'target=' + (drag && drag.target));

// 5) 손을 떼면 정산 예약(150ms) → placeAt(A → 1)
setNow(200900); fire('touchend', touchEv('touchend', null, null, targetNm));
chk('떼기: drag 해제', drag === null, '');
chk('떼기: 정산 예약', settleT !== 0, '');
setNow(201050); fireTimer(150);
chk('떼기: 새 순서 커밋(placeAt)', placed.length === 1 && placed[0].el === 'A' && placed[0].target === 1, JSON.stringify(placed));

// 6) 그래프(.spk)·가격(.px)에서 꾹 누르면 순서 변경 예약이 없다
reset(); setNow(300000);
fire('touchstart', touchEv('touchstart', 60, 200, targetSpk));
chk('그래프 누름: lp.el 없음', lp.el === null && !pendingTimers().some(function(t){return t.ms===450;}), '');
reset(); setNow(300200);
fire('touchstart', touchEv('touchstart', 60, 200, targetPx));
chk('가격 누름: lp.el 없음', lp.el === null && !pendingTimers().some(function(t){return t.ms===450;}), '');

// 7) 위로 끌기(두 칸)도 target 이 정확한가
reset(); setNow(400000);
fire('touchstart', touchEv('touchstart', 60, 300, targetNm));
setNow(400450); fireTimer(450);
setNow(400700); fire('touchmove', touchEv('touchmove', 60, 300 - 88, targetNm));
chk('맨 위 행에서 위로 끌기: 0으로 고정', !!drag && drag.target === 0, 'target=' + (drag && drag.target));

R.join('\n');
"""

ctx = quickjs.Context()
print(ctx.eval(BODY + CHECKS))
