# -*- coding: utf-8 -*-
import re
import requests
import urllib3
from bs4 import BeautifulSoup
from collections import Counter
from typing import List, Tuple, Dict
from datetime import datetime
import gspread  # ghi Google Sheet

# Tắt cảnh báo InsecureRequest khi verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =========================
# CẤU HÌNH LỊCH LINK TỈNH (dùng {date} = DD-MM-YYYY)
# =========================
WEEKLY_MT_URLS: Dict[str, List[str]] = {
    "thu2": [
        "https://xoso.com.vn/xstth-{date}.html",  # Thừa Thiên Huế
        "https://xoso.com.vn/xspy-{date}.html",   # Phú Yên
    ],
    "thu3": [
        "https://xoso.com.vn/xsdlk-{date}.html",  # Đắk Lắk
        "https://xoso.com.vn/xsqna-{date}.html",  # Quảng Nam
    ],
    "thu4": [
        "https://xoso.com.vn/xsdna-{date}.html",  # Đà Nẵng
        "https://xoso.com.vn/xskh-{date}.html",   # Khánh Hòa
    ],
    "thu5": [
        "https://xoso.com.vn/xsbdi-{date}.html",  # Bình Định
        "https://xoso.com.vn/xsqt-{date}.html",   # Quảng Trị
        "https://xoso.com.vn/xsqb-{date}.html",   # Quảng Bình
    ],
    "thu6": [
        "https://xoso.com.vn/xsgl-{date}.html",   # Gia Lai
        "https://xoso.com.vn/xsnt-{date}.html",   # Ninh Thuận
    ],
    "thu7": [
        "https://xoso.com.vn/xsdna-{date}.html",  # Đà Nẵng
        "https://xoso.com.vn/xsqng-{date}.html",  # Quảng Ngãi
        "https://xoso.com.vn/xsdno-{date}.html",  # Đắk Nông
    ],
    "cn": [
        "https://xoso.com.vn/xstth-{date}.html",  # Thừa Thiên Huế
        "https://xoso.com.vn/xskt-{date}.html",   # Kon Tum
        "https://xoso.com.vn/xskh-{date}.html",   # Khánh Hòa
    ],
}

SLUG_TO_NAME = {
    "xstth": "huế",
    "xspy": "phú yên",
    "xsdlk": "đắk lắk",
    "xsqna": "quảng nam",
    "xsdna": "đà nẵng",
    "xskh": "khánh hòa",
    "xsbdi": "bình định",
    "xsqt": "quảng trị",
    "xsqb": "quảng bình",
    "xsgl": "gia lai",
    "xsnt": "ninh thuận",
    "xsqng": "quảng ngãi",
    "xsdno": "đắk nông",
    "xskt": "kon tum",
}

# === MN: lịch tỉnh miền Nam (dùng {date} = DD-MM-YYYY) ===
WEEKLY_MN_URLS: Dict[str, List[str]] = {
    "thu2": [
        "https://xoso.com.vn/xshcm-{date}.html",  # HCM
        "https://xoso.com.vn/xsdt-{date}.html",   # Đồng Tháp
        "https://xoso.com.vn/xscm-{date}.html",   # Cà Mau
    ],
    "thu3": [
        "https://xoso.com.vn/xsbtr-{date}.html",  # Bến Tre
        "https://xoso.com.vn/xsvt-{date}.html",   # Vũng Tàu
        "https://xoso.com.vn/xsbl-{date}.html",   # Bạc Liêu
    ],
    "thu4": [
        "https://xoso.com.vn/xsdn-{date}.html",   # Đồng Nai
        "https://xoso.com.vn/xsct-{date}.html",   # Cần Thơ
        "https://xoso.com.vn/xsst-{date}.html",   # Sóc Trăng
    ],
    "thu5": [
        "https://xoso.com.vn/xstn-{date}.html",   # Tây Ninh
        "https://xoso.com.vn/xsag-{date}.html",   # An Giang
        "https://xoso.com.vn/xsbth-{date}.html",  # Bình Thuận
    ],
    "thu6": [
        "https://xoso.com.vn/xsvl-{date}.html",   # Vĩnh Long
        "https://xoso.com.vn/xsbd-{date}.html",   # Bình Dương
        "https://xoso.com.vn/xstv-{date}.html",   # Trà Vinh
    ],
    "thu7": [
        "https://xoso.com.vn/xshcm-{date}.html",  # HCM
        "https://xoso.com.vn/xsla-{date}.html",   # Long An
        "https://xoso.com.vn/xsbp-{date}.html",   # Bình Phước
        "https://xoso.com.vn/xshg-{date}.html",   # Hậu Giang
    ],
    "cn": [
        "https://xoso.com.vn/xstg-{date}.html",   # Tiền Giang
        "https://xoso.com.vn/xskg-{date}.html",   # Kiên Giang
        "https://xoso.com.vn/xsdl-{date}.html",   # Đà Lạt
    ],
}

SLUG_TO_NAME_MN = {
    "xshcm": "hcm",
    "xsdt": "đồng tháp",
    "xscm": "cà mau",
    "xsbtr": "bến tre",
    "xsvt": "vũng tàu",
    "xsbl": "bạc liêu",
    "xsdn": "đồng nai",
    "xsct": "cần thơ",
    "xsst": "sóc trăng",
    "xstn": "tây ninh",
    "xsag": "an giang",
    "xsbth": "bình thuận",
    "xsvl": "vĩnh long",
    "xsbd": "bình dương",
    "xstv": "trà vinh",
    "xsla": "long an",
    "xsbp": "bình phước",
    "xshg": "hậu giang",
    "xstg": "tiền giang",
    "xskg": "kiên giang",
    "xsdl": "đà lạt",
}

# ========= chung =========
def last2(s: str) -> str:
    s = (s or "").strip()
    return s[-2:] if s.isdigit() and len(s) >= 2 else ""

def weekday_key(date_str: str) -> str:
    """0..6 -> thu2..cn"""
    dt = datetime.strptime(date_str, "%d-%m-%Y")
    return ["thu2","thu3","thu4","thu5","thu6","thu7","cn"][dt.weekday()]

