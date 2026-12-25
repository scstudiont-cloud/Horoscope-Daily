import math
import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Tra Cứu Tử Vi - Cát Hung Theo Mệnh Chủ",
    page_icon="🌙",
    layout="wide",
)

# ==============================================================================
# 1. THUẬT TOÁN ĐỔI LỊCH DƯƠNG - ÂM VIỆT NAM (HỒ NGỌC ĐỨC, MÚI GIỜ +7)
# ==============================================================================
PI = math.pi

def jd_from_date(dd: int, mm: int, yy: int) -> int:
    a = (14 - mm) // 12
    y = yy + 4800 - a
    m = mm + 12 * a - 3
    jd = (
        dd
        + (153 * m + 2) // 5
        + 365 * y
        + y // 4
        - y // 100
        + y // 400
        - 32045
    )
    if jd < 2299161:
        jd = dd + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083
    return jd

def new_moon(k: int) -> float:
    T = k / 1236.85
    T2 = T * T
    T3 = T2 * T
    dr = PI / 180.0
    Jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3
    Jd1 += 0.00033 * math.sin((166.56 + 132.87 * T - 0.009173 * T2) * dr)
    M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3
    Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3
    F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3
    C1 = (
        (0.1734 - 0.000393 * T) * math.sin(M * dr)
        + 0.0021 * math.sin(2 * dr * M)
        - 0.4068 * math.sin(Mpr * dr)
        + 0.0161 * math.sin(dr * 2 * Mpr)
        - 0.0004 * math.sin(dr * 3 * Mpr)
        + 0.0104 * math.sin(dr * 2 * F)
        - 0.0051 * math.sin(dr * (M + Mpr))
        - 0.0074 * math.sin(dr * (M - Mpr))
        + 0.0004 * math.sin(dr * (2 * F + M))
        - 0.0004 * math.sin(dr * (2 * F - M))
        - 0.0006 * math.sin(dr * (2 * F + Mpr))
        + 0.0010 * math.sin(dr * (2 * F - Mpr))
        + 0.0005 * math.sin(dr * (2 * Mpr + M))
    )
    deltat = (
        0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
        if T < -11
        else -0.000278 + 0.000265 * T + 0.000262 * T2
    )
    return Jd1 + C1 - deltat

def get_new_moon_day(k: int, time_zone: float = 7.0) -> int:
    return int(new_moon(k) + 0.5 + time_zone / 24.0)

def sun_longitude(jdn: float) -> float:
    T = (jdn - 2451545.0) / 36525.0
    T2 = T * T
    dr = PI / 180.0
    M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2
    L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2
    DL = (
        (1.914600 - 0.004817 * T - 0.000014 * T2) * math.sin(dr * M)
        + (0.019993 - 0.000101 * T) * math.sin(dr * 2 * M)
        + 0.000290 * math.sin(dr * 3 * M)
    )
    L = (L0 + DL) * dr
    L = L - PI * 2 * int(L / (PI * 2))
    return L

def get_sun_longitude(day_number: int, time_zone: float = 7.0) -> int:
    return int(sun_longitude(day_number - 0.5 - time_zone / 24.0) / PI * 6)

def get_lunar_month_11(yy: int, time_zone: float = 7.0) -> int:
    off = jd_from_date(31, 12, yy) - 2415021
    k = int(off / 29.530588853)
    nm = get_new_moon_day(k, time_zone)
    if get_sun_longitude(nm, time_zone) >= 9:
        nm = get_new_moon_day(k - 1, time_zone)
    return nm

def get_leap_month_offset(a11: int, time_zone: float = 7.0) -> int:
    k = int((a11 - 2415021.076998695) / 29.530588853 + 0.5)
    last = 0
    i = 1
    arc = get_sun_longitude(get_new_moon_day(k + i, time_zone), time_zone)
    while True:
        last = arc
        i += 1
        arc = get_sun_longitude(get_new_moon_day(k + i, time_zone), time_zone)
        if not (arc != last and i < 14):
            break
    return i - 1

