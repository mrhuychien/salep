"""Máy chủ THỬ cho tests/may_cu_ui.mjs: trang /dp thật, không cần bench.

  · GET  /dp?u=<người>       → render CHÍNH salep/www/dp.html với context của CHÍNH salep/www/dp.py (người trong asset_gia.NGUOI,
                               mặc định chu@x); "templates/web.html" là khung rỗng có phần CSS nền của Frappe
  · GET  /dp-assets/…        → salep/asset_renderer.py thật, qua `page_renderer` trong hooks.py
  · GET  /assets/salep/…     → tệp trong salep/public, giữ một năm như nginx của bench
  · GET  /files/…            → một ảnh nhỏ, chụp dọc (cao hơn rộng) như ảnh điện thoại
  · POST /api/method/…       → câu trả lời mẫu dưới đây (người, điểm, chương trình đều bịa): bài này soi KHUNG và cách nạp tệp,
                               không soi số liệu

Đứng ở bản chép nào thì phục vụ mã của bản chép đó: may_cu_ui.mjs chép salep/ và tests/ ra thư mục tạm rồi sửa mã ngay trong
đó để giả một lần cập nhật.

    python3 -B tests/may_cu_server.py [cổng]
"""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import jinja2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_gia  # noqa: E402

asset_gia.cai()

# Khung web.html của Frappe rút gọn + phần CSS nền (website.bundle.css) mà portal dựa vào + chỗ của biểu tượng Font Awesome (tải từ
# CDN, ở đây không có)
KHUNG = """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<style>*, ::before, ::after { box-sizing: border-box; } body { margin: 0; } p, ul { margin: 0 0 1rem; } h1, h2, h3 { margin: 0 0 .5rem; }
label { display: inline-block; margin-bottom: .5rem; } button, input, select, textarea { margin: 0; font: inherit; } img { vertical-align: middle; }
[hidden] { display: none !important; } .fas { display: inline-block; width: 1em; height: 1em; }</style>
<title>{% block title %}{% endblock %}</title>{% block head_include %}{% endblock %}</head>
<body>{% block page_content %}{% endblock %}</body></html>"""
ENV = jinja2.Environment(
    loader=jinja2.ChoiceLoader([jinja2.DictLoader({"templates/web.html": KHUNG}), jinja2.FileSystemLoader(os.path.join(asset_gia.APP, "www"))]),
    undefined=jinja2.DebugUndefined, autoescape=True)
PUBLIC = os.path.join(asset_gia.APP, "public")
KIEU = {".js": "application/javascript", ".css": "text/css", ".png": "image/png"}
ANH = "/files/anh.svg"
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="60" height="80"><rect width="60" height="80" fill="#9cf"/></svg>'

# ── câu trả lời mẫu ──
NV = [("NV-001", "chu@x", "Người Thử A", 1, 0), ("NV-002", "nv@x", "Người Thử B có tên khá dài", 0, 0), ("NV-003", "ba@x", "Người Thử C", 0, 1)] + [
    (f"NV-1{i}", f"nv{i}@x", f"Người Thử {i}", 0, 0) for i in range(4)]
CT = [{"program": f"CT-{i}", "name": f"CT-{i}", "program_name": ten, "status": tt, "is_active": tt == "Đang chạy", "start_date": "2026-01-01", "end_date": "2026-12-31",
       "target_points": 50, "reward_per_point": 200000 * i, "participations": 12, "approved": 7, "approved_points": 7, "pending": 3, "coverage_pct": 35.5, "eligible": 8, "paid_1": 5,
       "paid_2": 2, "pct_1": 62.5, "pct_2": 25.0} for i, (ten, tt) in enumerate((("Trưng bày mùa thử nghiệm cho cửa hàng nhỏ", "Đang chạy"), ("Chương trình cũ", "Kết thúc")), 1)]
TT = ["Đã duyệt", "Chờ duyệt", "Từ chối", "Nháp"]