def slug_from_url(url: str) -> str:
    m = re.search(r"/([a-z]+)-(?:\d{2}-\d{2}-\d{4}|\{date\})\.html", url)
    return m.group(1) if m else ""

def make_url_mb(date: str) -> str:
    return f"https://xoso.com.vn/xsmb-{date}.html"

# =========================
# MB
# =========================
def fetch_mb_last2(url: str) -> List[str]:
    try:
        resp = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, verify=False, timeout=20)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        print(f"[TIMEOUT] {url}")
        return []
    except requests.exceptions.HTTPError as e:
        code = getattr(e.response, "status_code", None)
        if code == 404:
            print(f"[404] {url}")
            return []
        print(f"[HTTP {code}] {url}")
        return []
    except requests.RequestException:
        print(f"[REQERR] {url}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    special = soup.find("span", id="mb_prizeDB_item0")
    if not special:
        return []
    tr0 = special.find_parent("tr")
    rows = [tr0] + tr0.find_next_siblings("tr", limit=7)

    out = []
    for tr in rows:
        td = tr.find("td")
        if not td:
            continue
        for sp in td.find_all("span"):
            v2 = last2(sp.get_text(strip=True))
            if v2:
                out.append(v2)
    return out

# =========================
# TÌM BẢNG KẾT QUẢ TRANG TỈNH (dùng chung cho MT & MN)
# =========================
def find_result_table(soup: BeautifulSoup):
    css_candidates = [
        "main > div > div:nth-of-type(2) > section:nth-of-type(2) > div > table",
        "section:nth-of-type(2) > div > table",
        "table.table-result.table-xsmn",
        "table.table-result",
    ]
    for sel in css_candidates:
        tb = soup.select_one(sel)
        if tb:
            return tb
    return None

def _extract_nums_from_table(table) -> List[str]:
    scope = table.find("tbody") or table
    nums: List[str] = []
    for sp in scope.find_all("span"):
        raw = sp.get("data-loto")
        if not raw:
            txt = sp.get_text(strip=True)
            if txt and txt.isdigit():
                raw = txt
        if raw and raw.isdigit():
            v2 = last2(raw)
            if v2:
                nums.append(v2)
    return nums

# =========================
# MT theo tỉnh (chỉ bảng kết quả chính)
# =========================
def fetch_mt_from_province_url(url: str) -> Tuple[str, List[str], str]:
    slug = slug_from_url(url)
    province = SLUG_TO_NAME.get(slug, slug or "mtrung")

    try:
        resp = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, verify=False, timeout=20)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        print(f"[TIMEOUT] {url}")
        return province, [], ""
    except requests.exceptions.HTTPError as e:
        code = getattr(e.response, "status_code", None)
        if code == 404:
            print(f"[404] {url}")
            return province, [], ""
        print(f"[HTTP {code}] {url}")
        return province, [], ""
    except requests.RequestException:
        print(f"[REQERR] {url}")
        return province, [], ""

    soup = BeautifulSoup(resp.text, "html.parser")
    table = find_result_table(soup)
    if not table:
        return province, [], ""

    nums = _extract_nums_from_table(table)
    m = re.search(r"(\d{2}-\d{2}-\d{4})", url)
    eff_date = m.group(1) if m else ""
    return province, nums, eff_date

# =========================
# Lịch & gộp MT
# =========================
def mt_urls_for_date(date_str: str) -> List[str]:
    key = weekday_key(date_str)
    return [u.replace("{date}", date_str) for u in WEEKLY_MT_URLS.get(key, [])]

def fetch_mt_last2_by_province(date_str: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for url in mt_urls_for_date(date_str):
        prov, nums, _ = fetch_mt_from_province_url(url)
        out[prov] = nums
    return out

# =========================
# === MN theo tỉnh (trang tỉnh, giống MT) ===
# =========================
def mn_urls_for_date(date_str: str) -> List[str]:
    key = weekday_key(date_str)
    return [u.replace("{date}", date_str) for u in WEEKLY_MN_URLS.get(key, [])]

def fetch_mn_from_province_url(url: str) -> Tuple[str, List[str], str]:
    slug = slug_from_url(url)
    province = SLUG_TO_NAME_MN.get(slug, slug or "mnam")

    try:
        resp = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, verify=False, timeout=20)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        print(f"[TIMEOUT] {url}")
        return province, [], ""
    except requests.exceptions.HTTPError as e:
        code = getattr(e.response, "status_code", None)
        if code == 404:
            print(f"[404] {url}")
            return province, [], ""
        print(f"[HTTP {code}] {url}")
        return province, [], ""
    except requests.RequestException:
        print(f"[REQERR] {url}")
        return province, [], ""

    soup = BeautifulSoup(resp.text, "html.parser")
    table = find_result_table(soup)
    if not table:
        return province, [], ""

    nums = _extract_nums_from_table(table)
    m = re.search(r"(\d{2}-\d{2}-\d{4})", url)
    eff_date = m.group(1) if m else ""
    return province, nums, eff_date

