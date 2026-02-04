import json
import os
import sys
from glob import glob


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

PROVINCE_FOLDER_BY_ID = {
    "1": "Hanoi",
    "3": "Caobang",
    "65": "Tuyenquang",
    "7": "Dienbien",
    "8": "Laichau",
    "9": "Sonla",
    "66": "Laocai",
    "67": "Thainguyen",
    "13": "Langson",
    "14": "Quangninh",
    "68": "Bacninh",
    "69": "Phutho",
    "70": "Haiphong",
    "71": "Hungyen",
    "72": "Ninhbinh",
    "26": "Thanhhoa",
    "27": "Nghean",
    "28": "Hatinh",
    "73": "Quangtri",
    "64": "Hue",
    "74": "Danang",
    "75": "Quangngai",
    "76": "Gialai",
    "77": "Khanhhoa",
    "78": "Daklak",
    "79": "Lamdong",
    "80": "Dongnai",
    "81": "Hochiminh",
    "82": "Tayninh",
    "83": "Dongthap",
    "84": "Vinhlong",
    "85": "Angiang",
    "86": "Cantho",
    "87": "Camau",
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_existing_max_ma(root_dir):
    pattern = os.path.join(root_dir, "danh_sach_chi_nhanh_tinh_*.json")
    max_ma = 0
    for path in glob(pattern):
        try:
            data = load_json(path)
        except Exception:
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            try:
                value = int(str(item.get("ma", "0")))
            except ValueError:
                continue
            if value > max_ma:
                max_ma = value
    return max_ma


def build_ward_index(province_folder):
    path = os.path.join(ROOT_DIR, province_folder, "danh_sach_phuong.json")
    wards = load_json(path)
    index = {}
    for ward in wards:
        name = ward.get("ten")
        if isinstance(name, str):
            index[name.strip()] = ward
    return index


def find_ward(ward_index, district_group):
    if not isinstance(district_group, str):
        return None
    key = district_group.strip()
    ward = ward_index.get(key)
    if ward:
        return ward
    normalized = key.lower()
    for name, w in ward_index.items():
        if name.lower() == normalized:
            return w
    return None


def compute_ten(branch, ward):
    title = branch.get("title", "").strip()
    branch_name = branch.get("branch_name", "").strip()
    ward_short = ""
    if ward:
        ward_short = str(ward.get("tenNganGon", "")).strip()
    if title == "Trụ sở Chi nhánh" and ward_short:
        return "Chi nhánh " + ward_short
    if "PGD" in title:
        return title
    if branch_name:
        return branch_name
    return title


def load_province_label(province_id):
    path = os.path.join(ROOT_DIR, "danh_sach_tinh_vn.json")
    provinces = load_json(path)
    for item in provinces:
        if str(item.get("value")) == str(province_id):
            return item.get("label")
    return None


def safe_label_for_filename(label):
    if not isinstance(label, str):
        return "unknown"
    result = label.replace(" ", "_").replace(".", "")
    return result


def generate_for_province(province_id):
    province_id_str = str(province_id)
    folder = PROVINCE_FOLDER_BY_ID.get(province_id_str)
    if not folder:
        raise SystemExit(f"Không tìm thấy folder cho mã tỉnh {province_id_str}")
    province_label = load_province_label(province_id_str)
    if not province_label:
        raise SystemExit(f"Không tìm thấy tên tỉnh cho mã {province_id_str}")
    chi_nhanh_path = os.path.join(ROOT_DIR, folder, "chi_nhanh.json")
    data = load_json(chi_nhanh_path)
    ward_index = build_ward_index(folder)
    existing_max = load_existing_max_ma(ROOT_DIR)
    current_ma = existing_max + 1
    results = []
    filter_results = data.get("filterResults", [])
    for group in filter_results:
        district_group = group.get("districtGroup")
        branches = group.get("branches") or []
        ward = find_ward(ward_index, district_group)
        for branch in branches:
            if not ward:
                continue
            mo_ta = branch.get("address", "").strip()
            ten = compute_ten(branch, ward)
            item = {
                "ma": str(current_ma),
                "ten": ten,
                "trang_thai": 1,
                "mo_ta": mo_ta,
                "ma_phuong_xa": ward.get("id"),
                "ma_tinh": province_id_str,
            }
            results.append(item)
            current_ma += 1
    label_for_file = safe_label_for_filename(province_label)
    out_path = os.path.join(ROOT_DIR, f"danh_sach_chi_nhanh_tinh_{label_for_file}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=4)
    print(f"Đã tạo {out_path} với {len(results)} chi nhánh, ma từ {existing_max + 1} đến {current_ma - 1}")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Cách dùng: python generate_chi_nhanh.py <ma_tinh>")
    province_id = sys.argv[1]
    generate_for_province(province_id)


if __name__ == "__main__":
    main()