def diem(i):
    ma, user, ten, *_x = NV[i % 3]
    kind = ("staff", "npp", "other", "staff")[i % 4]
    return {"name": f"DTB-{i}", "point_name": f"Cửa hàng Mẫu số {i}", "distributor": "NPP Mẫu", "phone": f"090000000{i}", "address_line": f"{i} đường Mẫu, phường Thử, thành phố Mẫu",
            "store_photo": ANH if i % 3 == 0 else None, "latitude": 21.02, "longitude": 105.8, "owner": user, "owner_kind": kind, "staff": ma, "is_active": int(i % 3 != 2),
            "staff_name": None if kind == "other" else "NPP (chưa giao)" if kind == "npp" else ten, "staff_left": i % 5 == 3, "participated": i % 2, "participations": i, "approved": i // 2}


DIEM = [diem(i) for i in range(1, 9)]


def luot(i):
    d, ct = DIEM[i % 8], CT[i % 2]
    return {"name": f"LTG-{i}", "display_point": d["name"], "point_name": d["point_name"], "point_phone": d["phone"], "point_address": d["address_line"], "point_photo": d["store_photo"],
            "distributor": "NPP Mẫu", "promotion_program": ct["name"], "program_name": ct["program_name"], "program_active": ct["is_active"], "owner": d["owner"], "owner_kind": d["owner_kind"],
            "staff": d["staff"], "staff_name": d["staff_name"], "staff_left": d["staff_left"], "point_owner": "ba@x" if i % 3 else d["owner"], "point_staff_name": "Người Thử C",
            "workflow_state": TT[i % 4], "reject_reason": "Ảnh mờ" if i % 4 == 2 else None, "modified": "2026-11-20 08:30:00", "payouts_done": i % 3, "point_latitude": 21.0 + i / 100, "point_longitude": 105.8}


LUOT = [luot(i) for i in range(12)]


def tra_thuong(so):
    """Phần `payouts` của một lượt: đã trả `so` lần."""
    return {"reward_per_point": 200000, "rounds": [
        {"round": n, "paid": n <= so, **({"payout_date": f"2026-0{n + 4}-10", "recorded_by_label": "Người Thử A", "recorded_on": f"2026-0{n + 4}-10 09:00:00",
                                         "note": "MA-GIAO-DICH-" + "0123456789" * 5, "photos": [{"url": ANH}] * (2 + n)} if n <= so else {})} for n in (1, 2)]}


def get_participation(name="LTG-0"):
    i = int(name.split("-")[1])
    r = LUOT[i % 12]
    return {"doc": {**r, "name": name, "owner": "chu@x" if i != 1 else "nv@x", "display_photos": [{"image": ANH, "latitude": 21.0, "longitude": 105.8, "gps_accuracy": 12}] * 4,
                    "latitude": 21.0, "longitude": 105.8},
            "point": DIEM[i % 8], "program": CT[0], "coverage": {"required": 6, "have": 4, "needs": True},
            "visits": [{"visit_photo": ANH, "captured_on": f"2026-0{m}-05 10:00:00", "latitude": 21.0, "longitude": 105.8} for m in range(3, 7)],
            "timeline": [{"label": "Từ chối", "on": "2026-03-03 09:00:00", "note": "Ảnh mờ"}, {"label": "Gửi duyệt", "on": "2026-03-02 09:00:00"}, {"label": "Tạo lượt", "on": "2026-03-01 09:00:00"}],
            "payouts": tra_thuong(i // 4), "can_record_payout": True, "can_delete_payout": True}


def tien_do(program=None):
    rows = [{"participation": r["name"], **{k: r[k] for k in ("display_point", "point_name", "point_phone", "point_address", "promotion_program", "program_name", "owner", "staff_name")},
             "status": ("none", "r1", "done")[i % 3], "round_1": {"payout_date": "2026-05-10", "photos": 2} if i % 3 else None, "round_2": {"payout_date": "2026-06-10", "photos": 1} if i % 3 == 2 else None}
            for i, r in enumerate(LUOT)]
    return {"totals": {"eligible": 12, "paid_1": 8, "paid_2": 4}, "programs": CT, "rows": rows}


NHAN_VIEN = [{"name": ma, "user": user, "full_name": ten, "phone": f"091000000{i}", "cccd": f"00{i}", "resigned": bool(nghi), "active": not nghi and i != 3, "left_on": "2026-08-01" if nghi else None,
              "is_self": bool(chu), "points": 3 + i, "participations": 5, "approved": 2, "pending": i % 3} for i, (ma, user, ten, chu, nghi) in enumerate(NV)]


def lich_su(staff="NV-002"):
    s = next(x for x in NHAN_VIEN if x["name"] == staff)
    return {"staff": {**s, "creation": "2025-01-10 08:00:00", "last_login": "2026-11-20 08:30:00", "handover_label": "NPP (chưa giao)"},
            "stats": {"points": 8, "active_points": 5, "participations": 40, "active_participations": 6, "approved": 7, "pending": 2}, "points": DIEM, "participations": LUOT,
            "transfers": [{"name": f"BG-{i}", "direction": "in" if i % 2 else "out", "creation": f"2026-0{i}-05 10:00:00", "by_label": "Người Thử A", "display_point": f"DTB-{i}", "point_name": f"Cửa hàng Mẫu số {i}",
                           "point_address": "đường Mẫu", "counterpart_label": "Người Thử C", "participations_moved": i, "reason": "Gán lại" if i % 2 else "Nghỉ việc", "note": "chia lại tuyến" if i % 2 else None}
                          for i in range(1, 5)]}


def tra_loi(method, a, user):
    ho_so = asset_gia.NGUOI[user][1]
    r = {
        "dashboard.staff_summary": lambda: {"points": {"total": 8, "participating": 5, "pending": 2, "approved": 3}, "by_program": [{"program": "CT-1", "approved": 20}]},
        "portal.list_programs": lambda: CT,
        "portal.list_points_to_visit": lambda: [{"participation": r["name"], **{k: r[k] for k in ("point_name", "display_point", "program_name", "point_phone")}, "missing": 2} for r in LUOT[:4]],
        "point.list_my_points": lambda: DIEM,
        "point.point_by_phone": lambda: None,
        "portal.get_point": lambda: {**DIEM[0], "tax_code": "0100000000", "bank_account_name": "NGUOI THU", "bank_account_no": "0001", "bank_name": "",
                                     "store_photos": [{"image": ANH, "latitude": 21.0, "longitude": 105.8, "gps_accuracy": 150}] * 3},
        "portal.list_my_participations": lambda: [r for r in LUOT if not a.get("state") or r["workflow_state"] == a["state"]],
        "portal.list_program_participations": lambda: {"program": CT[0], "participations": LUOT},
        "portal.get_participation": lambda: get_participation(a.get("name", "LTG-0")),
        "profile.get_my_profile": lambda: ho_so and {**ho_so, "phone": "0900000000", "cccd": "001", "bank_account_name": "NGUOI THU", "bank_account_no": "0001", "bank_name": ""},
        "npp_manage.npp_overview": lambda: {"customer_name": "NPP Mẫu", "totals": {"points": 8, "participations": 12, "pending": 3, "staff_working": 6, "unassigned_points": 2, "staff": 7,
                                                                                    "programs": 2, "approved": 12}, "staff": NHAN_VIEN, "points": DIEM, "programs": CT},
        "npp_manage.npp_participations": lambda: LUOT,
        "npp_manage.npp_staff_history": lambda: lich_su(a["staff"]),
        "npp_manage.npp_assign_points": lambda: {"moved": 1, "participations": 2, "skipped": 1},
        "npp_manage.npp_set_points_active": lambda: {"updated": 1},
        "npp_manage.npp_offboard_staff": lambda: {"points": 1, "participations": 1, "disabled": True, "target": {"kind": "npp"}},
        "payout.npp_payout_progress": tien_do,
        "payout.record": lambda: tra_thuong(1),
        "payout.remove": lambda: tra_thuong(0),
    }.get(method.removeprefix("salep.api."))
    if r:
        return r()
    return {"file_url": ANH, "name": "tep"} if method == "upload_file" else {"name": "LTG-0"}


KHOA = threading.Lock()                 # frappe giả nhớ người đang đăng nhập ở một biến chung: mỗi lúc chỉ trả lời một yêu cầu


class H(BaseHTTPRequestHandler):
    """Nhận nhiều kết nối một lúc: Chromium hay mở sẵn kết nối rồi để đó, máy chủ một luồng sẽ đứng chờ nó."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *_a):
        pass

    def _tra(self, ma, than, dau):
        self.send_response(ma)
        for k, v in dau.items():
            if k.lower() != "content-length":
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(than)))
        self.end_headers()
        self.wfile.write(than)

    def _user(self):
        q = parse_qs(urlparse(self.path).query) or parse_qs(urlparse(self.headers.get("Referer") or "").query)
        return q.get("u", ["chu@x"])[0]

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/dp":
            with KHOA:
                s = ENV.get_template("dp.html").render(**vars(asset_gia.context(self._user())))
            # iPhone dưới iOS 16.4 không hiểu import map: trang còn dùng thì ở đây coi như không có
            s = s.replace('type="importmap"', 'type="khong-hieu"')
            return self._tra(200, s.encode(), {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"})
        if p.startswith("/files/"):
            return self._tra(200, SVG, {"Content-Type": "image/svg+xml", "Cache-Control": "max-age=60"})
        with KHOA:
            r = asset_gia.tra(p, {"If-None-Match": self.headers["If-None-Match"]} if self.headers.get("If-None-Match") else {})
        if r is not None:
            return self._tra(r.status_code, asset_gia.than(r), dict(r.headers.items()))
        t = os.path.normpath(os.path.join(PUBLIC, p.removeprefix("/assets/salep/")))
        if p.startswith("/assets/salep/") and t.startswith(PUBLIC + os.sep) and os.path.isfile(t):
            with open(t, "rb") as f:
                return self._tra(200, f.read(), {"Content-Type": KIEU.get(os.path.splitext(t)[1], "application/octet-stream"), "Cache-Control": "max-age=31536000"})
        return self._tra(404, b"404", {"Content-Type": "text/plain", "Cache-Control": "no-store"})

    def do_POST(self):
        than = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        a = json.loads(than) if than[:1] == b"{" else {}
        kq = tra_loi(urlparse(self.path).path.removeprefix("/api/method/"), a, self._user())
        self._tra(200, json.dumps({"message": kq}).encode(), {"Content-Type": "application/json", "Cache-Control": "no-store"})


if __name__ == "__main__":
    s = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 0), H)
    s.daemon_threads = True
    print(f"may_cu_server: http://127.0.0.1:{s.server_address[1]}", flush=True)
    s.serve_forever()
