// /dp trên iPhone cũ: Chromium thật, giả Safari đời cũ bằng cách bỏ đi những thứ Safari đó chưa có. Phần không cần trình duyệt ở
// tests/may_cu_check.py. Trang là bản thật, máy chủ và câu trả lời mẫu ở tests/may_cu_server.py.
//
//   noi      iOS 13 – 14.4 (chưa có inset, gap của flex, aspect-ratio): hộp thoại phủ kín màn, nằm trọn trong màn và chạm được;
//            hướng dẫn, ảnh phóng to, nền trang phủ đúng chỗ; ô ảnh vẫn vuông
//   khe      … mọi màn ở 390, 320 (iPhone SE đời đầu), 1024 px (iPad ngang): hai ô liền nhau không dính nhau, không tràn ngang
//            hơn máy mới
//   capnhat  iOS dưới 16.4 (chưa có import map): cập nhật xong thì lần mở ĐẦU đã là bản mới, từ shell tới lib/, components/, CSS;
//            chưa cập nhật gì thì mở lại không tải lại tệp nào; tab mở từ trước lần cập nhật vẫn chạy
//   quacu    iOS dưới 13.4 không đọc được mã của portal: báo đúng lý do, không bảo tải lại
//
//     node tests/may_cu_ui.mjs              (Chromium + Playwright có sẵn; không có thì BỎ QUA. Thoát 0 = đạt)
//     MAY_CU_NHOM=noi,khe node tests/…      chỉ chạy các nhóm đó (dùng khi thử phá)
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const CHON = (process.env.MAY_CU_NHOM || "").split(",").filter(Boolean);
const J = (x) => JSON.stringify(x);
const ngu = (ms) => new Promise((r) => setTimeout(r, ms));
let hong = 0;
const ok = (dk, ten, ct = "") => {
  if (!dk) hong += 1;
  console.log(`${dk ? "PASS" : "FAIL"} ${ten}${ct !== "" && !dk ? ` — ${String(ct).slice(0, 1200)}` : ""}`);
};

const PW = "/opt/node22/lib/node_modules/playwright/index.js";
if (!existsSync(PW)) {
  console.log("KẾT QUẢ: BỎ QUA — máy này không có Playwright, KHÔNG kết luận gì");
  process.exit(0);
}
const { chromium } = createRequire(import.meta.url)(PW);
const CHROME = existsSync("/opt/pw-browsers/chromium") ? { executablePath: "/opt/pw-browsers/chromium" } : {};

// ── Máy chủ trên BẢN CHÉP của app: nhóm capnhat sửa mã ngay trong đó ──
const TAM = mkdtempSync(join(tmpdir(), "salep-maycu-"));
const mayChu = [];
process.on("exit", () => {
  mayChu.forEach((p) => p.kill());
  rmSync(TAM, { recursive: true, force: true });
});
["SIGINT", "SIGTERM"].forEach((s) => process.on(s, () => process.exit(1)));
/** Bật máy chủ trên thư mục `app` (cổng 0: tự chọn) → { p, goc }. */
function bat(app, cong) {
  const p = spawn("python3", ["-B", join(app, "tests/may_cu_server.py"), String(cong)], { stdio: ["ignore", "pipe", "pipe"] });
  mayChu.push(p);
  let log = "";
  p.stderr.on("data", (d) => (log += d));
  return new Promise((xong, loi) => {
    p.stdout.on("data", (d) => {
      const m = /http:\/\/127\.0\.0\.1:\d+/.exec((log += d));
      if (m) xong({ p, goc: m[0] });
    });
    p.on("exit", () => loi(new Error(`máy chủ thử dừng — ${log.slice(-600)}`)));
  });
}
async function moMayChu(ten) {
  const app = join(TAM, ten);
  ["salep", "tests"].forEach((d) => cpSync(join(REPO, d), join(app, d), { recursive: true, filter: (t) => !t.includes("__pycache__") }));
  const { p, goc } = await bat(app, 0);
  /** Như `bench restart`: mã Python nạp lại, địa chỉ giữ nguyên. */
  const khoiDongLai = async () => {
    p.kill();
    await new Promise((r) => p.on("exit", r));
    await bat(app, new URL(goc).port);
  };
  return { goc, app, khoiDongLai };
}

