/* 자산 변동률 · 공유 링크 코덱 (v3)
   ─────────────────────────────────────────────────────────────
   지금 화면 그대로(종목 순서·추가/삭제 종목·테마·봉 단위·점멸·자동 갱신·주기)를
   아주 짧은 링크로 옮긴다. 두 가지 일만 한다.

   1) 기본값과 같은 것은 아예 싣지 않는다(diff-only).
      · 테마 night · 봉 월봉 · 분봉 5분 · 점멸 켜짐 · 자동 갱신 켜짐 · 주기 2초 가 기본.
      · 종목 순서가 기본 순서(기본 종목 + 직접 추가 종목)와 같으면 싣지 않는다.
      · 직접 추가 종목은 키를 한 글자로 접고, 그 종류에서 규칙적으로 정해지는 값
        (xyz·OKX 의 tag·dec·cur·chgLabel)은 빼고 보낸다.
      · 삭제한 기본 종목은 순서를 실을 때는 순서에서 빠진 것으로 알 수 있어 따로 싣지 않는다.
   2) 그 JSON 을 브라우저 내장 CompressionStream('deflate-raw') 으로 압축해 base64url 로 싣는다.
      압축을 못 쓰는 브라우저에서는 압축 없이(?j=) 실어도 v2보다 훨씬 짧다.

   주소 모양
     …/asset-monitor/?z=<deflate-raw + base64url>     ← 압축(권장)
     …/asset-monitor/?j=<JSON + base64url>            ← 압축 미지원 폴백
     …/asset-monitor/#s=<JSON + base64url>            ← 예전 v1·v2 링크(계속 읽는다)
   해시(#)가 아니라 쿼리(?z=)에 싣는 이유: 짧은 주소 서비스가 # 뒤를 잘라 버리는 곳이 있어도
   ?z= 는 언제나 목적지까지 그대로 전달된다.

   이 파일은 화면을 그리기 전 <head> 에서 먼저 읽히고, 그 자리에서 압축을 풀어
   localStorage 에 넣는다(동기). 그래서 압축 해제는 브라우저 API 가 아니라 아래 inflate 로 한다. */
