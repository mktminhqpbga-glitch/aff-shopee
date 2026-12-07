import csv
import io
import re
import unicodedata
from urllib.parse import urlparse

FIELDS = {
    'shop_id': 'Mã shop', 'product_id': 'Mã sản phẩm', 'name': 'Tên sản phẩm',
    'url': 'URL Shopee', 'image': 'URL ảnh', 'category': 'Ngành hàng',
    'price': 'Giá (VND)', 'sales': 'Lượt bán', 'rating': 'Đánh giá (0–5)',
    'commission': 'Hoa hồng (%)', 'stock': 'Tình trạng hàng', 'features': 'Tính năng đã xác minh'
}
ALIASES = {'ten': 'name', 'ten_san_pham': 'name', 'ma_shop': 'shop_id', 'ma_san_pham': 'product_id',
           'gia': 'price', 'luot_ban': 'sales', 'danh_gia': 'rating', 'hoa_hong': 'commission',
           'nganh_hang': 'category', 'anh': 'image', 'tinh_trang': 'stock', 'link': 'url'}


def normalize(text):
    text = unicodedata.normalize('NFD', str(text).lower().replace('đ', 'd'))
    return re.sub(r'[^a-z0-9]+', '_', ''.join(c for c in text if not unicodedata.combining(c))).strip('_')


def read_csv(text):
    if len(text) > 5_000_000:
        raise ValueError('CSV tối đa 5 MB.')
    text = text.lstrip('\ufeff')
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=',;\t')
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    if not rows or len(set(rows[0])) != len(rows[0]):
        raise ValueError('CSV cần tiêu đề cột duy nhất.')
    if len(rows) > 5001:
        raise ValueError('Mỗi tệp tối đa 5.000 dòng.')
    if any(len(row) != len(rows[0]) for row in rows[1:] if any(row)):
        raise ValueError('Số cột không khớp. Kiểm tra dấu phân cách hoặc dấu nháy trong CSV.')
    return rows[0], [dict(zip(rows[0], row)) for row in rows[1:] if any(row)]


def number(value, field):
    if value is None or str(value).strip() == '':
        return None
    raw = str(value).strip().replace('₫', '').replace('đ', '').replace('%', '').replace(' ', '')
    if field in ('price', 'sales'):
        if re.fullmatch(r'\d{1,3}([.,]\d{3})+', raw):
            raw = raw.replace('.', '').replace(',', '')
    else:
        raw = raw.replace(',', '.')
    try:
        result = float(raw)
    except ValueError:
        raise ValueError(f'{FIELDS.get(field, field)} không phải số hợp lệ.')
    if result < 0 or result != result or result == float('inf'):
        raise ValueError('Số phải hữu hạn và không âm.')
    if field in ('price', 'sales') and not result.is_integer():
        raise ValueError('Giá VND và lượt bán cần là số nguyên.')
    if field == 'rating' and result > 5 or field == 'commission' and result > 100:
        raise ValueError('Điểm tối đa 5, hoa hồng tối đa 100%.')
    return result


def http_url(value):
    parsed = urlparse(value)
    return parsed.scheme in ('http', 'https') and bool(parsed.hostname) and not parsed.username


def parse_product(row, mapping):
    product = {field: str(row.get(column, '')).strip() for field, column in mapping.items() if field in FIELDS and column}
    if not product.get('name'):
        raise ValueError('Thiếu tên sản phẩm.')
    url = product.get('url', '')
    if url:
        if not http_url(url) or not re.fullmatch(r'(?:[a-z0-9-]+\.)*shopee\.vn', urlparse(url).hostname or ''):
            raise ValueError('URL sản phẩm cần thuộc shopee.vn.')
        match = re.search(r'(?:-i\.|/product/)(\d+)[./](\d+)', urlparse(url).path)
        if match:
            derived = dict(zip(('shop_id', 'product_id'), match.groups()))
            if any(product.get(k) and product[k] != v for k, v in derived.items()):
                raise ValueError('Mã shop hoặc sản phẩm không khớp URL.')
            product.update(derived)
    if not all(re.fullmatch(r'\d+', product.get(k, '')) for k in ('shop_id', 'product_id')):
        raise ValueError('Cần cặp mã shop/mã sản phẩm hoặc URL Shopee chứa hai mã. Link rút gọn cần bổ sung mã.')
    if not url:
        product['url'] = f"https://shopee.vn/product/{product['shop_id']}/{product['product_id']}"
    if product.get('image') and not http_url(product['image']):
        raise ValueError('URL ảnh không hợp lệ.')
    for field in ('price', 'sales', 'rating', 'commission'):
        if field in product:
            product[field] = number(product[field], field)
    stock = normalize(product.get('stock', ''))
    values = {'con_hang': 'in', 'in': 'in', '1': 'in', 'het_hang': 'out', 'out': 'out', '0': 'out', '': 'unknown', 'chua_ro': 'unknown', 'unknown': 'unknown'}
    if stock not in values:
        raise ValueError('Tồn kho dùng còn hàng / hết hàng / chưa rõ.')
    if 'stock' in product:
        product['stock'] = values[stock]
    product['id'] = f"{product['shop_id']}_{product['product_id']}"
    return product


def preview(text, mapping=None):
    headers, rows = read_csv(text)
    if mapping is None:
        mapping = {ALIASES.get(normalize(h), normalize(h)): h for h in headers if ALIASES.get(normalize(h), normalize(h)) in FIELDS}
    result = []
    seen = set()
    for index, row in enumerate(rows, 2):
        entry = {'line': index, 'raw': row}
        try:
            entry['product'] = parse_product(row, mapping)
            entry['duplicate'] = entry['product']['id'] in seen
            seen.add(entry['product']['id'])
        except ValueError as error:
            entry['error'] = str(error)
        result.append(entry)
    return {'headers': headers, 'mapping': mapping, 'rows': result, 'fields': FIELDS}