// ── Safari cũ ──
/** CSS như Safari dưới 14.5 đọc: khối @supports not dành cho máy cũ thì có hiệu lực; khai báo máy đó không hiểu thì bỏ. */
const cssCu = (s) =>
  s
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/@supports (not )?\((?:margin-inline: 0|overflow-wrap: anywhere|aspect-ratio: 1)\)/g, (_, khong) => `@supports (color: ${khong ? "red" : "khong-co"})`)
    .replace(
      /(?<=[{;]\s*)(?:inset(?:-inline|-block)?\s*:[^;}]*|aspect-ratio\s*:[^;}]*|overflow-wrap:\s*anywhere|appearance\s*:[^;}]*|[\w-]+\s*:[^;{}]*\d[dsl]v[hw]\b[^;}]*);?/g,
      ""
    );

/** Chạy trước mọi mã của trang: khung flex nào hiện ra cũng bị gỡ gap (khung lưới thì không: máy đó hiểu), nhớ lại khe định đặt. */
const mayCu = () => {
  window.__khe = new Map();
  const go = () => {
    if (!document.head) return;
    if (!document.getElementById("bo-gap")) {
      const st = document.createElement("style");
      st.id = "bo-gap";
      st.textContent = "[data-bo-gap] { row-gap: 0 !important; column-gap: 0 !important; }";
      document.head.append(st);
    }
    document.querySelectorAll("body *:not([data-bo-gap])").forEach((e) => {
      const s = getComputedStyle(e);
      if (!/flex/.test(s.display) || !(parseFloat(s.rowGap) || parseFloat(s.columnGap))) return;
      window.__khe.set(e, [parseFloat(s.rowGap) || 0, parseFloat(s.columnGap) || 0]);
      e.setAttribute("data-bo-gap", "");
    });
  };
  new MutationObserver(go).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ["class", "hidden"] });
  window.addEventListener("load", go);
};
/** Các cặp ô liền nhau mà dính nhau, trong những khung flex có đặt khe từ 4px. */
const doKhe = () => {
  /** Phần nhìn thấy của một ô. Khung tự xuống dòng, không nền không viền: chỉ là khoảng các ô con của nó chiếm (ô con mang sẵn
   *  lề). Biểu tượng: lề trong của nó cũng là chỗ trống. */
  const hop = (n) => {
    if (n.nodeType !== 1) {
      const r = document.createRange();
      r.selectNodeContents(n);
      return r.getBoundingClientRect();
    }
    const s = getComputedStyle(n);
    const r = n.getBoundingClientRect();
    if (n.tagName === "I") {
      const [left, right] = [r.left + parseFloat(s.paddingLeft), r.right - parseFloat(s.paddingRight)];
      return { left, right, top: r.top, bottom: r.bottom, width: r.width, height: r.height };
    }
    if (!/flex/.test(s.display) || s.flexWrap === "nowrap" || s.borderTopStyle !== "none" || s.backgroundColor !== "rgba(0, 0, 0, 0)") return r;
    const con = [...n.children].map(hop).filter((c) => c.width && c.height);
    if (!con.length) return r;
    const [left, top] = ["left", "top"].map((k) => Math.min(...con.map((c) => c[k])));
    const [right, bottom] = ["right", "bottom"].map((k) => Math.max(...con.map((c) => c[k])));
    return { left, top, right, bottom, width: right - left, height: bottom - top };
  };
  const hien = (n) =>
    n.nodeType === 3
      ? n.data.trim()
      : n.nodeType === 1 && getComputedStyle(n).display !== "none" && !/absolute|fixed|sticky/.test(getComputedStyle(n).position);
  const ten = (n) => (n.nodeType === 3 ? `"${n.data.trim().slice(0, 14)}"` : `${n.tagName.toLowerCase()}.${n.className}`);
  const thuTu = (n) => (n.nodeType === 1 ? Number(getComputedStyle(n).order) : 0); // xếp theo thứ tự hiện ra, không theo HTML
  const dinh = new Set();
  let cap = 0;
  [...window.__khe].forEach(([e, [dong, ngangGap]]) => {
    const s = getComputedStyle(e);
    const cot = /column/.test(s.flexDirection);
    if (!e.isConnected || !e.getClientRects().length || !/flex/.test(s.display) || (cot ? dong : ngangGap) < 4) return;
    const con = [...e.childNodes]
      .filter(hien)
      .sort((a, b) => thuTu(a) - thuTu(b))
      .map((n) => [n, hop(n)])
      .filter(([, r]) => r.width && r.height);
    for (let i = 1; i < con.length; i += 1) {
      const [a, x] = con[i - 1];
      const [b, y] = con[i];
      const ngang = !cot && y.top < x.bottom - 1 && y.left >= x.left;
      if (!cot && !ngang && dong < 4) continue; // đã xuống dòng, mà khung này không đặt khe giữa hai dòng
      cap += 1;
      if ((ngang ? y.left - x.right : y.top - x.bottom) < 3) dinh.add(`${e.className || e.tagName}: ${ten(a)} | ${ten(b)}`);
    }
  });
  return { dinh: [...dinh], cap, tran: document.documentElement.scrollWidth - innerWidth };
};

