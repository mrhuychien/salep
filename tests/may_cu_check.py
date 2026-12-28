#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/dp trên iPhone cũ — phần không cần trình duyệt (phần mở trang thật ở tests/may_cu_ui.mjs). Không cần bench.

    python3 -B tests/may_cu_check.py         # thoát 0 = đạt

Portal không còn import map: iPhone dưới iOS 16.4 không hiểu, nên cập nhật xong máy đó vẫn chạy tệp cũ trong bộ nhớ đệm.

A. CSS và JS không dùng thứ iOS 13.4 – 15 chưa hiểu mà thiếu là hỏng: `inset` (14.5) thì hộp thoại văng khỏi màn; một bộ chọn
   lạ trong danh sách thì trình duyệt bỏ cả luật; `gap` của khung flex (14.5) thì các ô dính liền nhau; aspect-ratio (15.0)
   thì ô ảnh mất chiều cao; `overflow-wrap: anywhere` (15.4) thì mã dài tràn khỏi ô.
B. Phiên bản nằm trong đường dẫn: import nào cũng tương đối và trỏ tới tệp có thật, không import nào mang ?v= (sinh ra bản thứ
   hai của cùng một module), trang chỉ nạp tệp qua asset_base; mỗi màn khai trong shell.js có đúng một tệp.
C. salep/asset_renderer.py: nội dung, kiểu tệp, thời hạn giữ, 304, 404; phiên bản đổi khi và chỉ khi nội dung đổi; danh sách
   hook trong Redis còn của bản trước thì tự bỏ.