def solar_to_lunar(dd: int, mm: int, yy: int, time_zone: float = 7.0):
    day_number = jd_from_date(dd, mm, yy)
    k = int((day_number - 2415021.076998695) / 29.530588853)
    month_start = get_new_moon_day(k + 1, time_zone)
    if month_start > day_number:
        month_start = get_new_moon_day(k, time_zone)
    a11 = get_lunar_month_11(yy, time_zone)
    b11 = a11
    if a11 >= month_start:
        lunar_year = yy
        a11 = get_lunar_month_11(yy - 1, time_zone)
    else:
        lunar_year = yy + 1
        b11 = get_lunar_month_11(yy + 1, time_zone)
    lunar_day = day_number - month_start + 1
    diff = int((month_start - a11) / 29)
    lunar_leap = 0
    lunar_month = diff + 11
    if b11 - a11 > 365:
        leap_month_diff = get_leap_month_offset(a11, time_zone)
        if diff >= leap_month_diff:
            lunar_month = diff + 10
            if diff == leap_month_diff:
                lunar_leap = 1
    if lunar_month > 12:
        lunar_month -= 12
    if lunar_month >= 11 and diff < 4:
        lunar_year -= 1
    return lunar_day, lunar_month, lunar_year, lunar_leap, day_number

# ==============================================================================
# 2. DỮ LIỆU CAN CHI, 60 HOA GIÁP NẠP ÂM & QUAN HỆ NGŨ HÀNH / ĐỊA CHI
# ==============================================================================
CAN = ["Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ", "Canh", "Tân", "Nhâm", "Quý"]
CHI = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]
THU = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"]

NAP_AM_60 = [
    ("Hải Trung Kim", "Kim"), ("Lư Trung Hỏa", "Hỏa"), ("Đại Lâm Mộc", "Mộc"),
    ("Lộ Bàng Thổ", "Thổ"), ("Kiếm Phong Kim", "Kim"), ("Sơn Đầu Hỏa", "Hỏa"),
    ("Giản Hạ Thủy", "Thủy"), ("Thành Đầu Thổ", "Thổ"), ("Bạch Lạp Kim", "Kim"),
    ("Dương Liễu Mộc", "Mộc"), ("Tuyền Trung Thủy", "Thủy"), ("Ốc Thượng Thổ", "Thổ"),
    ("Tích Lịch Hỏa", "Hỏa"), ("Tùng Bách Mộc", "Mộc"), ("Trường Lưu Thủy", "Thủy"),
    ("Sa Trung Kim", "Kim"), ("Sơn Hạ Hỏa", "Hỏa"), ("Bình Địa Mộc", "Mộc"),
    ("Bích Thượng Thổ", "Thổ"), ("Kim Bạch Kim", "Kim"), ("Phúc Đăng Hỏa", "Hỏa"),
    ("Thiên Hà Thủy", "Thủy"), ("Đại Trạch Thổ", "Thổ"), ("Thoa Xuyến Kim", "Kim"),
    ("Tang Đố Mộc", "Mộc"), ("Đại Khê Thủy", "Thủy"), ("Sa Trung Thổ", "Thổ"),
    ("Thiên Thượng Hỏa", "Hỏa"), ("Thạch Lựu Mộc", "Mộc"), ("Đại Hải Thủy", "Thủy"),
]

# Ngũ hành tương sinh: A sinh B
SINH = {"Kim": "Thủy", "Thủy": "Mộc", "Mộc": "Hỏa", "Hỏa": "Thổ", "Thổ": "Kim"}
# Ngũ hành tương khắc: A khắc B
KHAC = {"Kim": "Mộc", "Mộc": "Thổ", "Thổ": "Thủy", "Thủy": "Hỏa", "Hỏa": "Kim"}