let trinhDuyet;
/** Mở #<man> bằng tài khoản `u`. cu: như Safari dưới 14.5. huongDan: để hướng dẫn lần đầu tự mở. */
async function mo(goc, man, { u = "chu@x", rong = 390, cao = 664, cu = true, huongDan = false, truoc = null, cho = true } = {}) {
  const ctx = await trinhDuyet.newContext({ viewport: { width: rong, height: cao }, isMobile: true, hasTouch: true });
  ctx.setDefaultTimeout(15000);
  const p = await ctx.newPage();
  const loi = [];
  p.on("pageerror", (e) => loi.push(e.message));
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1[:/])/, (r) => r.abort());
  if (!huongDan) await ctx.addInitScript(() => localStorage.setItem("dp_guide_seen", "1"));
  if (cu) {
    await ctx.addInitScript(mayCu);
    await ctx.route(
      (x) => x.href.startsWith(goc) && x.pathname.endsWith(".css"),
      async (r) => {
        const t = await r.fetch();
        await r.fulfill({ response: t, body: cssCu(await t.text()) });
      }
    );
  }
  if (truoc) await truoc(p);
  await p.goto(`${goc}/dp?u=${u}#${man}`);
  if (cho) await veXong(p);
  return { ctx, p, loi };
}
/** Chờ màn vẽ xong: không còn khung xám chờ tải. */
async function veXong(p) {
  await p.waitForFunction(() => document.querySelector("#dp-view > *") && !document.querySelector(".dp-skeleton"));
  await ngu(200);
}
async function bam(p, ds) {
  for (const s of ds) {
    await p.locator(s).first().evaluate((e) => e.click());
    await ngu(60);
  }
}