def fetch_mn_last2_by_province(date_str: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for url in mn_urls_for_date(date_str):
        prov, nums, _ = fetch_mn_from_province_url(url)
        out[prov] = nums
    return out

# =========================
# Nhãn theo ngày (dùng 'mb' thay vì 'bắc') — cho MT+MB
# =========================
def labels_for_num_on_day_names(num: str, cnt_mb: Counter, mt_by_prov: Dict[str, Counter]) -> List[str]:
    labels = [p for p, c in mt_by_prov.items() if c[num] > 0]
    if cnt_mb[num] > 0:
        labels.append("mb")
    return labels

# === MN: nhãn chỉ theo tỉnh MN ===
def labels_for_num_on_day_mn(num: str, mn_by_prov: Dict[str, Counter]) -> List[str]:
    return [p for p, c in mn_by_prov.items() if c[num] > 0]

# =========================
# Helper: chi tiết theo ngày cho 1 số (console & sheet dùng CHUNG) – MT+MB
# =========================
def make_per_day_detail_line(
    num: str,
    day: str,
    base_days: List[str],
    day7: str,
    freq_by_day: Dict[str, Counter],
    mn_by_day: Dict[str, Counter],   # tổng MT theo ngày
    mb_by_day: Dict[str, Counter],
    mt_prov_by_day: Dict[str, Dict[str, Counter]],
    freq7: Counter,
    mt_prov_by_day7: Dict[str, Counter],
    mb_by_day7: Counter,
) -> str:
    if day == day7:
        total = freq7[num]
        prov_counts = []
        for prov, cnt in mt_prov_by_day7.items():
            c = cnt[num]
            if c > 0:
                prov_counts.append((prov, c))
        if mb_by_day7[num] > 0:
            prov_counts.append(("mb", mb_by_day7[num]))
    else:
        total = freq_by_day[day][num]
        prov_counts = []
        for prov, cnt in mt_prov_by_day.get(day, {}).items():
            c = cnt[num]
            if c > 0:
                prov_counts.append((prov, c))
        if mb_by_day.get(day, Counter())[num] > 0:
            prov_counts.append(("mb", mb_by_day[day][num]))

    if total >= 3 and len(prov_counts) >= 2:
        prov_counts.sort(key=lambda x: (-x[1], x[0]))
        detail = " ".join(f"{p} {c}" for p, c in prov_counts)
        return f"{total} {detail}"
    else:
        labels = [p for p, _ in prov_counts]
        if not labels:
            labels = labels_for_num_on_day_names(
                num,
                mb_by_day.get(day, Counter()) if day != day7 else mb_by_day7,
                mt_prov_by_day.get(day, {}) if day != day7 else mt_prov_by_day7
            )
        label_str = " ".join(labels) if labels else "—"
        return f"{total} {label_str}"

# === MN: helper chi tiết theo ngày (chỉ MN) ===
def make_per_day_detail_line_mn(
    num: str,
    day: str,
    base_days: List[str],
    day7: str,
    mn_freq_by_day: Dict[str, Counter],
    mn_prov_by_day: Dict[str, Dict[str, Counter]],
    mn_freq7: Counter,
    mn_prov_by_day7: Dict[str, Counter],
) -> str:
    if day == day7:
        total = mn_freq7[num]
        prov_counts = []
        for prov, cnt in mn_prov_by_day7.items():
            c = cnt[num]
            if c > 0:
                prov_counts.append((prov, c))
    else:
        total = mn_freq_by_day[day][num]
        prov_counts = []
        for prov, cnt in mn_prov_by_day.get(day, {}).items():
            c = cnt[num]
            if c > 0:
                prov_counts.append((prov, c))

    if total >= 3 and len(prov_counts) >= 2:
        prov_counts.sort(key=lambda x: (-x[1], x[0]))
        detail = " ".join(f"{p} {c}" for p, c in prov_counts)
        return f"{total} {detail}"
    else:
        labels = [p for p, _ in prov_counts]
        if not labels:
            labels = labels_for_num_on_day_mn(
                num,
                mn_prov_by_day.get(day, {}) if day != day7 else mn_prov_by_day7
            )
        label_str = " ".join(labels) if labels else "—"
        return f"{total} {label_str}"

# =========================
# THỐNG KÊ THEO TỈNH CHO SỐ (tính THEO SỐ LẦN XUẤT HIỆN)
# =========================
def province_occurrence_stats_map(
    nums_common: List[str],
    all_days: List[str],
    mt_prov_by_day_all: Dict[str, Dict[str, Counter]],
    mb_by_day_all: Dict[str, Counter],
    only_positive: bool = True,
) -> Dict[str, List[Tuple[str, str]]]:
    provinces = set()
    for d in all_days:
        provinces.update(mt_prov_by_day_all.get(d, {}).keys())
    provinces = sorted(provinces)

    result: Dict[str, List[Tuple[str, str]]] = {}
    for num in nums_common:
        total = 0
        prov_counts: List[Tuple[str, int]] = []
        for prov in provinces:
            c = 0
            for d in all_days:
                c += mt_prov_by_day_all.get(d, {}).get(prov, Counter())[num]
            prov_counts.append((prov, c))
            total += c
        c_mb = sum(mb_by_day_all.get(d, Counter())[num] for d in all_days)
        total += c_mb
        prov_counts.append(("mb", c_mb))

        if only_positive:
            prov_counts = [(p, c) for (p, c) in prov_counts if c > 0]

        prov_counts.sort(key=lambda x: (-x[1], x[0]))
        rows = [(p, f"{c}/{total if total>0 else 0}") for (p, c) in prov_counts]
        result[num] = rows
    return result

# === MN: thống kê theo tỉnh cho MN (không MB) ===
def province_occurrence_stats_map_mn(
    nums_common: List[str],
    all_days: List[str],
    mn_prov_by_day_all: Dict[str, Dict[str, Counter]],
    only_positive: bool = True,
) -> Dict[str, List[Tuple[str, str]]]:
    provinces = set()
    for d in all_days:
        provinces.update(mn_prov_by_day_all.get(d, {}).keys())
    provinces = sorted(provinces)

    result: Dict[str, List[Tuple[str, str]]] = {}
    for num in nums_common:
        total = 0
        prov_counts: List[Tuple[str, int]] = []
        for prov in provinces:
            c = 0
            for d in all_days:
                c += mn_prov_by_day_all.get(d, {}).get(prov, Counter())[num]
            prov_counts.append((prov, c))
            total += c

        if only_positive:
            prov_counts = [(p, c) for (p, c) in prov_counts if c > 0]

        prov_counts.sort(key=lambda x: (-x[1], x[0]))
        rows = [(p, f"{c}/{total if total>0 else 0}") for (p, c) in prov_counts]
        result[num] = rows
    return result

# =========================
# Ghi Google Sheet (kết luận 3 cột + thống kê + LIST RÚT GỌN tách 2 block)
# =========================
def write_conclusions_to_sheet_3col(
    # --- MT + MB ---
    appear: List[str],
    absent: List[str],
    base_days: List[str],
    day7: str,
    freq_by_day: Dict[str, Counter],
    mn_by_day: Dict[str, Counter],  # tổng MT theo ngày
    mb_by_day: Dict[str, Counter],
    mt_prov_by_day: Dict[str, Dict[str, Counter]],
    mt_prov_by_day7: Dict[str, Counter],
    mb_by_day7: Counter,
    freq7: Counter,
    stats_appear_map: Dict[str, List[Tuple[str, str]]],
    stats_absent_map: Dict[str, List[Tuple[str, str]]],
    top1_nums: List[str],
    top2_nums: List[str],
    stats_top1_map: Dict[str, List[Tuple[str, str]]],
    stats_top2_map: Dict[str, List[Tuple[str, str]]],
    top1_total_count: int,
    top2_total_count: int,
    hot_day7_nums: List[str],

    # --- LIST RÚT GỌN (tách 2 block) ---
    daily_compact_rows_mt_mb: List[Tuple[str, str, str]],  # MT+MB
    daily_compact_rows_mn: List[Tuple[str, str, str]],     # MN

    # --- MN ---
    appear_mn: List[str],
    absent_mn: List[str],
    mn_base_days: List[str],
    mn_day7: str,
    mn_freq_by_day: Dict[str, Counter],
    mn_prov_by_day: Dict[str, Dict[str, Counter]],
    mn_prov_by_day7: Dict[str, Counter],
    mn_freq7: Counter,
    stats_appear_map_mn: Dict[str, List[Tuple[str, str]]],
    stats_absent_map_mn: Dict[str, List[Tuple[str, str]]],
    top1_nums_mn: List[str],
    top2_nums_mn: List[str],
    stats_top1_map_mn: Dict[str, List[Tuple[str, str]]],
    stats_top2_map_mn: Dict[str, List[Tuple[str, str]]],
    top1_total_count_mn: int,
    top2_total_count_mn: int,
    hot_day7_nums_mn: List[str],

    # --- sheet params ---
    spreadsheet_key: str,
    worksheet_name: str,
    service_account_json: str = "ggsheet.json"
):
    day_label = f"ngày {day7}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    values: List[List[str]] = []
    # Header
    values += [[f"KẾT LUẬN (3 cột) — generated {now_str}", day_label, ""]]
    values += [["num", "mục", "giá trị"]]

    # Helper MT+MB
    def conclusion_block_for_num(num: str, include_day: bool) -> List[List[str]]:
        rows: List[List[str]] = []
        for i, d in enumerate(base_days, start=1):
            rows.append([num, f"ngày{i}", make_per_day_detail_line(
                num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            )])
        if include_day:
            rows.append([num, day_label, make_per_day_detail_line(
                num, day7, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            )])
        else:
            rows.append([num, day_label, "0"])
        total_prev = sum(freq_by_day[d][num] for d in base_days)
        today_cnt = freq7[num] if include_day else 0
        rows.append([num, f"tổng các ngày trước / {day_label}", f"{total_prev}/{today_cnt}"])
        return rows

    # ==== Appear MT+MB
    values += [[""], [f"— (MIỀN TRUNG + MB) SỐ CHUNG CÓ XUẤT HIỆN {day_label.upper()} —"], ["num", "mục", "giá trị"]]
    for num in appear:
        values += conclusion_block_for_num(num, include_day=True)
        for prov, ratio in stats_appear_map.get(num, []):
            values += [[num, prov, ratio]]
        values += [[""]]

    # ==== Absent MT+MB
    values += [[""], [f"— (MIỀN TRUNG + MB) SỐ CHUNG KHÔNG XUẤT HIỆN {day_label.upper()} —"], ["num", "mục", "giá trị"]]
    for num in absent:
        values += conclusion_block_for_num(num, include_day=False)
        for prov, ratio in stats_absent_map.get(num, []):
            values += [[num, prov, ratio]]
        values += [[""]]

    # ==== TOP 7-DAY MOST FREQUENT MT+MB ====
    if top1_nums:
        values += [[""], [f"— (MT+MB) SỐ XUẤT HIỆN NHIỀU NHẤT TRONG NHÓM NGÀY —"], ["num", "mục", "giá trị"]]
        for num in top1_nums:
            values += conclusion_block_for_num(num, include_day=True)
            for prov, ratio in stats_top1_map.get(num, []):
                values += [[num, prov, ratio]]
            values += [[""]]

    if top2_nums:
        values += [[""], [f"— (MT+MB) SỐ XUẤT HIỆN NHIỀU THỨ NHÌ TRONG NHÓM NGÀY —"], ["num", "mục", "giá trị"]]
        for num in top2_nums:
            values += conclusion_block_for_num(num, include_day=True)
            for prov, ratio in stats_top2_map.get(num, []):
                values += [[num, prov, ratio]]
            values += [[""]]

    # ==== HOT (>=2) {day_label} MT+MB ====
    if hot_day7_nums:
        values += [[""], [f"— (MT+MB) SỐ {day_label.upper()} (>=2 LẦN) & ĐỐI CHIẾU CÁC NGÀY TRƯỚC —"], ["num", "mục", "giá trị"]]
        for num in hot_day7_nums:
            prov_counts7 = []
            for prov, cnt in mt_prov_by_day7.items():
                c = cnt[num]
                if c > 0:
                    prov_counts7.append((prov, c))
            if mb_by_day7[num] > 0:
                prov_counts7.append(("mb", mb_by_day7[num]))
            prov_counts7.sort(key=lambda x: (-x[1], x[0]))
            today_only = sum(c for _, c in prov_counts7)
            brk = " ".join(f"{p} {c}" for p, c in prov_counts7) if prov_counts7 else "—"

            total_prev = sum(freq_by_day[d][num] for d in base_days)
            values += [[num, day_label, f"{today_only} {brk}"]]
            values += [[num, f"tổng các ngày trước / {day_label}", f"{total_prev}/{today_only}"]]
            any_line = False
            for i, d in enumerate(base_days, start=1):
                if freq_by_day[d][num] > 0:
                    any_line = True
                    detail = make_per_day_detail_line(
                        num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                        mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
                    )
                    values += [[num, f"ngày{i}", detail]]
            if not any_line:
                values += [[num, "các ngày xuất hiện trong các ngày trước", "—"]]
            values += [[""]]

    # ==== MIỀN NAM (bổ sung NGAY BÊN DƯỚI) ====
    def conclusion_block_for_num_mn(num: str, include_day: bool) -> List[List[str]]:
        rows: List[List[str]] = []
        for i, d in enumerate(mn_base_days, start=1):
            rows.append([num, f"ngày{i}", make_per_day_detail_line_mn(
                num, d, mn_base_days, mn_day7, mn_freq_by_day, mn_prov_by_day,
                mn_freq7, mn_prov_by_day7
            )])
        if include_day:
            rows.append([num, day_label, make_per_day_detail_line_mn(
                num, mn_day7, mn_base_days, mn_day7, mn_freq_by_day, mn_prov_by_day,
                mn_freq7, mn_prov_by_day7
            )])
        else:
            rows.append([num, day_label, "0"])
        total_prev = sum(mn_freq_by_day[d][num] for d in mn_base_days)
        today_cnt = mn_freq7[num] if include_day else 0
        rows.append([num, f"tổng các ngày trước / {day_label}", f"{total_prev}/{today_cnt}"])
        return rows

    # Appear MN
    values += [[""], [f"— (MIỀN NAM) SỐ CHUNG CÓ XUẤT HIỆN {day_label.upper()} —"], ["num", "mục", "giá trị"]]
    for num in appear_mn:
        values += conclusion_block_for_num_mn(num, include_day=True)
        for prov, ratio in stats_appear_map_mn.get(num, []):
            values += [[num, prov, ratio]]
        values += [[""]]

    # Absent MN
    values += [[""], [f"— (MIỀN NAM) SỐ CHUNG KHÔNG XUẤT HIỆN {day_label.upper()} —"], ["num", "mục", "giá trị"]]
    for num in absent_mn:
        values += conclusion_block_for_num_mn(num, include_day=False)
        for prov, ratio in stats_absent_map_mn.get(num, []):
            values += [[num, prov, ratio]]
        values += [[""]]

    # TOP MN
    if top1_nums_mn:
        values += [[""], [f"— (MIỀN NAM) SỐ XUẤT HIỆN NHIỀU NHẤT TRONG NHÓM NGÀY —"], ["num", "mục", "giá trị"]]
        for num in top1_nums_mn:
            values += conclusion_block_for_num_mn(num, include_day=True)
            for prov, ratio in stats_top1_map_mn.get(num, []):
                values += [[num, prov, ratio]]
            values += [[""]]
    if top2_nums_mn:
        values += [[""], [f"— (MIỀN NAM) SỐ XUẤT HIỆN NHIỀU THỨ NHÌ TRONG NHÓM NGÀY —"], ["num", "mục", "giá trị"]]
        for num in top2_nums_mn:
            values += conclusion_block_for_num_mn(num, include_day=True)
            for prov, ratio in stats_top2_map_mn.get(num, []):
                values += [[num, prov, ratio]]
            values += [[""]]

    # HOT {day_label} MN
    if hot_day7_nums_mn:
        values += [[""], [f"— (MIỀN NAM) SỐ {day_label.upper()} (>=2 LẦN) & ĐỐI CHIẾU CÁC NGÀY TRƯỚC —"], ["num", "mục", "giá trị"]]
        for num in hot_day7_nums_mn:
            prov_counts7 = []
            for prov, cnt in mn_prov_by_day7.items():
                c = cnt[num]
                if c > 0:
                    prov_counts7.append((prov, c))
            prov_counts7.sort(key=lambda x: (-x[1], x[0]))
            today_only = sum(c for _, c in prov_counts7)
            brk = " ".join(f"{p} {c}" for p, c in prov_counts7) if prov_counts7 else "—"

            total_prev = sum(mn_freq_by_day[d][num] for d in mn_base_days)
            values += [[num, day_label, f"{today_only} {brk}"]]
            values += [[num, f"tổng các ngày trước / {day_label}", f"{total_prev}/{today_only}"]]
            any_line = False
            for i, d in enumerate(mn_base_days, start=1):
                if mn_freq_by_day[d][num] > 0:
                    any_line = True
                    detail = make_per_day_detail_line_mn(
                        num, d, mn_base_days, mn_day7,
                        mn_freq_by_day, mn_prov_by_day,
                        mn_freq7, mn_prov_by_day7
                    )
                    values += [[num, f"ngày{i}", detail]]
            if not any_line:
                values += [[num, "các ngày xuất hiện trong các ngày trước", "—"]]
            values += [[""]]

    # ==== LIST RÚT GỌN (ngày - tỉnh - list xuống dòng trong 1 ô) ====
    # Block 1: MT + MB
    values += [[""], ["— LIST RÚT GỌN (ngày - tỉnh - list xuống dòng trong 1 ô) —\tmiền trung và miền bắc"], ["ngày", "tỉnh", "list"]]
    for d, prov, cell_text in daily_compact_rows_mt_mb:
        values += [[d, prov, cell_text]]

    # Block 2: MN
    values += [[""], ["— LIST RÚT GỌN (ngày - tỉnh - list xuống dòng trong 1 ô) —\tmiền nam"], ["ngày", "tỉnh", "list"]]
    for d, prov, cell_text in daily_compact_rows_mn:
        values += [[d, prov, cell_text]]

    # Ghi ra Google Sheet (đẩy dữ liệu cũ sang phải 5 cột)
    gc = gspread.service_account(filename=service_account_json)
    sh = gc.open_by_key(spreadsheet_key)
    ws = sh.worksheet(worksheet_name)

    sh.batch_update({
        "requests": [{
            "insertDimension": {
                "range": {
                    "sheetId": ws.id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,   # trước cột A
                    "endIndex": 5      # chèn 5 cột
                },
                "inheritFromBefore": False
            }
        }]
    })

    ws.update(range_name="A1", values=values, value_input_option="RAW")

# =========================
# MAIN
# =========================
if __name__ == "__main__":
    # ==> Bạn thêm/bớt ngày thoải mái ở đây:
    base_days = [
    "17-10-2016",    
    "16-10-2017",
    "15-10-2018",
    "14-10-2019",
    "21-10-2024",



]
    day7 = "20-10-2025"
    all_days = base_days + [day7]

    # ======= THỐNG KÊ/KẾT LUẬN =======
    # --- MT + MB ---
    mn_by_day: Dict[str, Counter] = {}      # tổng MT theo ngày
    mb_by_day: Dict[str, Counter] = {}
    freq_by_day: Dict[str, Counter] = {}    # gộp MT + MB theo ngày
    mt_prov_by_day: Dict[str, Dict[str, Counter]] = {}

    # LIST RÚT GỌN (tách 2 block)
    daily_compact_rows_mt_mb: List[Tuple[str, str, str]] = []  # MT + MB
    daily_compact_rows_mn: List[Tuple[str, str, str]] = []     # MN

    # --- MIỀN NAM ---
    mn_south_by_day: Dict[str, Counter] = {}                  # tổng MN theo ngày
    mn_south_prov_by_day: Dict[str, Dict[str, Counter]] = {}  # theo tỉnh (MN)

    # các ngày trước
    for d in base_days:
        # MT
        per_prov_list = fetch_mt_last2_by_province(d)  # province -> [nums]
        for prov, arr in per_prov_list.items():
            cell = "\n".join(arr) if arr else "—"
            daily_compact_rows_mt_mb.append((d, prov, cell))
        per_prov_counter = {p: Counter(v) for p, v in per_prov_list.items()}
        mt_prov_by_day[d] = per_prov_counter

        # MB
        mb_nums = fetch_mb_last2(make_url_mb(d))
        cell_mb = "\n".join(mb_nums) if mb_nums else "—"
        daily_compact_rows_mt_mb.append((d, "mb", cell_mb))

        # MN
        per_prov_list_mn = fetch_mn_last2_by_province(d)
        for prov, arr in per_prov_list_mn.items():
            cell = "\n".join(arr) if arr else "—"
            daily_compact_rows_mn.append((d, prov, cell))
        per_prov_counter_mn = {p: Counter(v) for p, v in per_prov_list_mn.items()}
        mn_south_prov_by_day[d] = per_prov_counter_mn

        # Gộp theo ngày
        mt_nums_agg = []
        for arr in per_prov_list.values():
            mt_nums_agg.extend(arr)
        mn_by_day[d] = Counter(mt_nums_agg)

        mn_nums_agg = []
        for arr in per_prov_list_mn.values():
            mn_nums_agg.extend(arr)
        mn_south_by_day[d] = Counter(mn_nums_agg)

        mb_by_day[d] = Counter(mb_nums)
        freq_by_day[d] = Counter(mt_nums_agg + mb_nums)  # (MT+MB)

    # ngày đối chiếu
    per_prov7_list = fetch_mt_last2_by_province(day7)
    for prov, arr in per_prov7_list.items():
        cell = "\n".join(arr) if arr else "—"
        daily_compact_rows_mt_mb.append((day7, prov, cell))
    mt_prov_by_day7 = {p: Counter(v) for p, v in per_prov7_list.items()}

    mb_nums7 = fetch_mb_last2(make_url_mb(day7))
    cell_mb7 = "\n".join(mb_nums7) if mb_nums7 else "—"
    daily_compact_rows_mt_mb.append((day7, "mb", cell_mb7))

    # MN ngày đối chiếu
    per_prov7_list_mn = fetch_mn_last2_by_province(day7)
    for prov, arr in per_prov7_list_mn.items():
        cell = "\n".join(arr) if arr else "—"
        daily_compact_rows_mn.append((day7, prov, cell))
    mn_prov_by_day7 = {p: Counter(v) for p, v in per_prov7_list_mn.items()}

    # Tổng hợp counter ngày đối chiếu
    mt_nums7_agg = []
    for arr in per_prov7_list.values():
        mt_nums7_agg.extend(arr)
    freq7 = Counter(mt_nums7_agg + mb_nums7)
    mb_by_day7 = Counter(mb_nums7)

    mn_nums7_agg = []
    for arr in per_prov7_list_mn.values():
        mn_nums7_agg.extend(arr)
    mn_freq7 = Counter(mn_nums7_agg)

    # Số chung các ngày trước — MT+MB
    common_prev = sorted(
        set.intersection(*(set(freq_by_day[d].keys()) for d in base_days)),
        key=int
    )
    appear = [n for n in common_prev if freq7[n] > 0]
    absent = [n for n in common_prev if freq7[n] == 0]

    # Số chung các ngày trước — MN
    common_prev_mn = sorted(
        set.intersection(*(set(mn_south_by_day[d].keys()) for d in base_days)),
        key=int
    )
    appear_mn = [n for n in common_prev_mn if mn_freq7[n] > 0]
    absent_mn = [n for n in common_prev_mn if mn_freq7[n] == 0]

    # Map thống kê theo tỉnh
    mt_prov_by_day_all = {**mt_prov_by_day, day7: mt_prov_by_day7}
    mb_by_day_all = {**mb_by_day, day7: mb_by_day7}
    stats_appear_map = province_occurrence_stats_map(appear, all_days, mt_prov_by_day_all, mb_by_day_all)
    stats_absent_map = province_occurrence_stats_map(absent, all_days, mt_prov_by_day_all, mb_by_day_all)

    mn_prov_by_day_all = {**mn_south_prov_by_day, day7: mn_prov_by_day7}
    stats_appear_map_mn = province_occurrence_stats_map_mn(appear_mn, all_days, mn_prov_by_day_all)
    stats_absent_map_mn = province_occurrence_stats_map_mn(absent_mn, all_days, mn_prov_by_day_all)

    # ======= Console (nhãn động theo day7) =======
    day_label = f"ngày {day7}"

    print(f"\n=== (MT+MB) SỐ CHUNG CÓ XUẤT HIỆN {day_label.upper()} ===")
    for num in appear:
        print(num)
        for i, d in enumerate(base_days, start=1):
            detail = make_per_day_detail_line(
                num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            )
            print(f"ngày{i}: {detail}")
        print(f"{day_label}: " + make_per_day_detail_line(
            num, day7, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
            mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
        ))
        total_prev = sum(freq_by_day[d][num] for d in base_days)
        today_cnt = freq7[num]
        print(f"tổng các ngày trước / {day_label}: {total_prev}/{today_cnt}")
        for prov, ratio in stats_appear_map.get(num, []):
            print(f"{prov} {ratio}")
        print("")

    print(f"=== (MT+MB) SỐ CHUNG KHÔNG XUẤT HIỆN {day_label.upper()} ===")
    for num in absent:
        print(num)
        for i, d in enumerate(base_days, start=1):
            detail = make_per_day_detail_line(
                num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            )
            print(f"ngày{i}: {detail}")
        print(f"{day_label}: 0")
        total_prev = sum(freq_by_day[d][num] for d in base_days)
        print(f"tổng các ngày trước / {day_label}: {total_prev}/0")
        for prov, ratio in stats_absent_map.get(num, []):
            print(f"{prov} {ratio}")
        print("")

    # TOP (MT+MB)
    total_counter = Counter()
    for d in base_days:
        total_counter += freq_by_day[d]
    total_counter += freq7

    top1_nums: List[str] = []
    top2_nums: List[str] = []
    top1_total = 0
    top2_total = 0
    if total_counter:
        max1 = max(total_counter.values())
        top1_nums = sorted([n for n, c in total_counter.items() if c == max1], key=int)
        top1_total = max1
        remaining = [c for n, c in total_counter.items() if c < max1]
        if remaining:
            max2 = max(remaining)
            top2_nums = sorted([n for n, c in total_counter.items() if c == max2], key=int)
            top2_total = max2
    stats_top1_map = province_occurrence_stats_map(top1_nums, all_days, mt_prov_by_day_all, mb_by_day_all)
    stats_top2_map = province_occurrence_stats_map(top2_nums, all_days, mt_prov_by_day_all, mb_by_day_all)

    if top1_nums:
        print(f"=== (MT+MB) SỐ XUẤT HIỆN NHIỀU NHẤT TRONG NHÓM NGÀY ===")
        for num in top1_nums:
            print(num)
            for i, d in enumerate(base_days, start=1):
                print(f"ngày{i}: " + make_per_day_detail_line(
                    num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                    mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
                ))
            print(f"{day_label}: " + make_per_day_detail_line(
                num, day7, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            ))
            total_prev = sum(freq_by_day[d][num] for d in base_days)
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{freq7[num]}")
            for prov, ratio in stats_top1_map.get(num, []):
                print(f"{prov} {ratio}")
            print("")

    if top2_nums:
        print(f"=== (MT+MB) SỐ XUẤT HIỆN NHIỀU THỨ NHÌ TRONG NHÓM NGÀY ===")
        for num in top2_nums:
            print(num)
            for i, d in enumerate(base_days, start=1):
                print(f"ngày{i}: " + make_per_day_detail_line(
                    num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                    mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
                ))
            print(f"{day_label}: " + make_per_day_detail_line(
                num, day7, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
            ))
            total_prev = sum(freq_by_day[d][num] for d in base_days)
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{freq7[num]}")
            for prov, ratio in stats_top2_map.get(num, []):
                print(f"{prov} {ratio}")
            print("")

    # ======= HOT (>=2) {day_label} MT+MB =======
    hot_day7_nums = sorted([n for n, c in freq7.items() if c >= 2], key=lambda x: (-freq7[x], int(x)))
    if hot_day7_nums:
        print(f"=== (MT+MB) SỐ {day_label.upper()} (>=2 LẦN) & ĐỐI CHIẾU CÁC NGÀY TRƯỚC ===")
        for num in hot_day7_nums:
            prov_counts7 = []
            for prov, cnt in mt_prov_by_day7.items():
                c = cnt[num]
                if c > 0:
                    prov_counts7.append((prov, c))
            if mb_by_day7[num] > 0:
                prov_counts7.append(("mb", mb_by_day7[num]))
            prov_counts7.sort(key=lambda x: (-x[1], x[0]))
            today_only = sum(c for _, c in prov_counts7)
            brk = " ".join(f"{p} {c}" for p, c in prov_counts7) if prov_counts7 else "—"

            total_prev = sum(freq_by_day[d][num] for d in base_days)
            print(num)
            print(f"{day_label}: {today_only} {brk}")
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{today_only}")
            print("các ngày xuất hiện trong các ngày trước")
            for i, d in enumerate(base_days, start=1):
                if freq_by_day[d][num] > 0:
                    print(f"ngày{i}: " + make_per_day_detail_line(
                        num, d, base_days, day7, freq_by_day, mn_by_day, mb_by_day,
                        mt_prov_by_day, freq7, mt_prov_by_day7, mb_by_day7
                    ))
            print("")

    # ======= TOP/ HOT cho MIỀN NAM =======
    total_counter_mn = Counter()
    for d in base_days:
        total_counter_mn += mn_south_by_day[d]
    total_counter_mn += mn_freq7

    top1_nums_mn: List[str] = []
    top2_nums_mn: List[str] = []
    top1_total_mn = 0
    top2_total_mn = 0
    if total_counter_mn:
        max1 = max(total_counter_mn.values())
        top1_nums_mn = sorted([n for n, c in total_counter_mn.items() if c == max1], key=int)
        top1_total_mn = max1
        remaining_mn = [c for n, c in total_counter_mn.items() if c < max1]
        if remaining_mn:
            max2 = max(remaining_mn)
            top2_nums_mn = sorted([n for n, c in total_counter_mn.items() if c == max2], key=int)
            top2_total_mn = max2

    stats_top1_map_mn = province_occurrence_stats_map_mn(top1_nums_mn, all_days, mn_prov_by_day_all)
    stats_top2_map_mn = province_occurrence_stats_map_mn(top2_nums_mn, all_days, mn_prov_by_day_all)

    print(f"=== (MIỀN NAM) SỐ CHUNG CÓ XUẤT HIỆN {day_label.upper()} ===")
    for num in appear_mn:
        print(num)
        for i, d in enumerate(base_days, start=1):
            print(f"ngày{i}: " + make_per_day_detail_line_mn(
                num, d, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
            ))
        print(f"{day_label}: " + make_per_day_detail_line_mn(
            num, day7, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
        ))
        total_prev = sum(mn_south_by_day[d][num] for d in base_days)
        print(f"tổng các ngày trước / {day_label}: {total_prev}/{mn_freq7[num]}")
        for prov, ratio in stats_appear_map_mn.get(num, []):
            print(f"{prov} {ratio}")
        print("")

    print(f"=== (MIỀN NAM) SỐ CHUNG KHÔNG XUẤT HIỆN {day_label.upper()} ===")
    for num in absent_mn:
        print(num)
        for i, d in enumerate(base_days, start=1):
            print(f"ngày{i}: " + make_per_day_detail_line_mn(
                num, d, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
            ))
        print(f"{day_label}: 0")
        total_prev = sum(mn_south_by_day[d][num] for d in base_days)
        print(f"tổng các ngày trước / {day_label}: {total_prev}/0")
        for prov, ratio in stats_absent_map_mn.get(num, []):
            print(f"{prov} {ratio}")
        print("")

    if top1_nums_mn:
        print(f"=== (MIỀN NAM) SỐ XUẤT HIỆN NHIỀU NHẤT TRONG NHÓM NGÀY ===")
        for num in top1_nums_mn:
            print(num)
            for i, d in enumerate(base_days, start=1):
                print(f"ngày{i}: " + make_per_day_detail_line_mn(
                    num, d, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
                ))
            print(f"{day_label}: " + make_per_day_detail_line_mn(
                num, day7, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
            ))
            total_prev = sum(mn_south_by_day[d][num] for d in base_days)
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{mn_freq7[num]}")
            for prov, ratio in stats_top1_map_mn.get(num, []):
                print(f"{prov} {ratio}")
            print("")

    if top2_nums_mn:
        print(f"=== (MIỀN NAM) SỐ XUẤT HIỆN NHIỀU THỨ NHÌ TRONG NHÓM NGÀY ===")
        for num in top2_nums_mn:
            print(num)
            for i, d in enumerate(base_days, start=1):
                print(f"ngày{i}: " + make_per_day_detail_line_mn(
                    num, d, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
                ))
            print(f"{day_label}: " + make_per_day_detail_line_mn(
                num, day7, base_days, day7, mn_south_by_day, mn_south_prov_by_day, mn_freq7, mn_prov_by_day7
            ))
            total_prev = sum(mn_south_by_day[d][num] for d in base_days)
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{mn_freq7[num]}")
            for prov, ratio in stats_top2_map_mn.get(num, []):
                print(f"{prov} {ratio}")
            print("")

    hot_day7_nums_mn = sorted([n for n, c in mn_freq7.items() if c >= 2], key=lambda x: (-mn_freq7[x], int(x)))
    if hot_day7_nums_mn:
        print(f"=== (MIỀN NAM) SỐ {day_label.upper()} (>=2 LẦN) & ĐỐI CHIẾU CÁC NGÀY TRƯỚC ===")
        for num in hot_day7_nums_mn:
            prov_counts7 = []
            for prov, cnt in mn_prov_by_day7.items():
                c = cnt[num]
                if c > 0:
                    prov_counts7.append((prov, c))
            prov_counts7.sort(key=lambda x: (-x[1], x[0]))
            today_only = sum(c for _, c in prov_counts7)
            brk = " ".join(f"{p} {c}" for p, c in prov_counts7) if prov_counts7 else "—"

            total_prev = sum(mn_south_by_day[d][num] for d in base_days)
            print(num)
            print(f"{day_label}: {today_only} {brk}")
            print(f"tổng các ngày trước / {day_label}: {total_prev}/{today_only}")
            print("các ngày xuất hiện trong các ngày trước")
            for i, d in enumerate(base_days, start=1):
                if mn_south_by_day[d][num] > 0:
                    print(f"ngày{i}: " + make_per_day_detail_line_mn(
                        num, d, base_days, day7,
                        mn_south_by_day, mn_south_prov_by_day,
                        mn_freq7, mn_prov_by_day7
                    ))
            print("")

    # ======= GHI RA GOOGLE SHEET (2 block LIST RÚT GỌN) =======
    SPREADSHEET_KEY = "1xnUVGoRK3h9q_UjCfSUXgguSPvwXgYuW_WFjR78PDbI"
    WORKSHEET_NAME = "Sheet1"

    write_conclusions_to_sheet_3col(
        # --- MT+MB ---
        appear=appear,
        absent=absent,
        base_days=base_days,
        day7=day7,
        freq_by_day=freq_by_day,
        mn_by_day=mn_by_day,
        mb_by_day=mb_by_day,
        mt_prov_by_day=mt_prov_by_day,
        mt_prov_by_day7=mt_prov_by_day7,
        mb_by_day7=mb_by_day7,
        freq7=freq7,
        stats_appear_map=stats_appear_map,
        stats_absent_map=stats_absent_map,
        top1_nums=top1_nums,
        top2_nums=top2_nums,
        stats_top1_map=stats_top1_map,
        stats_top2_map=stats_top2_map,
        top1_total_count=top1_total,
        top2_total_count=top2_total,
        hot_day7_nums=hot_day7_nums,

        # --- 2 LIST MỚI ---
        daily_compact_rows_mt_mb=daily_compact_rows_mt_mb,
        daily_compact_rows_mn=daily_compact_rows_mn,

        # --- MN ---
        appear_mn=appear_mn,
        absent_mn=absent_mn,
        mn_base_days=base_days,
        mn_day7=day7,
        mn_freq_by_day=mn_south_by_day,
        mn_prov_by_day=mn_south_prov_by_day,
        mn_prov_by_day7=mn_prov_by_day7,
        mn_freq7=mn_freq7,
        stats_appear_map_mn=stats_appear_map_mn,
        stats_absent_map_mn=stats_absent_map_mn,
        top1_nums_mn=top1_nums_mn,
        top2_nums_mn=top2_nums_mn,
        stats_top1_map_mn=stats_top1_map_mn,
        stats_top2_map_mn=stats_top2_map_mn,
        top1_total_count_mn=top1_total_mn,
        top2_total_count_mn=top2_total_mn,
        hot_day7_nums_mn=hot_day7_nums_mn,

        # sheet
        spreadsheet_key=SPREADSHEET_KEY,
        worksheet_name=WORKSHEET_NAME,
        service_account_json="ggsheet.json"
    )
