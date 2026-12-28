"""Phần của Frappe / werkzeug mà salep/asset_renderer.py và salep/www/dp.py cần, cho các bộ kiểm chạy ngoài bench.

    import asset_gia
    fr, AR = asset_gia.cai()                 # frappe giả + BẢN THẬT của salep/asset_renderer.py
    r = asset_gia.tra("/dp-assets/…/shell.js", {"If-None-Match": …})
    ctx = asset_gia.context("chu@x")         # get_context thật của salep/www/dp.py cho một người trong NGUOI

`tra` đi đúng đường của Frappe (website/path_resolver.py): lấy tên lớp ở `page_renderer` trong hooks.py THẬT, lớp nào nhận địa
chỉ thì lớp đó trả lời, không lớp nào nhận thì None (Frappe đi tiếp tới các trang www). Đổi tên lớp mà quên hooks.py là mọi
tệp 404 ở đây, y như trên site.

werkzeug: máy có thật thì dùng bản thật; không có thì bản thay thế dưới đây, chỉ đủ phần asset_renderer.py dùng tới.
"""

import importlib
import importlib.util
import os
import runpy
import sys
import types

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(REPO, "salep")

# user → (vai trò, hồ sơ NVBH, NPP mà người này làm chủ)
NGUOI = {
    "chu@x": (["Sales Staff", "Channel Manager"], {"name": "NV-001", "full_name": "Người Thử A", "distributor": "NPP-MAU"}, "NPP-MAU"),
    "nv@x": (["Sales Staff"], {"name": "NV-002", "full_name": "Người Thử B", "distributor": "NPP-MAU"}, None),
    "moi@x": (["Sales Staff"], None, None),  # chưa có hồ sơ
}


class Dau(dict):
    """Header: tên không phân biệt hoa thường."""

    def _khoa(self, k):
        return next((x for x in self if x.lower() == k.lower()), k)

    def __getitem__(self, k):
        return super().__getitem__(self._khoa(k))

    def __setitem__(self, k, v):
        super().__setitem__(self._khoa(k), v)

    def get(self, k, mac_dinh=None):
        return super().get(self._khoa(k), mac_dinh)


class Response:
    def __init__(self, response=b"", status=200, headers=None, mimetype=None):
        self.data = response if isinstance(response, bytes) else str(response).encode("utf-8")
        self.status_code = status
        self.headers = Dau({"Content-Type": f"{mimetype or 'text/plain'}; charset=utf-8"})
        for k, v in (headers or {}).items():
            self.headers[k] = v

    def set_etag(self, etag, weak=False):
        self.headers["ETag"] = f'{"W/" if weak else ""}"{etag}"'

    def make_conditional(self, request):
        gui = [x.strip().removeprefix("W/") for x in (request.headers.get("If-None-Match") or "").split(",")]
        if self.status_code == 200 and self.headers["ETag"].removeprefix("W/") in gui:
            self.status_code = 304
        return self

    def get_app_iter(self, _environ):
        return [] if self.status_code == 304 else [self.data]


class KhoNho:
    """frappe.cache — chỉ phần xoá / đặt / đọc một khoá."""

    def __init__(self):
        self.du = {}

    def set_value(self, k, v):
        self.du[k] = v

    def get_value(self, k):
        return self.du.get(k)

    def delete_value(self, ds):
        for k in [ds] if isinstance(ds, str) else ds:
            self.du.pop(k, None)


class Dict(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


def hook(ten, *_a, **_k):
    """Danh sách khai ở hooks.py thật — như frappe.get_hooks(ten)."""
    return list(runpy.run_path(os.path.join(APP, "hooks.py")).get(ten) or [])


def _mo_dun(ten, **thuoc_tinh):
    m = types.ModuleType(ten)
    vars(m).update(thuoc_tinh)
    sys.modules[ten] = m
    return m


def _frappe():
    fr = _mo_dun("frappe", Redirect=type("Redirect", (Exception,), {}), cache=KhoNho(), get_hooks=hook)
    fr.session = types.SimpleNamespace(user="Guest")
    fr.local = types.SimpleNamespace(flags=types.SimpleNamespace(), request=None)
    fr.get_roles = lambda user=None: NGUOI[user or fr.session.user][0] + ["All"]

    def get_value(doctype, loc, _cot, as_dict=False):
        ho_so = NGUOI[loc["user"]][1]
        assert doctype == "Sales Staff Profile" and as_dict
        return Dict(ho_so) if ho_so else None

    fr.db = types.SimpleNamespace(get_value=get_value, exists=lambda *_a: None)
    fr.utils = types.SimpleNamespace(get_fullname=lambda _u=None: "Người Thử")
    fr.sessions = types.SimpleNamespace(get_csrf_token=lambda: "x")

    class BaseRenderer:  # website/page_renderers/base_renderer.py
        def __init__(self, path=None, http_status_code=None):
            self.path = path.strip("/ ")
            self.http_status_code = http_status_code or 200

    for ten in ("frappe.website", "frappe.website.page_renderers"):
        _mo_dun(ten)
    _mo_dun("frappe.website.page_renderers.base_renderer", BaseRenderer=BaseRenderer)
    return fr


def cai():
    """Dựng frappe giả + hooks.py thật → (frappe, module salep.asset_renderer bản thật)."""
    if "werkzeug" not in sys.modules and importlib.util.find_spec("werkzeug") is None:
        _mo_dun("werkzeug", __path__=[])
        _mo_dun("werkzeug.wrappers", Response=Response)
    fr = _frappe()
    sys.path.insert(0, REPO)
    ar = importlib.import_module("salep.asset_renderer")
    _mo_dun("salep.api", __path__=[])
    _mo_dun("salep.api.npp_manage", npp_customer_of=lambda user: NGUOI[user][2])
    return fr, ar


def context(user):
    """get_context thật của www/dp.py khi `user` đang đăng nhập → context đưa cho dp.html."""
    fr = sys.modules["frappe"]
    fr.session.user = user
    ctx = types.SimpleNamespace()
    runpy.run_path(os.path.join(APP, "www", "dp.py"))["get_context"](ctx)
    return ctx


def tra(duong, dau=None):
    """Trả lời một yêu cầu GET như Frappe → Response, hoặc None khi không renderer nào trong hooks.py nhận địa chỉ này."""
    fr = sys.modules["frappe"]
    fr.local.request = types.SimpleNamespace(method="GET", path=duong, headers=Dau(dau or {}), environ={
        "REQUEST_METHOD": "GET", **({"HTTP_IF_NONE_MATCH": dau["If-None-Match"]} if "If-None-Match" in (dau or {}) else {})})
    for ten in hook("page_renderer"):
        mo_dun, lop = ten.rsplit(".", 1)
        r = getattr(sys.modules[mo_dun], lop)(duong)
        if r.can_render():
            return r.render()
    return None


def than(r):
    """Thân thật sự gửi đi (werkzeug bỏ thân của trả lời 304 ở bước này, `r.data` thì vẫn còn)."""
    return b"".join(r.get_app_iter({"REQUEST_METHOD": "GET"}))