// ── noi ──
/** Nền phủ kín màn; bảng nằm trọn trong màn; nút nào trong bảng (đầu bảng, rồi cuộn xuống cuối bảng) cũng chạm trúng chính nó. */
const xemHop = ([selNen, selBang]) => {
  const hop = (e) => {
    const r = e.getBoundingClientRect();
    return [r.left, r.top, r.right, r.bottom].map(Math.round);
  };
  const nen = document.querySelector(selNen);
  const bang = nen && nen.querySelector(selBang);
  if (!bang || !nen.getClientRects().length) return { loi: "không có hộp thoại" };
  const [l, t, r, b] = hop(bang);
  const thay = new Set();
  const truot = [];
  const cuon = [...bang.querySelectorAll("*")].filter((e) => /auto|scroll/.test(getComputedStyle(e).overflowY)); // thân bảng, danh sách trong thân
  [1e6, 0].forEach((y) => {
    cuon.forEach((e) => (e.scrollTop = y));
    bang.querySelectorAll("button").forEach((e) => {
      const o = hop(e);
      const [x, giua] = [(o[0] + o[2]) / 2, (o[1] + o[3]) / 2];
      const khung = [bang, ...cuon].filter((c) => c.contains(e)).map(hop);
      if (o[3] === o[1] || khung.some(([, tren, , duoi]) => giua <= tren || giua >= duoi)) return; // đang nằm ngoài phần thấy được
      if (khung.every(([, tren, , duoi]) => o[1] >= tren && o[3] <= duoi)) thay.add(e); // chỉ đếm nút hiện trọn
      if (!e.contains(document.elementFromPoint(x, giua))) truot.push(e.textContent.trim().slice(0, 30) || e.className);
    });
  });
  return {
    nen: hop(nen).join() === [0, 0, innerWidth, innerHeight].join(),
    trong: l >= 0 && t >= 0 && r <= innerWidth && b <= innerHeight && r - l > Math.min(innerWidth * 0.7, 350) && b - t > 80,
    nut: thay.size,
    truot,
    hop: [hop(nen), [l, t, r, b]],
  };
};
const dungHop = (k, it) => !k.loi && k.nen && k.trong && k.nut >= it && !k.truot.length;
/** Ô ảnh: vuông, ảnh phủ kín ô (nút "Chụp ảnh" cũng là một ô). */
const xemO = () => {
  const lech = [];
  const ds = [...document.querySelectorAll(".dp-photo-cell, .dp-photo-add, .dp-visit-cell, .dp-pay-thumb")].filter((e) => e.getClientRects().length);
  ds.forEach((e) => {
    const r = e.getBoundingClientRect();
    const anh = [...e.querySelectorAll("img")].map((x) => x.getBoundingClientRect());
    if (r.width < 44 || Math.abs(r.width - r.height) > 1 || anh.some((a) => Math.abs(a.width - r.width) > 1 || Math.abs(a.height - r.height) > 1 || Math.abs(a.top - r.top) > 1))
      lech.push([e.className, Math.round(r.width), Math.round(r.height), anh.map((a) => [Math.round(a.width), Math.round(a.height)])]);
  });
  return { so: ds.length, lech };
};
const SHEET = ["#dp-modal-mount.dp-show", ".dp-modal-content"];
const HOP = [ // tên, màn, bấm gì để mở, [nền, bảng], bấm gì để đóng, ít nhất mấy nút, ít nhất mấy cặp ô
  ["Chọn mùa giao diện", "/", ["[data-season]"], SHEET, '[data-season-pick="summer"]', 4, 10],
  ["Hướng dẫn (tự mở lần đầu)", "/", ["[data-guide-next]"], ["#dp-guide", ".dp-guide-card"], "[data-guide-skip]", 3, 10],
  ["chi tiết điểm bán", "/npp?t=points", ['[data-row="DTB-4"]'], SHEET, "[data-sheet-close]", 4, 10],
  ["Gán nhân viên", "/npp?t=points", ["[data-multi]", '[data-row="DTB-1"]', '[data-bulk-act="assign"]', "#dp-modal-mount [data-pick]"], SHEET, "[data-sheet-close]", 4, 20],
  ["Nghỉ việc", "/npp/staff/NV-002?t=points", ['[data-act="offboard"]', "#dp-modal-mount [data-pick]"], SHEET, "[data-sheet-close]", 3, 20],
  ["Trả thưởng", "/participations/LTG-4", ['[data-pay-act="edit"]'], SHEET, "[data-sheet-close]", 6, 20],
];
async function nhomNoi({ goc }, rong, cao) {
  const tag = `[iOS 13 – 14.4, ${rong} × ${cao}]`;
  const viec = HOP.slice();
  await Promise.all([0, 1].map(async () => {
    for (let v = viec.shift(); v; v = viec.shift()) {
      const [ten, man, mon, sel, dong, it, itCap] = v;
      const { ctx, p, loi } = await mo(goc, man, { rong, cao, huongDan: sel[0] === "#dp-guide" });
      await bam(p, mon);
      await p.waitForSelector(sel.join(" ")).catch(() => {});
      await ngu(400); // hộp thoại trượt vào xong mới đo
      let k = await p.evaluate(xemHop, sel);
      ok(dungHop(k, it), `${tag} "${ten}": nền phủ kín, bảng nằm trọn trong màn hình, chạm được`, J(k));
      k = await p.evaluate(doKhe);
      ok(!k.dinh.length && k.cap >= itCap, `${tag} … các ô không dính nhau`, J(k));
      if (ten === "Trả thưởng") {
        k = await p.evaluate(() => {
          const r = document.querySelector(".dp-pay-rm").getBoundingClientRect();
          return [[r.left - 4, r.top + 9], [r.right - 9, r.bottom + 4]].map(([x, y]) => document.elementFromPoint(x, y)?.closest("button")?.className);
        });
        ok(k.every((c) => /dp-pay-rm/.test(c)), `${tag} … vùng chạm của nút xoá ảnh rộng hơn phần nhìn thấy`, J(k));
      }
      await bam(p, [dong]);
      k = await p.evaluate(xemHop, sel);
      ok(k.loi === "không có hộp thoại" && !loi.length, `${tag} … bấm đóng thì đóng, không lỗi JS`, J([k, loi]));
      await ctx.close();
    }
  }));
  const { ctx, p } = await mo(goc, "/participations/LTG-4", { rong, cao });
  let k = await p.evaluate(xemO);
  ok(k.so === 11 && !k.lech.length, `${tag} ảnh báo cáo, ảnh đăng ký, ảnh trả thưởng: ô nào cũng vuông, ảnh phủ kín ô`, J(k));
  await bam(p, ["[data-zoom]"]);
  k = await p.evaluate(() => {
    const co = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round); };
    const nen = getComputedStyle(document.getElementById("dp-app"), "::before");
    const [to, anh, chu] = ["#dp-lightbox", "#dp-lightbox-img", "#dp-lightbox-cap"].map((s) => co(document.querySelector(s)));
    return { to, khe: chu[1] - anh[1] - anh[3], tren: document.elementFromPoint(innerWidth / 2, 20).id, nen: [parseFloat(nen.width), parseFloat(nen.height)] };
  });
  ok(J(k.to) === J([0, 0, rong, cao]) && k.tren === "dp-lightbox" && k.khe > 10, `${tag} chạm ảnh thì ảnh to phủ kín màn, chú thích không dính ảnh`, J(k));
  ok(J(k.nen) === J([rong, cao]), `${tag} nền màu mùa của trang phủ kín màn hình`, J(k.nen));
  await ctx.close();
  const sua = await mo(goc, "/participations/LTG-0/edit", { rong, cao });
  k = await sua.p.evaluate(xemO);
  ok(k.so === 5 && !k.lech.length, `${tag} Chỉnh sửa lượt: ô ảnh vuông, kể cả nút "Chụp thêm ảnh"`, J(k));
  await sua.ctx.close();
  const dk = await mo(goc, "/participations/new?point=DTB-1&program=CT-1", { rong, cao });
  k = await dk.p.evaluate(() => {
    const cham = getComputedStyle(document.querySelector(".dp-pick-btn.is-active .dp-pick-dot"), "::after");
    return [cham.width, cham.height].map(parseFloat);
  });
  ok(k[0] === 8 && k[1] === 8, `${tag} Đăng ký: chương trình đang chọn có chấm tròn 8px`, J(k));
  k = await dk.p.evaluate(xemO);
  ok(k.so === 1 && !k.lech.length, `${tag} … chưa có ảnh nào: nút "Bật định vị & chụp ảnh" vẫn vuông`, J(k));
  await dk.ctx.close();
}