# Quan hệ Địa Chi
TAM_HOP = [
    {"Thân", "Tý", "Thìn"},
    {"Dần", "Ngọ", "Tuất"},
    {"Tỵ", "Dậu", "Sửu"},
    {"Hợi", "Mão", "Mùi"},
]
NHI_HOP = {
    "Tý": "Sửu", "Sửu": "Tý", "Dần": "Hợi", "Hợi": "Dần",
    "Mão": "Tuất", "Tuất": "Mão", "Thìn": "Dậu", "Dậu": "Thìn",
    "Tỵ": "Thân", "Thân": "Tỵ", "Ngọ": "Mùi", "Mùi": "Ngọ",
}
LUC_XUNG = {
    "Tý": "Ngọ", "Ngọ": "Tý", "Sửu": "Mùi", "Mùi": "Sửu",
    "Dần": "Thân", "Thân": "Dần", "Mão": "Dậu", "Dậu": "Mão",
    "Thìn": "Tuất", "Tuất": "Thìn", "Tỵ": "Hợi", "Hợi": "Tỵ",
}
LUC_HAI = {
    "Tý": "Mùi", "Mùi": "Tý", "Sửu": "Ngọ", "Ngọ": "Sửu",
    "Dần": "Tỵ", "Tỵ": "Dần", "Mão": "Thìn", "Thìn": "Mão",
    "Thân": "Hợi", "Hợi": "Thân", "Dậu": "Tuất", "Tuất": "Dậu",
}