D. get_context thật của www/dp.py đưa đúng asset_base; dấu bản của trang khớp BUILD trong shell.js.
"""
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_gia  # noqa: E402

PUB = os.path.join(asset_gia.APP, "public", "salep")
HTML = os.path.join(asset_gia.APP, "www", "dp.html")
hong = 0


def ok(dk, ten, ct=""):
    global hong
    hong += 0 if dk else 1
    print(("PASS " if dk else "FAIL ") + ten + (f" — {str(ct)[:1200]}" if ct and not dk else ""))


def khong_co(ten, ds, them=True):
    """Đạt khi `ds` rỗng (và `them` đúng); không thì in vài mục đầu."""
    ok(not ds and them, ten, f"{len(ds)} chỗ: " + " · ".join(map(str, ds[:8])))


def doc(tep):
    with open(tep, encoding="utf-8") as f:
        return f.read()


def ds_tep(*duoi):
    return sorted(os.path.join(d, t) for d, _con, ten in os.walk(PUB) for t in ten if t.endswith(duoi))


def ten(tep):
    return os.path.relpath(tep, PUB)


def bo_ghi_chu(s, js=False):
    """Bỏ lời ghi. JS: `//` ngay sau dấu hai chấm hay dấu nháy là địa chỉ web, không phải lời ghi."""
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"(?<![:\"'`])//[^\n]*", "", s) if js else s


def luat_css(css):
    """[(các @… bao ngoài, bộ chọn, {thuộc tính: giá trị cuối}, [(thuộc tính, giá trị)])]"""
    ra, ngan = [], []
    for m in re.finditer(r"([^{}]*)([{}])", bo_ghi_chu(css)):
        if m[2] == "{":
            ngan.append(m[1].split(";")[-1].strip())
            continue
        bo_chon = ngan.pop()
        khai = [(k, v.strip()) for k, v in re.findall(r"([\w-]+)\s*:((?:[^;()]|\([^()]*(?:\([^()]*\)[^()]*)*\))+)", m[1])]
        if khai:
            ra.append((list(ngan), " ".join(bo_chon.split()), dict(khai), khai))
    return ra


def tach(bo_chon):
    """Danh sách bộ chọn, cắt ở dấu phẩy ngoài ngoặc."""
    return [x.strip() for x in re.split(r",(?![^(]*\))", bo_chon)]


# ── A ──────────────────────────────────────────────────────────────────────────────────────────
print("── A. CSS, JS: không dùng thứ iPhone cũ chưa hiểu")
CSS, JS = [t for t in ds_tep(".css") if "vendor" not in t], [t for t in ds_tep(".js") if "vendor" not in t]
ok(len(CSS) == 1 and len(JS) >= 29, "có đủ tệp để soát", f"{len(CSS)} CSS, {len(JS)} JS")
INSET = r"(?<![\w-])inset(?:-(?:inline|block)(?:-(?:start|end))?)?\s*:|\.style\.inset"
khong_co("không nơi nào dùng inset: viết top / right / bottom / left",
         [f"{os.path.basename(t)}: {m[0]}" for t in ds_tep(".css") + JS + [HTML] for m in re.finditer(INSET, bo_ghi_chu(doc(t), t.endswith(".js")))])
ok(re.search(INSET, ".a{inset:0}") and not re.search(INSET, "padding: env(safe-area-inset-bottom); box-shadow: inset 0 1px #fff"),
   "… phép này nhận ra inset thật, bỏ qua env(safe-area-inset-…), box-shadow: inset")
LUAT = [x for t in CSS for x in luat_css(doc(t))]
ok(len(LUAT) > 400, "đọc được các luật CSS", f"{len(LUAT)} luật")
khong_co("không bộ chọn nào dùng :is() / :where() (iOS dưới 14 bỏ cả luật)", [b for _bao, b, _d, _k in LUAT if re.search(r":(?:is|where)\(", b)])
RIENG = r":(?:has\(|focus-visible|fullscreen|modal)|::-webkit-date"
khong_co(":has(), :focus-visible đứng ở luật riêng, không kéo bộ chọn thường mất theo", [b for _bao, b, _d, _k in LUAT if len({bool(re.search(RIENG, x)) for x in tach(b)}) > 1])
DON_VI = r"\d(?:[dsl]v[hw]|cq(?:w|h|i|b|min|max))\b"
khong_co("dvh, cqi …: ngay trước đó có dòng cùng thuộc tính viết bằng đơn vị cũ",
         [f"{b} {{ {k}: {v} }}" for _bao, b, _d, khai in LUAT for i, (k, v) in enumerate(khai) if re.search(DON_VI, v) and not any(k2 == k and not re.search(DON_VI, v2) for k2, v2 in khai[:i])])
khong_co("appearance (15.4), backdrop-filter (18.0), user-select đều kèm bản -webkit-",
         [f"{b} {{ {k} }}" for _bao, b, d, _k in LUAT for k in ("appearance", "backdrop-filter", "user-select") if k in d and d.get(f"-webkit-{k}") != d[k]])


def px(gia_tri):
    """gap → khe rộng nhất, đổi ra px."""
    return max([float(so) * (16 if dv == "rem" else 1) for so, dv in re.findall(r"([\d.]+)(px|rem)", gia_tri)] or [0])


NGOAI = [x for x in LUAT if not any("@supports not" in b for b in x[0])]


def thay_the(dieu_kien):
    """{bộ chọn: khai báo} nằm trong @supports not (dieu_kien)."""
    return {x: d for bao, b, d, _k in LUAT if f"@supports not ({dieu_kien})" in bao for x in tach(b)}


MOT_O = {".dp-toast", ".dp-sheet-list li.dp-sheet-more"}      # chỉ chứa đúng một câu chữ: gap của nó không bao giờ dùng tới
FLEX = {x for _bao, b, d, _k in NGOAI if re.fullmatch(r"(?:inline-)?flex", d.get("display", "")) for x in tach(b)}
LUOI = {x for _bao, b, d, _k in NGOAI if d.get("display", "").endswith("grid") for x in tach(b)} - FLEX
thay = thay_the("margin-inline: 0")
goc = [y.replace(" > ", " ") for y in thay]
# ".dp-status-banner .dp-sb-l" cũng là .dp-sb-l: lề thay thế viết cho phần cuối của bộ chọn là đủ
khong_co(f"khung flex nào có gap từ 4px cũng có lề thay thế trong @supports not (margin-inline: 0) — {len(thay)} bộ chọn",
         [f"{x} (gap {d['gap']})" for _bao, b, d, _k in NGOAI if px(d.get("gap", "0")) >= 4 for x in tach(b)
          if x not in MOT_O and not {x, x.split()[-1]} & LUOI and not any(y.startswith(f"{z} ") for y in goc for z in {x.replace(" > ", " "), x.split()[-1]})], len(thay) > 75)
anywhere = {x for _bao, b, d, _k in NGOAI if "anywhere" in d.get("overflow-wrap", "") for x in tach(b)}
khong_co(f"{len(anywhere)} nơi dùng overflow-wrap: anywhere đều có phần thay thế trong @supports not (overflow-wrap: anywhere)",
         sorted(anywhere - set(thay_the("overflow-wrap: anywhere"))), len(anywhere) == 4)
# Ô vuông: lưới chứa nó phải có ô vuông vô hình + mọi hàng cao bằng nhau
LUOI_CUA = {".dp-photo-cell": ".dp-photo-grid", ".dp-photo-add": ".dp-photo-grid", ".dp-visit-cell": ".dp-visit-grid", ".dp-pay-thumb": ".dp-pay-thumbs"}
vuong, tv = {x for _bao, b, d, _k in NGOAI if "aspect-ratio" in d for x in tach(b)}, thay_the("aspect-ratio: 1")
khong_co("ô nào dùng aspect-ratio thì lưới của nó có phần thay thế trong @supports not (aspect-ratio: 1)",
         [x for x in vuong if tv.get(LUOI_CUA.get(x), {}).get("grid-auto-rows") != "1fr" or tv.get(f"{LUOI_CUA[x]}::before", {}).get("padding-top") != "100%"
          or tv.get(f"{LUOI_CUA[x]} > :first-child", {}).get("grid-area") != "1 / 1"], vuong == set(LUOI_CUA))
khong_co("JS và trang không viết thẳng khung flex có gap (viết ở CSS thì mới có lề thay thế)",
         [f"{os.path.basename(t)}: {m[0][:90]}" for t in JS + [HTML] for m in re.finditer(r"""style="[^"]*flex[^"]*"|cssText\s*=[^;]*flex[^;]*""", doc(t)) if re.search(r"(?<![\w-])gap:", m[0])])

JS_CAM = {  # cú pháp thì cả tệp không chạy, hàm thì hỏng giữa chừng
    "??= ||= &&= (14.0)": r"\?\?=|\|\|=|&&=",
    "await ngoài hàm (15.0)": r"(?m)^(?:(?:export )?(?:const|let|var) [^=\n]+= *)?await\b",
    "thuộc tính lớp (14.5), thành phần riêng của lớp, khối static (15.0, 16.4)": r"\bthis\.#\w|\bstatic\s*\{|\bstatic\s+\w+\s*[=;]",
    "nhìn lùi trong biểu thức chính quy (16.4)": r"\(\?<[=!]",
    ".at(), .findLast() (15.4), .toSorted() … (16.0)": r"\.(?:at|findLast|findLastIndex|toSorted|toReversed|toSpliced)\(",
    "Object.hasOwn, structuredClone, randomUUID (15.4), AbortSignal.timeout (16.0)": r"\bObject\.hasOwn\(|\bstructuredClone\(|\brandomUUID\(|\bAbortSignal\.(?:timeout|any)\(",
    "arrayBuffer() / text() thẳng trên tệp, replaceChildren (14.0)": r"\b(?:tep|file|blob|f)\.(?:arrayBuffer|text|stream)\(|\.replaceChildren\(",
    "scrollIntoView: iOS 13 kéo đích lên mép trên cùng, nằm khuất sau đầu trang": r"\.scrollIntoView\(",
}
for nhan, mau in JS_CAM.items():
    khong_co(f"JS không dùng {nhan}", [f"{ten(t)}: {m[0]}" for t in JS for m in re.finditer(mau, bo_ghi_chu(doc(t), True))])
khong_co("focus({ preventScroll }) (15.5) chỉ ở hộp thoại: nó nằm trong lớp cố định, máy cũ lờ đi thì trang cũng không cuộn",
         [ten(t) for t in JS if "preventScroll" in bo_ghi_chu(doc(t), True) and ten(t) != "components/sheet.js"])

# ── B ──────────────────────────────────────────────────────────────────────────────────────────
print("── B. Phiên bản nằm trong đường dẫn, không cần import map")
TINH = r"""(?m)^[ \t]*(?:import|export)\b[^'"`;()]*?\bfrom\s*['"]([^'"]+)['"]|^[ \t]*import\s*['"]([^'"]+)['"]"""


def toi(t, x):
    return os.path.normpath(os.path.join(os.path.dirname(t), x))


tinh = [(t, m[1] or m[2]) for t in JS for m in re.finditer(TINH, bo_ghi_chu(doc(t), True))]
khong_co(f"cả {len(tinh)} câu import tĩnh đều tương đối và trỏ tới tệp có thật", [f"{ten(t)}: {x}" for t, x in tinh if not (x.startswith(("./", "../")) and os.path.isfile(toi(t, x)))], len(tinh) > 70)
dong = [(t, m[1]) for t in JS for m in re.finditer(r"""\bimport\(\s*(.*?)\)""", bo_ghi_chu(doc(t), True))]
khong_co(f"… {len(dong)} câu import() cũng vậy", [f"{ten(t)}: import({x})" for t, x in dong if not (re.fullmatch(r"""['"]\.\.?/[^'"]+['"]""", x) and os.path.isfile(toi(t, x[1:-1])))], len(dong) == 14)
SHELL = doc(f"{PUB}/shell.js")
man, tren_dia = set(re.findall(r'import\("\./views/([\w-]+\.js)"\)', SHELL)), set(os.listdir(f"{PUB}/views"))
ok(man == tren_dia and len(man) == 14, "mỗi màn khai trong shell.js có đúng một tệp, không tệp mồ côi", sorted(man ^ tren_dia))
khong_co("màn và shell.js không bị import tĩnh từ đâu cả", [f"{ten(t)} → {x}" for t, x in tinh if toi(t, x).startswith((f"{PUB}/views/", f"{PUB}/shell.js"))])
tuyet_doi = [(ten(t), m[1]) for t in JS for m in re.finditer(r"""['"`]/assets/salep/salep/([^'"`]*)""", bo_ghi_chu(doc(t), True))]
khong_co("JS không gắn ?v=, không ghi đường dẫn tuyệt đối của app: gắn là một module chạy thành hai bản. Trừ thư viện bản đồ: script thường, CSS của nó kéo theo ảnh",
         [ten(t) for t in JS if "?v=" in bo_ghi_chu(doc(t), True)] + [x for x in tuyet_doi if x != ("lib/map.js", "vendor/leaflet")],
         len(tuyet_doi) == 1 and all(os.path.isfile(f"{PUB}/vendor/leaflet/{x}") for x in ("leaflet.js", "leaflet.css", "images/layers.png")))
DAU = "{{ asset_base or '/assets/salep/salep' }}"
s = re.sub(r"\{#.*?#\}|<!--.*?-->", "", doc(HTML), flags=re.S)
ok("importmap" not in s and s.count(DAU) == 2 and all(f'"{DAU}/{x}"' in s for x in ("shell.css", "shell.js")) and "/assets/salep/salep" not in s.replace(DAU, "") and "?v=" not in s,
   "dp.html: không import map, nạp shell.css và shell.js qua asset_base")
can, cho = set(), [f"{PUB}/shell.js"]
while cho:
    t = cho.pop()
    if t not in can and os.path.isfile(t):
        can.add(t)
        cho += [toi(t, x) for t2, x in tinh if t2 == t] + [toi(t, x[1:-1]) for t2, x in dong if t2 == t]
ok("iPhone cần iOS 13.4 trở lên" in s and 'new Function("a?.b ?? c")' in s and can == set(JS) and any(re.search(r"\?\?|\?\.(?!\d)", bo_ghi_chu(doc(t), True)) for t in can),
   f"báo máy cũ cần iOS 13.4, thử bằng đúng cú pháp của đời đó; trang nạp tới đủ {len(can)} tệp JS", sorted(map(ten, set(JS) - can)))

# ── C ──────────────────────────────────────────────────────────────────────────────────────────
print("── C. salep/asset_renderer.py")
fr, AR = asset_gia.cai()
tra, than = asset_gia.tra, asset_gia.than
ok(asset_gia.hook("page_renderer") == [AR.HOOK] and AR.HOOK == f"salep.asset_renderer.{AR.SalepAssetRenderer.__name__}", "khai ở hooks.py, đúng lớp này")
ok(all(tra(x) is None for x in ("/dp", "/dp-asset", "/bc-assets/1/shell.js", "/app/dp-assets/1/shell.js", "/login")), "chỉ nhận /dp-assets/…, không đụng trang nào khác")
base = AR.asset_base()
ok(re.fullmatch(r"/dp-assets/[0-9a-f]{12}", base) and base.endswith(AR.asset_version()), "asset_base = /dp-assets/<12 ký tự băm>", base)
sai, tat_ca = [], ds_tep(".js", ".css")
for t in tat_ca:
    r = tra(f"{base}/{ten(t)}")
    with open(t, "rb") as f:
        if not (r.status_code == 200 and than(r) == f.read() and r.headers["Content-Type"] == ("text/css" if t.endswith(".css") else "application/javascript") + "; charset=utf-8"
                and r.headers["Cache-Control"] == "public, max-age=31536000, immutable" and r.headers.get("X-Content-Type-Options") == "nosniff" and r.headers.get("ETag")):
            sai.append((ten(t), r.status_code, dict(r.headers)))
khong_co(f"cả {len(tat_ca)} tệp .js, .css: đúng nội dung, đúng kiểu, được giữ một năm", sai, len(tat_ca) > 30)

goc_root, tam = AR.ROOT, tempfile.mkdtemp(prefix="salep-maycu-")
try:
    AR.ROOT = os.path.join(tam, "salep")
    os.makedirs(os.path.join(AR.ROOT, "lib"))

    def ghi(rel, chu):
        with open(os.path.join(AR.ROOT, rel), "w", encoding="utf-8") as f:
            f.write(chu)

    ghi("shell.js", "mot")
    ghi("lib/api.js", "hai")
    ghi("ghi-chu.md", "x")
    v1 = AR.asset_version()
    os.utime(os.path.join(AR.ROOT, "shell.js"), (1, 1))
    ghi("ghi-chu.md", "yy")
    ok(AR.asset_version() == v1, "phiên bản đứng yên khi chỉ giờ sửa đổi, khi tệp không phục vụ đổi")
    ban = {"đầu": v1}
    for viec, lam in {
        "sửa một tệp, cỡ không đổi": lambda: ghi("lib/api.js", "ba!"),
        "thêm tệp": lambda: ghi("lib/them.js", "x"),
        "đổi tên tệp": lambda: os.rename(os.path.join(AR.ROOT, "lib/them.js"), os.path.join(AR.ROOT, "lib/ten.js")),
        "đổi chỗ nội dung hai tệp": lambda: (ghi("shell.js", "ba!"), ghi("lib/api.js", "mot")),
        "xoá tệp": lambda: os.remove(os.path.join(AR.ROOT, "lib/ten.js")),
    }.items():
        cu = AR.asset_version()
        lam()
        ban[viec] = AR.asset_version()
        ok(ban[viec] != cu, f"phiên bản đổi khi {viec}", ban[viec])
    ok(len(set(ban.values())) == len(ban), "… mỗi nội dung một phiên bản", ban)
    r = tra(f"/dp-assets/{v1}/lib/api.js")
    ok(r.status_code == 200 and than(r) == b"mot" and r.headers["Cache-Control"] == "no-cache", "tab đang giữ phiên bản cũ: nhận nội dung đang có trên máy chủ, không được giữ lại", dict(r.headers))
    r = tra(f"/dp-assets/{AR.asset_version()}/lib/api.js")
    ok(than(r) == b"mot" and "immutable" in r.headers["Cache-Control"], "… phiên bản đang chạy: cùng nội dung, giữ một năm", dict(r.headers))
    for etag in (r.headers["ETag"], f'W/{r.headers["ETag"]}'):
        b = tra(f"/dp-assets/{AR.asset_version()}/lib/api.js", {"If-None-Match": etag})
        ok(b.status_code == 304 and not than(b), f"máy khách đang giữ đúng bản đó ({etag[:4]}…) → 304, không gửi lại thân", b.status_code)
    with open(os.path.join(tam, "ngoai.js"), "w") as f:
        f.write("bí mật")
    la = {}
    for x in ("khong-co.js", "../ngoai.js", "lib/../../ngoai.js", "/etc/passwd", f"{tam}/ngoai.js", "ghi-chu.md", "lib", "lib/", "", "SHELL.JS", "./shell.js"):
        r = tra(f"/dp-assets/{AR.asset_version()}/{x}")
        if r.status_code != 404 or "bí mật" in than(r).decode() or r.headers.get("Cache-Control") != "no-cache":
            la[x] = (r.status_code, than(r)[:40], r.headers.get("Cache-Control"))
    ok(not la and tra("/dp-assets/shell.js").status_code == 404, "tệp không có, thoát khỏi thư mục, loại khác → 404, không được giữ lại", la)

    # Tệp đổi đúng lúc đang trả, ngay trước hay ngay sau khi máy chủ hỏi phiên bản: nội dung mới không được nằm một năm dưới địa chỉ cũ
    bam, sai = AR.asset_version, []
    for luc in ("ngay trước", "ngay sau"):
        cu, v2 = doc(os.path.join(AR.ROOT, "shell.js")), bam()

        def chen(luc=luc):
            v = bam()
            ghi("shell.js", f"chen {luc}")
            return v if luc == "ngay sau" else bam()

        AR.asset_version = chen
        r = tra(f"/dp-assets/{v2}/shell.js")
        AR.asset_version = bam
        if than(r).decode() != cu and r.headers["Cache-Control"] != "no-cache":
            sai.append((luc, than(r), r.headers["Cache-Control"]))
    khong_co("tệp đổi đúng lúc đang trả: nội dung mới không được giữ lại dưới phiên bản cũ", sai)
finally:
    AR.ROOT = goc_root
    shutil.rmtree(tam)

for nhan, ds, con in (("danh sách hook trong Redis chưa có renderer: tự bỏ nó và danh sách địa chỉ đã trả 404", ["bc.asset_renderer.BCAssetRenderer"], [None, None, "giu"]),
                      ("… đã có thì không đụng tới Redis", [AR.HOOK], ["a", "b", "giu"])):
    for k, v in (("app_hooks", "a"), ("website_404", "b"), ("khac", "giu")):
        fr.cache.set_value(k, v)
    fr.get_hooks = lambda *_a, ds=ds, **_k: ds
    d = AR.asset_base()
    sau = [fr.cache.get_value(k) for k in ("app_hooks", "website_404", "khac")]
    ok(d == base and sau == con, nhan, sau)
fr.get_hooks = asset_gia.hook

# ── D ──────────────────────────────────────────────────────────────────────────────────────────
print("── D. get_context thật của www/dp.py")
ctx, build = vars(asset_gia.context("chu@x")), re.search(r'const BUILD = "([^"]+)"', SHELL)[1]
ok(ctx.get("asset_base") == base, "asset_base là phiên bản đang chạy", f"{ctx.get('asset_base')} ≠ {base}")
ok(ctx.get("shell_build") == build, "dấu bản của trang khớp BUILD trong shell.js", f"{ctx.get('shell_build')} ≠ {build}")

print("KẾT QUẢ: ĐẠT" if not hong else f"KẾT QUẢ: {hong} FAIL")
sys.exit(1 if hong else 0)