// ── khe ──
const MAN = [ // [màn, bấm thêm gì trước khi đo, tài khoản]
  ["/"], ["/points"], ["/points/new", ["[data-submit]", "[data-submit]"]], ["/points/DTB-1"], ["/programs"], ["/programs/CT-1"], ["/participations"],
  ["/participations/new?point=DTB-1&program=CT-1"], ["/participations/LTG-0"], ["/participations/LTG-2"], ["/participations/LTG-8"],
  ["/participations/LTG-1", ["[data-acct]"]], ["/participations/LTG-0/edit"], ["/visits"], ["/profile"], ["/profile", [], "moi@x"],
  ["/npp?t=staff"], ["/npp?t=points&q=Mẫu", ["[data-multi]", '[data-row="DTB-1"]']], ["/npp?t=programs&point=DTB-1&program=CT-1"], ["/npp?t=payouts&program=CT-1"],
  ["/npp/staff/NV-003?t=points"], ["/npp/staff/NV-002?t=parts"], ["/npp/staff/NV-002?t=transfers"],
];
async function nhomKhe({ goc }) {
  const tag = "[iOS 13 – 14.4]";
  const [dinh, tran, loiJs, it] = [{}, {}, [], []];
  let cap = 0;
  const viec = [390, 320, 1024].flatMap((rong) => MAN.map((m) => [m, rong]));
  await Promise.all([0, 1, 2].map(async () => {
    for (let v = viec.shift(); v; v = viec.shift()) {
      const [[m, mon = [], u], rong] = v;
      const { ctx, p, loi } = await mo(goc, m, { rong, u });
      await bam(p, mon);
      const k = await p.evaluate(doKhe);
      const hu = await p.evaluate(() => [...document.querySelectorAll(".dp-empty-title")].map((e) => e.textContent).find((x) => /Không tải được/.test(x)) || "");
      cap += k.cap;
      if (k.dinh.length) dinh[`${m} @${rong}`] = k.dinh;
      if (k.cap < 9) it.push(`${m} @${rong}: ${k.cap}`);
      if (loi.length || hu) loiJs.push(`${m}: ${loi.join(" | ")} ${hu}`);
      await ctx.close();
      if (k.tran <= 0) continue;
      const moi = await mo(goc, m, { rong, u, cu: false }); // tràn: có phải máy mới cũng tràn đúng chừng đó
      await bam(moi.p, mon);
      const t = await moi.p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      if (k.tran > t + 1) tran[`${m} @${rong}`] = [k.tran, t];
      await moi.ctx.close();
    }
  }));
  ok(cap > 1800 && !Object.keys(dinh).length, `${tag} ${MAN.length} màn × ba cỡ máy, ${cap} cặp ô liền nhau: không cặp nào dính nhau`, J([cap, dinh]));
  ok(!it.length && !loiJs.length, `${tag} … màn nào cũng vẽ ra đủ khối để đo, không lỗi JS`, J([it, loiJs]));
  ok(!Object.keys(tran).length, `${tag} … không màn nào tràn ngang hơn máy mới`, J(tran));
}