def get_nap_am(can_idx: int, chi_idx: int):
    # Tìm chỉ số trong vòng 60 Hoa Giáp (0..59)
    idx_60 = ((can_idx - chi_idx) // 2 % 6) * 10 + can_idx
    # Chỉnh lại theo chuẩn: (can_idx % 10, chi_idx % 12)
    for k in range(60):
        if k % 10 == can_idx and k % 12 == chi_idx:
            idx_60 = k
            break
    nap_am_name, hanh = NAP_AM_60[idx_60 // 2]
    return f"{CAN[can_idx]} {CHI[chi_idx]}", nap_am_name, hanh

def get_year_info(year: int):
    can_idx = (year + 6) % 10
    chi_idx = (year + 8) % 12
    canchi, nap_am, hanh = get_nap_am(can_idx, chi_idx)
    return canchi, CHI[chi_idx], nap_am, hanh

def get_element_relation(menh_chu: str, menh_ngay: str):
    if menh_chu == menh_ngay:
        return "Tương hòa (Bình hòa, thuận)", 1
    if SINH[menh_ngay] == menh_chu:
        return "Ngày sinh Mệnh (Rất tốt, được trợ lực)", 2
    if SINH[menh_chu] == menh_ngay:
        return "Mệnh sinh Ngày (Hơi hao sức)", 0
    if KHAC[menh_chu] == menh_ngay:
        return "Mệnh khắc Ngày (Làm chủ được)", 0
    if KHAC[menh_ngay] == menh_chu:
        return "Ngày khắc Mệnh (Bất lợi)", -2
    return "Bình thường", 0

def get_chi_relation(chi_chu: str, chi_ngay: str):
    if chi_chu == chi_ngay:
        return "Trùng chi (Tự hình/Bình)", 0
    if NHI_HOP.get(chi_chu) == chi_ngay:
        return "Nhị hợp", 2
    for group in TAM_HOP:
        if chi_chu in group and chi_ngay in group:
            return "Tam hợp", 2
    if LUC_XUNG.get(chi_chu) == chi_ngay:
        return "Lục xung (Xấu)", -2
    if LUC_HAI.get(chi_chu) == chi_ngay:
        return "Lục hại", -1
    return "Không xung/hợp", 0

# ==============================================================================
# 3. BẢNG 11 SAO TỐT & 14 SAO XẤU (THEO ẢNH ĐÃ CUNG CẤP - INDEX 0 = THÁNG GIÊNG)
# ==============================================================================
GOOD_STARS = [
    ("Thiên đức", "Tốt mọi việc", ["Đinh", "Thân", "Nhâm", "Tân", "Hợi", "Giáp", "Quý", "Dần", "Bính", "Ất", "Tỵ", "Canh"]),
    ("Thiên đức hợp", "Tốt mọi việc", ["Nhâm", "Tỵ", "Đinh", "Bính", "Dần", "Kỷ", "Mậu", "Hợi", "Tân", "Canh", "Thân", "Ất"]),
    ("Nguyệt đức", "Tốt mọi việc", ["Bính", "Giáp", "Nhâm", "Canh", "Bính", "Giáp", "Nhâm", "Canh", "Bính", "Giáp", "Nhâm", "Canh"]),
    ("Nguyệt đức hợp", "Tốt mọi việc, kỵ tố tụng", ["Tân", "Kỷ", "Đinh", "Ất", "Tân", "Kỷ", "Đinh", "Ất", "Tân", "Kỷ", "Đinh", "Ất"]),
    ("Thiên hỷ (Trực thành)", "Tốt mọi việc, nhất là hôn thú", ["Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu"]),
    ("Thiên phú (Trực mãn)", "Tốt mọi việc nhất là xây dựng nhà cửa, khai trương và an táng", ["Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão"]),
    ("Thiên quý", "Tốt mọi việc", ["Giáp Ất", "Giáp Ất", "Giáp Ất", "Bính Đinh", "Bính Đinh", "Bính Đinh", "Canh Tân", "Canh Tân", "Canh Tân", "Nhâm Quý", "Nhâm Quý", "Nhâm Quý"]),
    ("Thiên xá", "Tốt cho tế tự, giải oan, trừ sao xấu (chỉ kỵ động thổ nếu không gặp sinh khí)", ["Mậu Dần", "Mậu Dần", "Mậu Dần", "Giáp Ngọ", "Giáp Ngọ", "Giáp Ngọ", "Mậu Thân", "Mậu Thân", "Mậu Thân", "Giáp Tý", "Giáp Tý", "Giáp Tý"]),
    ("Sinh khí (Trực khai)", "Tốt mọi việc nhất là làm nhà, sửa nhà, động thổ, trồng cây", ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]),
    ("Thiên phúc", "Tốt mọi việc", ["Kỷ", "Mậu", "", "Tân Quý", "Canh Nhâm", "", "Ất", "Giáp", "", "Đinh", "Bính", ""]),
    ("Thiên thành (Ngọc đường hoàng đạo)", "Tốt mọi việc", ["Mùi", "Dậu", "Hợi", "Sửu", "Mão", "Tỵ", "Mùi", "Dậu", "Hợi", "Sửu", "Mão", "Tỵ"]),
]

BAD_STARS = [
    ("Thiên cương (Diệt môn)", "Xấu mọi việc", ["Tỵ", "Tý", "Mùi", "Dần", "Dậu", "Thìn", "Hợi", "Ngọ", "Sửu", "Thân", "Mão", "Tuất"]),
    ("Thiên lại", "Xấu mọi việc", ["Dậu", "Ngọ", "Mão", "Tý", "Dậu", "Ngọ", "Mão", "Tý", "Dậu", "Ngọ", "Mão", "Tý"]),
    ("Thiên ngục / Thiên hỏa", "Xấu mọi việc / Xấu về lợp nhà", ["Tỵ", "Mão", "Ngọ", "Dậu", "Tý", "Mão", "Ngọ", "Dậu", "Tý", "Mão", "Ngọ", "Dậu"]),
    ("Tiểu hồng sa", "Xấu mọi việc", ["Tỵ", "Dậu", "Sửu", "Tỵ", "Dậu", "Sửu", "Tỵ", "Dậu", "Sửu", "Tỵ", "Dậu", "Sửu"]),
    ("Đại hao (Tử khí, Quan phủ)", "Xấu mọi việc", ["Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ"]),
    ("Tiểu hao", "Xấu về kinh doanh cầu tài", ["Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão", "Thìn"]),
    ("Nguyệt phá", "Xấu về xây dựng nhà cửa", ["Thân", "Dậu Tuất", "Tuất", "Hợi", "Tý Sửu", "Sửu", "Dần", "Mão Thìn", "Thìn", "Tỵ", "Ngọ Mùi", "Mùi"]),
    ("Kiếp sát", "Kỵ xuất hành, giá thú, an táng, xây dựng", ["Hợi", "Thân", "Tỵ", "Dần", "Hợi", "Thân", "Tỵ", "Dần", "Hợi", "Thân", "Tỵ", "Dần"]),
    ("Địa phá", "Kỵ xây dựng", ["Hợi", "Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất"]),
    ("Thổ phủ", "Kỵ xây dựng, động thổ", ["Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu"]),
    ("Thổ ôn (Thiên cẩu)", "Kỵ xây dựng, đào ao, đào giếng, xấu về tế tự", ["Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão"]),
    ("Thiên ôn", "Kỵ xây dựng", ["Mùi", "Tuất", "Thìn", "Sửu", "Mùi", "Tuất", "Thìn", "Sửu", "Mùi", "Tuất", "Thìn", "Sửu"]),
    ("Thụ tử", "Xấu mọi việc (trừ săn bắn tốt)", ["Tuất", "Thìn", "Hợi", "Tỵ", "Tý", "Ngọ", "Sửu", "Mùi", "Dần", "Thân", "Mão", "Dậu"]),
    ("Hoang vu", "Xấu mọi việc", ["Tỵ Dậu Sửu", "Tỵ Dậu Sửu", "Tỵ Dậu Sửu", "Thân Tý Thìn", "Thân Tý Thìn", "Thân Tý Thìn", "Hợi Mão Mùi", "Hợi Mão Mùi", "Hợi Mão Mùi", "Dần Ngọ Tuất", "Dần Ngọ Tuất", "Dần Ngọ Tuất"]),
]

def check_star_match(rule: str, can_ngay: str, chi_ngay: str, canchi_ngay: str) -> bool:
    if not rule:
        return False
    tokens = rule.split()
    # Nếu là dạng Can Chi ghép (ví dụ "Mậu Dần", "Giáp Ngọ")
    if len(tokens) == 2 and tokens[0] in CAN and tokens[1] in CHI:
        return rule == canchi_ngay
    return (can_ngay in tokens) or (chi_ngay in tokens)

def evaluate_day_for_owner(elem_score: int, chi_score: int, n_good: int, n_bad: int) -> str:
    total = elem_score + chi_score + (n_good * 1) - (n_bad * 1)
    if total >= 4:
        return "🌟 Rất thuận lợi"
    if total >= 2:
        return "✅ Thuận lợi"
    if total >= 0:
        return "⚖️ Bình thường"
    if total >= -2:
        return "⚠️ Cần lưu ý"
    return "❌ Bất lợi / Xấu"

# ==============================================================================
# 4. GIAO DIỆN STREAMLIT
# ==============================================================================
st.title("🌙 Phần Mềm Tính Tử Vi & Cát Hung Theo Ngày")

with st.sidebar:
    st.header("👤 Thông tin Thân chủ")
    birth_year = st.number_input("Năm sinh (Dương lịch)", min_value=1900, max_value=2100, value=1997, step=1)
    cc_chu, chi_chu, nap_am_chu, hanh_chu = get_year_info(int(birth_year))

    st.success(
        f"**Tuổi:** {cc_chu}\n\n"
        f"**Nạp âm:** {nap_am_chu}\n\n"
        f"**Mệnh (Ngũ hành):** {hanh_chu}"
    )

    st.divider()
    st.header("📅 Chọn tháng tra cứu")
    today = datetime.date.today()
    sel_month = st.selectbox("Tháng dương lịch", list(range(1, 13)), index=today.month - 1)
    sel_year = st.number_input("Năm dương lịch", min_value=1900, max_value=2100, value=today.year, step=1)

    st.divider()
    filter_opt = st.selectbox(
        "Lọc nhanh ngày",
        ["Tất cả ngày", "Chỉ ngày Rất thuận lợi / Thuận lợi", "Chỉ ngày có Sao Tốt", "Chỉ ngày có Sao Xấu", "Chỉ ngày Tam hợp / Nhị hợp"],
    )

# Tính số ngày trong tháng
if sel_month == 12:
    days_in_month = (datetime.date(int(sel_year) + 1, 1, 1) - datetime.date(int(sel_year), 12, 1)).days
else:
    days_in_month = (datetime.date(int(sel_year), sel_month + 1, 1) - datetime.date(int(sel_year), sel_month, 1)).days

rows = []
for d in range(1, days_in_month + 1):
    dt = datetime.date(int(sel_year), sel_month, d)
    l_day, l_month, l_year, l_leap, jd = solar_to_lunar(d, sel_month, int(sel_year))

    can_ngay_idx = (jd + 9) % 10
    chi_ngay_idx = (jd + 1) % 12
    can_ngay = CAN[can_ngay_idx]
    chi_ngay = CHI[chi_ngay_idx]
    canchi_ngay, nap_am_ngay, hanh_ngay = get_nap_am(can_ngay_idx, chi_ngay_idx)

    # Tìm sao theo tháng âm
    m_idx = l_month - 1
    cat_list, hung_list, desc_list = [], [], []
    for name, desc, rules in GOOD_STARS:
        if check_star_match(rules[m_idx], can_ngay, chi_ngay, canchi_ngay):
            cat_list.append(name)
            desc_list.append(f"[Cát - {name}]: {desc}")
    for name, desc, rules in BAD_STARS:
        if check_star_match(rules[m_idx], can_ngay, chi_ngay, canchi_ngay):
            hung_list.append(name)
            desc_list.append(f"[Hung - {name}]: {desc}")

    elem_text, elem_score = get_element_relation(hanh_chu, hanh_ngay)
    chi_text, chi_score = get_chi_relation(chi_chu, chi_ngay)
    verdict = evaluate_day_for_owner(elem_score, chi_score, len(cat_list), len(hung_list))

    leap_str = " (Nhuận)" if l_leap else ""
    lunar_str = f"{l_day:02d}/{l_month:02d}{leap_str}"

    rows.append({
        "Đánh giá với Mệnh chủ": verdict,
        "Ngày Dương": f"{d:02d}/{sel_month:02d}/{int(sel_year)}",
        "Ngày Âm": lunar_str,
        "Thứ": THU[dt.weekday()],
        "Can Chi": canchi_ngay,
        "Mệnh của ngày": f"{nap_am_ngay} ({hanh_ngay})",
        "Quan hệ Mệnh / Tuổi": f"{elem_text} | {chi_text}",
        "Cát (Sao Tốt)": ", ".join(cat_list),
        "Hung (Sao Xấu)": ", ".join(hung_list),
        "Mô tả ngày (theo sao)": " ; ".join(desc_list) if desc_list else "Không có sao đặc biệt",
        "_chi_rel": chi_text,
    })

df = pd.DataFrame(rows)

if filter_opt == "Chỉ ngày Rất thuận lợi / Thuận lợi":
    df = df[df["Đánh giá với Mệnh chủ"].str.contains("thuận lợi|Thuận lợi")]
elif filter_opt == "Chỉ ngày có Sao Tốt":
    df = df[df["Cát (Sao Tốt)"] != ""]
elif filter_opt == "Chỉ ngày có Sao Xấu":
    df = df[df["Hung (Sao Xấu)"] != ""]
elif filter_opt == "Chỉ ngày Tam hợp / Nhị hợp":
    df = df[df["_chi_rel"].isin(["Tam hợp", "Nhị hợp"])]

df_display = df.drop(columns=["_chi_rel"])

st.markdown(
    f"Hiển thị **{len(df_display)}** ngày trong tháng **{sel_month:02d}/{int(sel_year)}** "
    f"cho thân chủ **{cc_chu} ({birth_year}) — {nap_am_chu}**."
)

st.dataframe(df_display, use_container_width=True, hide_index=True, height=620)

csv_data = df_display.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="📥 Tải bảng CSV (mở được bằng Excel)",
    data=csv_data,
    file_name=f"tu_vi_thang_{sel_month:02d}_{int(sel_year)}_{birth_year}.csv",
    mime="text/csv",
)