(function (root) {
  "use strict";

  /* ───────── base64url ───────── */
  var B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

  function bytesToB64u(b) {
    var s = "", n = b.length, i, v;
    for (i = 0; i + 2 < n; i += 3) {
      v = (b[i] << 16) | (b[i + 1] << 8) | b[i + 2];
      s += B64.charAt((v >>> 18) & 63) + B64.charAt((v >>> 12) & 63) +
           B64.charAt((v >>> 6) & 63) + B64.charAt(v & 63);
    }
    if (n - i === 1) {
      v = b[i] << 16;
      s += B64.charAt((v >>> 18) & 63) + B64.charAt((v >>> 12) & 63);
    } else if (n - i === 2) {
      v = (b[i] << 16) | (b[i + 1] << 8);
      s += B64.charAt((v >>> 18) & 63) + B64.charAt((v >>> 12) & 63) + B64.charAt((v >>> 6) & 63);
    }
    return s;
  }

  function b64uToBytes(s) {
    s = String(s).replace(/-/g, "+").replace(/_/g, "/").replace(/[^A-Za-z0-9+/]/g, "");
    while (s.length % 4) s += "=";
    var bin = atob(s), n = bin.length, out = new Uint8Array(n), i;
    for (i = 0; i < n; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  var TE = (typeof TextEncoder === "function") ? new TextEncoder() : null;
  var TD = (typeof TextDecoder === "function") ? new TextDecoder() : null;

  function utf8(s) {
    if (TE) return TE.encode(s);
    var esc = unescape(encodeURIComponent(s)), b = new Uint8Array(esc.length), i;
    for (i = 0; i < esc.length; i++) b[i] = esc.charCodeAt(i);
    return b;
  }
  function unutf8(b) {
    if (TD) return TD.decode(b);
    var s = "", i;
    for (i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return decodeURIComponent(escape(s));
  }

  /* ───────── 압축 (deflate-raw) ───────── */
  function deflateRaw(bytes) {
    return new Promise(function (res, rej) {
      if (typeof CompressionStream !== "function") { rej(new Error("no CompressionStream")); return; }
      var cs;
      try { cs = new CompressionStream("deflate-raw"); }
      catch (e) { rej(e); return; }
      try {
        var w = cs.writable.getWriter();
        w.write(bytes).then(function () { return w.close(); }).catch(function () {});
      } catch (e) { rej(e); return; }
      new Response(cs.readable).arrayBuffer().then(function (ab) {
        res(new Uint8Array(ab));
      }, rej);
    });
  }

  /* ───────── 압축 해제 (deflate-raw · 동기) ─────────
     RFC 1951 을 그대로 구현한 작은 inflate 다(puff 방식). 화면을 그리기 전에
     동기로 풀어야 해서 DecompressionStream(비동기)을 쓸 수 없다. */
  var LBASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59,
               67, 83, 99, 115, 131, 163, 195, 227, 258];
  var LEXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  var DBASE = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769,
               1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
  var DEXTRA = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  var CL_ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];

  function buildTree(lens) {
    var counts = new Array(16), offs = new Array(16), syms = new Array(lens.length), i;
    for (i = 0; i < 16; i++) counts[i] = 0;
    for (i = 0; i < lens.length; i++) counts[lens[i]]++;
    counts[0] = 0;
    offs[0] = 0;
    for (i = 1; i < 16; i++) offs[i] = offs[i - 1] + counts[i - 1];
    for (i = 0; i < lens.length; i++) if (lens[i]) syms[offs[lens[i]]++] = i;
    return { counts: counts, syms: syms };
  }

  var FIXED_LIT = (function () {
    var l = new Uint8Array(288), i;
    for (i = 0; i < 144; i++) l[i] = 8;
    for (; i < 256; i++) l[i] = 9;
    for (; i < 280; i++) l[i] = 7;
    for (; i < 288; i++) l[i] = 8;
    return buildTree(l);
  })();
  var FIXED_DIST = (function () {
    var l = new Uint8Array(30), i;
    for (i = 0; i < 30; i++) l[i] = 5;
    return buildTree(l);
  })();

  function inflateRaw(src) {
    var pos = 0, bitbuf = 0, bitcnt = 0;
    function bits(n) {
      while (bitcnt < n) {
        if (pos >= src.length) throw new Error("eof");
        bitbuf |= (src[pos++] & 255) << bitcnt;
        bitcnt += 8;
      }
      var v = bitbuf & ((1 << n) - 1);
      bitbuf >>>= n;
      bitcnt -= n;
      return v;
    }
    function dec(t) {
      var code = 0, first = 0, index = 0, len, count;
      for (len = 1; len < 16; len++) {
        code |= bits(1);
        count = t.counts[len];
        if (code - first < count) return t.syms[index + code - first];
        index += count;
        first = (first + count) << 1;
        code <<= 1;
      }
      throw new Error("bad huffman code");
    }

    var out = new Uint8Array(Math.max(256, src.length * 5)), olen = 0;
    function need(n) {
      if (olen + n <= out.length) return;
      var grow = Math.max(out.length * 2, olen + n), nb = new Uint8Array(grow);
      nb.set(out.subarray(0, olen));
      out = nb;
    }

    var final = 0;
    do {
      final = bits(1);
      var type = bits(2);
      if (type === 0) {
        bitbuf = 0; bitcnt = 0;                       // 바이트 경계로 맞춘다
        var len0 = src[pos] | (src[pos + 1] << 8);
        pos += 4;
        need(len0);
        for (var k = 0; k < len0; k++) out[olen++] = src[pos++];
      } else {
        var lit, dist, i;
        if (type === 1) { lit = FIXED_LIT; dist = FIXED_DIST; }
        else if (type === 2) {
          var hlit = bits(5) + 257, hdist = bits(5) + 1, hclen = bits(4) + 4;
          var cl = new Uint8Array(19);
          for (i = 0; i < hclen; i++) cl[CL_ORDER[i]] = bits(3);
          var ct = buildTree(cl);
          var lens = new Uint8Array(hlit + hdist), n = 0;
          while (n < hlit + hdist) {
            var sym = dec(ct), rep = 0, val = 0;
            if (sym < 16) { lens[n++] = sym; continue; }
            if (sym === 16) {
              if (!n) throw new Error("bad repeat");
              val = lens[n - 1];
              rep = 3 + bits(2);
            } else if (sym === 17) rep = 3 + bits(3);
            else rep = 11 + bits(7);
            while (rep-- > 0 && n < hlit + hdist) lens[n++] = val;
          }
          lit = buildTree(lens.subarray(0, hlit));
          dist = buildTree(lens.subarray(hlit, hlit + hdist));
        } else throw new Error("bad block type");

        for (;;) {
          var s = dec(lit);
          if (s < 256) { need(1); out[olen++] = s; continue; }
          if (s === 256) break;
          s -= 257;
          if (s >= LBASE.length) throw new Error("bad length");
          var l2 = LBASE[s] + bits(LEXTRA[s]);
          var ds = dec(dist);
          if (ds >= DBASE.length) throw new Error("bad distance");
          var d2 = DBASE[ds] + bits(DEXTRA[ds]);
          need(l2);
          var from = olen - d2;
          if (from < 0) throw new Error("bad distance back");
          for (var q = 0; q < l2; q++) out[olen++] = out[from + q];
        }
      }
    } while (!final);
    return out.subarray(0, olen);
  }

  /* ───────── 직접 추가 종목 필드 접기 ───────── */
  var CKEY = {
    custom: "C", name: "N", tag: "G", mkt: "M", cat: "K", dec: "D", cur: "U", chgLabel: "L",
    hl: "H", okx: "O", inv: "I", nvCode: "V", nvIdx: "X", te: "E", yahoo: "Y", histSym: "S",
    ath: "A", athDate: "AD", src: "R", sym: "SY", nxt: "NX", yhV: "YV",
    fxSym: "FX", ss: "SS", teDay: "TD", nv: "NV", kp: "KP", suf: "SF", ext: "EX", nvw: "NW",
    liveName: "LN", preName: "PN", aftName: "AN", dual: "DU"
  };
  var RKEY = {};
  (function () { for (var k in CKEY) if (Object.prototype.hasOwnProperty.call(CKEY, k)) RKEY[CKEY[k]] = k; })();

  /* 그 종류에서 규칙적으로 정해지는 값 — 실제 값이 같으면 싣지 않고, 받는 쪽이 되살린다.
     p 는 이미 키를 접은 상태다. */
  function typeDefaults(p) {
    var m = p.M;
    if (m === "xyz") return { G: "xyz", L: "24h", D: 2, U: "$" };
    if (m === "okx") return { G: "OKX", L: "24h", D: 2, U: "$" };
    /* 네이버 증권으로 넣은 국내 종목·지수(코드 V 가 있음): 분류·자릿수·통화·등락 기준이 규칙대로다.
       mkt(M)는 어느 쪽인지 가리는 열쇠라 빼지 않는다. 예전 링크(M 없이 만든 것)는 V 로 알아본다. */
    if (p.V && (m === "kr" || !m)) {
      var isIdx = !!p.X, d = { K: isIdx ? "idx" : "stock", D: isIdx ? 2 : 0, U: "", L: "전일", R: "nst", NX: !isIdx };
      if (m !== "kr") d.M = "kr";
      return d;
    }
    return null;
  }

  /* id 는 대개 넣은 경로에서 규칙대로 만들어진다 — 그대로 다시 만들 수 있으면 싣지 않는다 */
  var RND = 0;
  function deriveId(p) {
    if (p.V && !p.O) return "n:" + p.V;
    if (p.O) return "o:" + String(p.O).replace(/[^A-Z0-9]/gi, "");
    if (p.H && p.N) return "h:" + p.N;
    if (p.I) return "i:" + p.I;
    if (p.E) return "t:" + String(p.E).replace(/[^A-Z0-9]/g, "");
    if (p.S) return "c:" + String(p.S).replace(/[^A-Z0-9._=-]/g, "") + "." +
                        (Date.now() + (RND++)).toString(36);
    return null;
  }

  function packOne(c) {
    var q = {}, k, v, o = {};
    for (k in c) if (Object.prototype.hasOwnProperty.call(c, k)) q[CKEY[k] || k] = c[k];
    var t = typeDefaults(q);
    for (k in c) {
      if (!Object.prototype.hasOwnProperty.call(c, k)) continue;
      if (k === "custom") continue;                       // 항상 true — 받는 쪽이 넣는다
      v = c[k];
      if (v === false || v === null || v === undefined) continue;   // 없는 것과 같다
      var key = CKEY[k] || k;
      if (t && Object.prototype.hasOwnProperty.call(t, key) && t[key] === v) continue;
      o[key] = v;
    }
    if (o.id) {
      var d = deriveId(o);
      if (d && d === o.id) delete o.id;
    }
    return o;
  }

  function unpackOne(p) {
    var o = {}, k;
    for (k in p) {
      if (!Object.prototype.hasOwnProperty.call(p, k)) continue;
      o[RKEY[k] || k] = p[k];
    }
    var t = typeDefaults(p);
    if (t) for (k in t) if (Object.prototype.hasOwnProperty.call(t, k) && !Object.prototype.hasOwnProperty.call(p, k)) o[RKEY[k]] = t[k];
    if (!o.id) { var d = deriveId(p); if (d) o.id = d; }
    o.custom = true;
    return o;
  }

  var B36 = "0123456789abcdefghijklmnopqrstuvwxyz";
  function b36(n) {
    if (n < 0) return "0";
    var s = "";
    do { s = B36.charAt(n % 36) + s; n = Math.floor(n / 36); } while (n > 0);
    return s;
  }
  function pad2(s) { return s.length < 2 ? "0" + s : s; }
  function ub36(s) {
    var n = 0, i, c;
    for (i = 0; i < s.length; i++) {
      c = B36.indexOf(s.charAt(i));
      if (c < 0) return -1;
      n = n * 36 + c;
    }
    return n;
  }

  /* 기본 설정 — 받는 쪽이 아무것도 싣지 않은 항목에 쓰는 값 */
  var DEF = { tf: "1mo", miv: 5, theme: "night", flash: 1, auto: 1, cycle: 2000,
              spread: { warn: 80, risk: 140, panic: 175 } };   // FR vs DE 10Y 상태 기준(bp)
  var TFS = ["1mo", "1wk", "1d", "m1", "m5", "m10", "m30"];
  var MIVS = [1, 5, 10, 30];
  var CYCS = [2000, 5000, 10000, 30000];

  /* ───────── 싣기 ─────────
     st = {defs:[기본 종목 id…], order:[id…], custom:[정의…], deleted:[id…],
           tf, miv, theme, flash, auto, cycle}  →  v3 객체 */
  function pack(st) {
    var defs = st.defs || [], custom = st.custom || [], i;
    var idx = {}, cidx = {}, out = { v: 3 };
    for (i = 0; i < defs.length; i++) idx[defs[i]] = i;
    for (i = 0; i < custom.length; i++) if (custom[i] && custom[i].id) cidx[custom[i].id] = i;

    var del = {}, deleted = [];
    for (i = 0; i < (st.deleted || []).length; i++) {
      var did = st.deleted[i];
      if (idx[did] !== undefined && !del[did]) { del[did] = 1; deleted.push(did); }
    }

    /* 기본 순서 = 살아 있는 기본 종목(정의 순서) + 직접 추가 종목(추가한 순서) */
    var base = [], j;
    for (i = 0; i < defs.length; i++) if (!del[defs[i]]) base.push(defs[i]);
    var custIds = [];
    for (i = 0; i < custom.length; i++) if (custom[i] && custom[i].id && !del[custom[i].id]) custIds.push(custom[i].id);

    /* 화면 순서 — 모르는 id 는 버리고, 빠진 종목은 기본 자리에 채워 넣는다 */
    var seen = {}, oo = [];
    var src = st.order || [];
    for (i = 0; i < src.length; i++) {
      var id = src[i];
      if (seen[id]) continue;
      if (idx[id] === undefined && cidx[id] === undefined) continue;
      if (idx[id] !== undefined && del[id]) continue;
      seen[id] = 1; oo.push(id);
    }
    var baseSeq = base.concat(custIds), k;
    for (k = 0; k < baseSeq.length; k++) if (!seen[baseSeq[k]]) { seen[baseSeq[k]] = 1; oo.push(baseSeq[k]); }

    if (oo.join(",") !== baseSeq.join(",")) {
      /* 순서는 '앞 항목과의 차이'를 두 글자(base36)로 이어 붙인다 — 67종도 134자면 끝난다.
         기본 종목은 0.. 의 자리 번호, 직접 추가 종목은 -(번호+1) 로 적는다. */
      var prev = 0, code = "", ok = true;
      for (i = 0; i < oo.length; i++) {
        var n = (idx[oo[i]] !== undefined) ? idx[oo[i]] : -(cidx[oo[i]] + 1);
        var dd0 = n - prev;
        if (dd0 + 64 < 0 || dd0 + 64 >= 36 * 36) { ok = false; break; }
        code += pad2(b36(dd0 + 64));
        prev = n;
      }
      if (ok) out.o = code;
      else {
        var tok = [];
        for (i = 0; i < oo.length; i++) {
          if (idx[oo[i]] !== undefined) tok.push(b36(idx[oo[i]]));
          else tok.push("~" + b36(cidx[oo[i]]));
        }
        out.o = tok.join(",");
      }
    } else if (deleted.length) {
      var dd = [];
      for (i = 0; i < deleted.length; i++) dd.push(b36(idx[deleted[i]]));
      out.d = dd.join(",");
    }

    if (custom.length) {
      var cc = [];
      for (i = 0; i < custom.length; i++) {
        var c = custom[i];
        if (!c || !c.id || !c.name) continue;
        cc.push(packOne(c));
      }
      if (cc.length) out.c = cc;
    }

    if (st.tf && st.tf !== DEF.tf) out.t = st.tf;
    if (Number(st.miv) !== DEF.miv) out.m = Number(st.miv);
    if (st.theme === "day") out.th = "day";
    if (!st.flash) out.fl = 0;
    if (!st.auto) out.au = 0;
    if (Number(st.cycle) !== DEF.cycle) out.cy = Number(st.cycle);
    /* FR vs DE 10Y 상태 기준(bp) — 기본값(80·140·175)과 다를 때만 싣는다 */
    if (st.spread && typeof st.spread === "object") {
      var sW = Number(st.spread.warn), sR = Number(st.spread.risk), sP = Number(st.spread.panic);
      if (isFinite(sW) && isFinite(sR) && isFinite(sP) && sW >= 0 && sW < sR && sR < sP &&
          (sW !== DEF.spread.warn || sR !== DEF.spread.risk || sP !== DEF.spread.panic)) out.sp = [sW, sR, sP];
    }
    return out;
  }

  /* ───────── 풀기 ─────────
     v3 객체 + 기본 종목 id 배열  →  저장할 설정
     order·custom·deleted 가 null 이면 "그 항목은 비운다"는 뜻이다. */
  function unpack(d, defs) {
    if (!d || d.v !== 3) return null;
    defs = defs || [];
    var i, res = {
      theme: (d.th === "day") ? "day" : DEF.theme,
      tf: (typeof d.t === "string" && TFS.indexOf(d.t) >= 0) ? d.t : DEF.tf,
      miv: (MIVS.indexOf(Number(d.m)) >= 0) ? Number(d.m) : DEF.miv,
      flash: (d.fl === 0) ? 0 : DEF.flash,
      auto: (d.au === 0) ? 0 : DEF.auto,
      cycle: (CYCS.indexOf(Number(d.cy)) >= 0) ? Number(d.cy) : DEF.cycle,
      spread: null,
      order: null, custom: null, deleted: null
    };
    if (Array.isArray(d.sp) && d.sp.length === 3) {
      var spW = Number(d.sp[0]), spR = Number(d.sp[1]), spP = Number(d.sp[2]);
      if (isFinite(spW) && isFinite(spR) && isFinite(spP) && spW >= 0 && spW < spR && spR < spP)
        res.spread = { warn: spW, risk: spR, panic: spP };
    }

    var idx = {};
    for (i = 0; i < defs.length; i++) idx[defs[i]] = i;

    var custom = null;
    if (Array.isArray(d.c)) {
      custom = [];
      for (i = 0; i < d.c.length; i++) {
        var c = (d.c[i] && typeof d.c[i] === "object") ? unpackOne(d.c[i]) : null;
        if (c && c.id && c.name) custom.push(c);
      }
      if (!custom.length) custom = [];
    }
    res.custom = custom;

    var deleted = null;
    if (typeof d.o === "string" && d.o.length) {
      var nums = [], n0 = 0, okSeq = true, j;
      if (d.o.indexOf(",") >= 0) {                        // 예전 방식(자리 번호 목록)
        var toks = d.o.split(",");
        for (i = 0; i < toks.length; i++) {
          var tk = toks[i];
          if (!tk) continue;
          if (tk.charAt(0) === "~") nums.push(-(ub36(tk.slice(1)) + 1));
          else nums.push(ub36(tk));
        }
      } else {                                           // 차이 두 글자
        if (d.o.length % 2) okSeq = false;
        for (i = 0; okSeq && i + 1 < d.o.length; i += 2) {
          var dv = ub36(d.o.substr(i, 2));
          if (dv < 0) { okSeq = false; break; }
          n0 += dv - 64;
          nums.push(n0);
        }
      }
      var order = [], used = {};
      for (i = 0; okSeq && i < nums.length; i++) {
        var nv = nums[i];
        if (nv >= 0) {
          if (nv < defs.length && !used[nv]) { used[nv] = 1; order.push(defs[nv]); }
        } else {
          j = -nv - 1;
          if (custom && j >= 0 && j < custom.length && !used["~" + j]) {
            used["~" + j] = 1; order.push(custom[j].id);
          }
        }
      }
      res.order = order;
      /* 순서에 없는 기본 종목 = 삭제한 종목 */
      deleted = [];
      for (i = 0; i < defs.length; i++) if (!used[i]) deleted.push(defs[i]);
      res.deleted = deleted.length ? deleted : [];
    } else if (typeof d.d === "string" && d.d.length) {
      deleted = [];
      var ds = d.d.split(",");
      for (i = 0; i < ds.length; i++) {
        var dd = ub36(ds[i]);
        if (dd >= 0 && dd < defs.length) deleted.push(defs[dd]);
      }
      res.deleted = deleted;
    }
    return res;
  }

  /* ───────── 주소로 만들고 읽기 ───────── */
  function encodeZ(obj) {
    return deflateRaw(utf8(JSON.stringify(obj))).then(bytesToB64u);
  }
  function encodeJ(obj) {
    return bytesToB64u(utf8(JSON.stringify(obj)));
  }
  function decodeZ(s) {
    return JSON.parse(unutf8(inflateRaw(b64uToBytes(s))));
  }
  function decodeJ(s) {
    return JSON.parse(unutf8(b64uToBytes(s)));
  }

  var API = {
    pack: pack, unpack: unpack,
    packOne: packOne, unpackOne: unpackOne,
    encodeZ: encodeZ, encodeJ: encodeJ, decodeZ: decodeZ, decodeJ: decodeJ,
    inflateRaw: inflateRaw, deflateRaw: deflateRaw,
    b64u: bytesToB64u, unb64u: b64uToBytes, utf8: utf8, unutf8: unutf8,
    hasCompression: (typeof CompressionStream === "function"),
    DEF: DEF
  };

  root.AMCodec = API;
  if (typeof module === "object" && module.exports) module.exports = API;
})(typeof window !== "undefined" ? window : this);