// ── capnhat ──
// KHÔNG chặn đường nào ở đây: route() của Playwright tắt bộ nhớ đệm HTTP, thứ đang cần thử. Địa chỉ ngoài 127.0.0.1 bị trình
// duyệt từ chối ngay từ bước tìm tên.
const MAN_DAU = ["/npp?t=staff", "views/npp-manage.js"]; // màn mở ra lúc đầu: dùng nhiều lib/, components/ nhất
const MAN_KHAC = ["/visits", "views/visits.js"]; // màn mà tab cũ chưa mở bao giờ
async function nhomCapNhat() {
  const tag = "[không có import map]";
  const { goc, app, khoiDongLai } = await moMayChu("cap-nhat");
  const b = await chromium.launch({ ...CHROME, args: ["--no-sandbox", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"] });
  const ctx = await b.newContext({ viewport: { width: 390, height: 664 }, isMobile: true, hasTouch: true });
  ctx.setDefaultTimeout(15000);
  await ctx.addInitScript(() => localStorage.setItem("dp_guide_seen", "1"));
  const moTab = async () => {
    const M = { p: await ctx.newPage(), loi: [], tep: [] };
    M.p.on("pageerror", (e) => M.loi.push(e.message));
    M.p.on("response", (r) => {
      if (/\.(js|css)(\?|$)/.test(r.url()) && r.url().startsWith(goc)) M.tep.push([r.url().slice(goc.length), r.headers()["cache-control"]]);
    });
    await M.p.goto(`${goc}/dp#${MAN_DAU[0]}`);
    await veXong(M.p).catch(() => {});
    return M;
  };
  /** Trang đang chạy bản nào: dấu bản, các tệp đã tự ghi tên, chữ lấy từ lib/ mới, CSS, băng báo bản cũ, màn báo hỏng. */
  const ban = (M) =>
    M.p.evaluate(() => ({
      dau: window.DP_APP && window.DP_APP.build,
      moi: [...new Set(window.__moi || [])].sort(),
      chu: window.__chuMoi || "",
      css: getComputedStyle(document.documentElement).getPropertyValue("--ban-moi").trim(),
      bang: (document.getElementById("dp-stale-banner") || {}).textContent || "",
      loi: [...document.querySelectorAll(".dp-empty-title")].map((e) => e.textContent).filter((s) => /Không tải được/.test(s)).join(),
    }));
  const taiLai = (M) =>
    M.p.evaluate(() => performance.getEntriesByType("resource").filter((x) => /assets\/.+\.(js|css)/.test(x.name) && x.transferSize > 0).map((x) => new URL(x.name).pathname));
  const suaApp = (tep, ham) => {
    const t = join(app, "salep", tep);
    writeFileSync(t, ham(readFileSync(t, "utf8")));
  };
  const sua = (tep, ham) => suaApp(`public/salep/${tep}`, ham);

  const A = await moTab(); // tab này để mở suốt lần cập nhật
  const banA = await ban(A);
  ok(!!banA.dau && !A.loi.length && !banA.loi && !(await A.p.$('script[type="importmap"]')), `${tag} trình duyệt không có import map vẫn mở được`, J([banA, A.loi]));
  if (!banA.dau) return b.close(); // không mở nổi thì các phép dưới chỉ là chờ hết giờ
  const DAU = /^\/dp-assets\/([0-9a-f]{12})\//;
  ok(A.tep.length > 12 && new Set(A.tep.map(([x]) => (DAU.exec(x) || [0, x])[1])).size === 1, `${tag} mọi tệp ở cùng một địa chỉ mang phiên bản`, J(A.tep.map(([x]) => x)));
  let N = await moTab();
  let lai = await taiLai(N);
  ok(!lai.length && N.tep.length > 12, `${tag} chưa cập nhật gì, mở lại không tải lại tệp nào`, J(lai));
  await N.p.close();

  // Bản mới: màn đang mở dùng một thứ lib/ vừa có thêm (bản cũ của lib/ mà còn nằm trong máy thì màn hỏng ngay)
  const CAN = ["shell.js", MAN_DAU[1], ...["api", "dom", "format", "router", "store"].map((t) => `lib/${t}.js`), ...["guide", "nav", "npp-ui", "sheet", "toast", "xlsx"].map((t) => `components/${t}.js`)].sort();
  [...CAN, MAN_KHAC[1]].forEach((t) => sua(t, (s) => `${s}\n(window.__moi = window.__moi || []).push("${t}");\n`));
  sua("lib/format.js", (s) => `${s}export const CHU_MOI = "chữ của bản mới";\n`);
  sua(MAN_DAU[1], (s) => `import { CHU_MOI } from "../lib/format.js";\n${s}window.__chuMoi = CHU_MOI;\n`);
  sua("shell.css", (s) => `${s}\n:root { --ban-moi: 1; }\n`);
  sua("shell.js", (s) => s.replace(/const BUILD = "[^"]+"/, 'const BUILD = "ban-moi"'));
  suaApp("www/dp.py", (s) => s.replace(/SHELL_BUILD = "[^"]+"/, 'SHELL_BUILD = "ban-moi"'));
  await khoiDongLai();

  N = await moTab();
  let k = await ban(N);
  ok(k.dau === "ban-moi" && J(k.moi) === J(CAN) && k.chu === "chữ của bản mới" && !k.loi && !N.loi.length, `${tag} cập nhật xong, lần mở ĐẦU: shell, lib/, components/, màn đang mở đều là bản mới`, J([k, N.loi]));
  ok(k.css === "1", `${tag} … cả CSS`, J(k));
  await ngu(3200); // trang soát dấu bản sau 3 giây
  k = await ban(N);
  ok(k.bang === "", `${tag} … không có băng báo đang chạy bản cũ`, k.bang);
  await N.p.close();

  // Tab mở từ trước: sang một màn chưa mở bao giờ
  A.tep.length = 0;
  await A.p.evaluate((h) => (window.location.hash = h), MAN_KHAC[0]);
  await A.p.waitForFunction((t) => (window.__moi || []).includes(t), MAN_KHAC[1]).catch(() => {});
  await veXong(A.p).catch(() => {});
  k = await ban(A);
  ok(k.dau === banA.dau && J(k.moi) === J([MAN_KHAC[1]]) && !k.loi && !A.loi.length, `${tag} tab mở từ trước lần cập nhật sang màn chưa mở bao giờ vẫn chạy, tệp của màn đó là bản mới`, J([k, A.loi]));
  ok(A.tep.some(([x]) => x.endsWith(MAN_KHAC[1])) && A.tep.every(([, c]) => c === "no-cache"), `${tag} … tệp đó không bị giữ lại dưới địa chỉ của phiên bản cũ`, J(A.tep));
  N = await moTab();
  lai = await taiLai(N);
  k = await ban(N);
  ok(k.dau === "ban-moi" && !N.loi.length && !lai.length, `${tag} mở lại lần nữa: vẫn bản mới, không tải lại tệp nào`, J([k, lai]));
  await b.close();
}

// ── quacu ──
async function nhomQuaCu({ goc }) {
  /** Trình duyệt không chạy được shell.js. khongHieu: vì chưa có cú pháp đó; không thì vì tệp hỏng. */
  const bang = async (khongHieu) => {
    const { ctx, p } = await mo(goc, "/", { cho: false, truoc: async (t) => {
      await t.route((x) => x.pathname.endsWith("/shell.js"), (r) => r.fulfill({ contentType: "text/javascript", body: "let x = ;" }));
      if (khongHieu)
        await t.addInitScript(() => {
          const F = window.Function;
          window.Function = function Gia(...a) {
            if (/\?\.|\?\?/.test(a.join())) throw new SyntaxError("Unexpected token");
            return new F(...a);
          };
        });
    } });
    const e = await p.waitForSelector("#dp-stale-banner").catch(() => null);
    const kq = e ? await e.evaluate((x) => ({ the: x.tagName, chu: x.textContent, hop: x.getBoundingClientRect().toJSON() })) : { chu: "" };
    await ctx.close();
    return kq;
  };
  const [cu, hu] = await Promise.all([bang(true), bang(false)]);
  ok(cu.chu.includes("iOS 13.4 trở lên") && !/tải lại|đệm/i.test(cu.chu) && cu.the === "DIV" && cu.hop.width === 390, "[iOS dưới 13.4] nói máy quá cũ, cần iOS 13.4; không bảo tải lại", J(cu));
  ok(/bản cũ do bộ nhớ đệm.*tải lại/.test(hu.chu) && !/iOS/.test(hu.chu) && hu.the === "BUTTON", "[máy đọc được mã mà tệp hỏng] vẫn là nút báo bản cũ, bấm để tải lại", J(hu));
}

// ── chạy ──
trinhDuyet = await chromium.launch({ ...CHROME, args: ["--no-sandbox"] });
try {
  const co = (n) => !CHON.length || CHON.includes(n);
  const S = ["noi", "khe", "quacu"].some(co) ? await moMayChu("chung") : null;
  const viec = [
    ...(co("khe") ? [["khe", () => nhomKhe(S)]] : []),
    ...(co("noi") ? [[390, 664], [320, 454], [1024, 690]].map((c) => ["noi", () => nhomNoi(S, ...c)]) : []),
    ...(co("capnhat") ? [["capnhat", nhomCapNhat]] : []),
    ...(co("quacu") ? [["quacu", () => nhomQuaCu(S)]] : []),
  ];
  await Promise.all([0, 1].map(async () => {
    for (let v = viec.shift(); v; v = viec.shift()) {
      const [ten, chay] = v;
      await chay().catch((e) => ok(false, `nhóm ${ten} chạy hết`, e.stack));
    }
  }));
} finally {
  await trinhDuyet.close();
}
console.log(hong ? `KẾT QUẢ: ${hong} FAIL` : "KẾT QUẢ: ĐẠT");
process.exit(hong ? 1 : 0);
