
import streamlit as st
import pandas as pd
import uuid
import re
import io
import base64
import html
import os
from google import genai
from google.genai import types
from pathlib import Path
from datetime import datetime, date
from PIL import Image
from supabase import create_client, Client

# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Ăn Vặt Nhà Mình",
    page_icon="🍟",
    layout="wide",
    initial_sidebar_state="expanded"
)

SHOP_NAME = "ĂN VẶT NHÀ MÌNH"
ADMIN_PASSWORD = "1234567899"
GEMINI_MODEL = "gemini-3.8-flash"  # Model chatbot Gemini

BASE_DIR = Path(__file__).resolve().parent
ASSET_FOLDER = BASE_DIR / "assets"
IMAGE_FOLDER = ASSET_FOLDER / "images"
SUPABASE_BUCKET = "menu-images"

@st.cache_resource
def get_supabase_client() -> Client:
    try:
        url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", ""))
        key = st.secrets.get("SUPABASE_KEY", os.getenv("SUPABASE_KEY", ""))
    except Exception:
        url = os.getenv("SUPABASE_URL", "")
        key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        raise RuntimeError("Thiếu SUPABASE_URL hoặc SUPABASE_KEY trong Streamlit Secrets.")
    return create_client(url, key)

supabase = get_supabase_client()

IMAGE_FOLDER.mkdir(parents=True, exist_ok=True)
ASSET_FOLDER.mkdir(parents=True, exist_ok=True)

# =====================================================
# 2. DATABASE - SUPABASE POSTGREST ADAPTER
# =====================================================

# Adapter giúp giữ nguyên phần lớn giao diện/logic SQLite cũ trong app,
# nhưng mọi thao tác dữ liệu thực tế đều đi qua Supabase REST API.
class SBResult:
    def __init__(self, rows=None, lastrowid=None):
        self.rows = rows or []
        self.index = 0
        self.lastrowid = lastrowid
    def fetchone(self):
        if self.index >= len(self.rows): return None
        row = self.rows[self.index]; self.index += 1
        return tuple(row.values())
    def fetchall(self):
        rows = self.rows[self.index:]; self.index = len(self.rows)
        return [tuple(r.values()) for r in rows]

class SBConnection:
    def __init__(self, client):
        self.client = client
        self._last_result = SBResult([])
        self.lastrowid = None
    def cursor(self): return self
    def fetchone(self): return self._last_result.fetchone()
    def fetchall(self): return self._last_result.fetchall()
    def commit(self): pass
    def rollback(self): pass
    def close(self): pass
    def execute(self, sql, params=()):
        sql = " ".join(sql.strip().split())
        params = list(params or [])
        m = re.match(r"SELECT COUNT\(\*\) FROM (\w+)", sql, re.I)
        if m:
            rows = self.client.table(m.group(1)).select("id", count="exact").execute()
            self._last_result = SBResult([{"count": rows.count or len(rows.data)}]); return self._last_result
        m = re.match(r"SELECT (.+?) FROM (\w+)(.*)$", sql, re.I)
        if m:
            fields, table, tail = m.groups()
            q = self.client.table(table).select("*" if fields.strip()=="*" else fields.strip())
            where = re.search(r"WHERE (.*?)(?: ORDER BY|$)", tail, re.I)
            if where:
                cond = where.group(1)
                # Queries used by this application only use equality and AND.
                for part in re.split(r"\s+AND\s+", cond, flags=re.I):
                    cm = re.match(r"(\w+)\s*=\s*(\?)", part.strip())
                    if cm:
                        q = q.eq(cm.group(1), params.pop(0))
                    else:
                        cm = re.match(r"(\w+)\s*=\s*(\d+|'[^']*')", part.strip())
                        if cm:
                            val=cm.group(2).strip("'")
                            q=q.eq(cm.group(1), int(val) if val.isdigit() else val)
            order = re.search(r"ORDER BY (\w+)(?: (ASC|DESC))?", tail, re.I)
            if order: q=q.order(order.group(1), desc=(order.group(2) or "ASC").upper()=="DESC")
            data=q.execute().data or []
            self._last_result = SBResult(data); return self._last_result
        m = re.match(r"INSERT INTO (\w+) \((.*?)\) VALUES \((.*?)\)", sql, re.I)
        if m:
            table, cols = m.group(1), [x.strip() for x in m.group(2).split(',')]
            vals=dict(zip(cols, params))
            result=self.client.table(table).insert(vals).execute()
            row=(result.data or [{}])[0]
            self.lastrowid = row.get("id"); self._last_result = SBResult([row], self.lastrowid); return self._last_result
        m = re.match(r"UPDATE (\w+) SET (.*?) WHERE (\w+) = \?", sql, re.I)
        if m:
            table, sets, key=m.groups(); values={}
            set_parts=[x.strip() for x in sets.split(',')]
            for part in set_parts:
                sm=re.match(r"(\w+)\s*=\s*(\w+)\s*-\s*(\?)",part)
                if sm:
                    col, rhs=sm.group(1),sm.group(2); amount=params.pop(0)
                    current=self.client.table(table).select(col).eq(key,params[-1]).single().execute().data
                    values[col]=int(current.get(col) or 0)-int(amount)
                else:
                    sm=re.match(r"(\w+)\s*=\s*\?",part)
                    if sm: values[sm.group(1)]=params.pop(0)
                    else:
                        sm=re.match(r"(\w+)\s*=\s*(\d+)",part)
                        if sm: values[sm.group(1)]=int(sm.group(2))
            ident=params[-1]
            self.client.table(table).update(values).eq(key,ident).execute()
            self._last_result = SBResult([]); return self._last_result
        m = re.match(r"DELETE FROM (\w+) WHERE (\w+) = \?", sql, re.I)
        if m:
            self.client.table(m.group(1)).delete().eq(m.group(2),params[0]).execute()
            self._last_result = SBResult([]); return self._last_result
        raise NotImplementedError(f"SQL chưa được hỗ trợ trong adapter Supabase: {sql}")
    def executemany(self, sql, seq):
        result=None
        for params in seq: result=self.execute(sql, params)
        return result

def get_connection():
    return SBConnection(supabase)

def read_sql_query(sql, conn, params=None):
    # SELECT thông qua adapter, trả về DataFrame theo thứ tự cột của bản ghi.
    result=conn.execute(sql, params or ())
    if not result.rows: return pd.DataFrame()
    return pd.DataFrame(result.rows)

pd.read_sql_query = read_sql_query

def init_database():
    # Bảng được tạo trước bằng SQL Editor của Supabase.
    # Chỉ seed menu mẫu nếu bảng menu đang trống.
    existing=supabase.table("menu").select("id", count="exact").limit(1).execute()
    if (existing.count or 0) == 0:
        samples=[
            {"name":"Bánh tráng trộn","category":"Ăn vặt","price":25000,"cost":12000,"stock":50,"image":"","description":"Bánh tráng trộn đặc biệt","active":1},
            {"name":"Tokbokki","category":"Ăn vặt","price":35000,"cost":18000,"stock":40,"image":"","description":"Tokbokki sốt cay","active":1},
            {"name":"Khoai tây chiên","category":"Đồ chiên","price":30000,"cost":13000,"stock":40,"image":"","description":"Khoai tây chiên giòn","active":1},
            {"name":"Gà viên chiên","category":"Đồ chiên","price":35000,"cost":19000,"stock":40,"image":"","description":"Gà viên giòn ngon","active":1},
            {"name":"Xúc xích chiên","category":"Đồ chiên","price":20000,"cost":10000,"stock":50,"image":"","description":"Xúc xích chiên","active":1},
            {"name":"Mì trộn","category":"Mì","price":40000,"cost":21000,"stock":30,"image":"","description":"Mì trộn đặc biệt","active":1},
            {"name":"Trà đào","category":"Nước uống","price":25000,"cost":9000,"stock":50,"image":"","description":"Trà đào mát lạnh","active":1},
            {"name":"Trà sữa trân châu","category":"Nước uống","price":30000,"cost":12000,"stock":50,"image":"","description":"Trà sữa trân châu","active":1},
            {"name":"Nước suối","category":"Nước uống","price":10000,"cost":4000,"stock":100,"image":"","description":"Nước suối đóng chai","active":1}
        ]
        supabase.table("menu").insert(samples).execute()

init_database()

# =====================================================
# 3. COMMON FUNCTIONS
# =====================================================

def money(value):
    return f"{int(value or 0):,}đ".replace(",", ".")

def format_datetime(value):
    try:
        return datetime.fromisoformat(value).strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        return str(value)

def get_menu(active_only=True):
    conn = get_connection()

    query = "SELECT * FROM menu"
    if active_only:
        query += " WHERE active = 1"
    query += " ORDER BY id DESC"

    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def get_image(image_path):
    if not image_path:
        return None
    if str(image_path).startswith(("http://", "https://")):
        return str(image_path)
    path=Path(image_path)
    if not path.is_absolute(): path=BASE_DIR/path
    return str(path) if path.exists() and path.is_file() else None

def save_uploaded_image(uploaded_file, product_name):
    if uploaded_file is None: return None
    safe_name=re.sub(r"[^a-zA-Z0-9_-]", "_", product_name.strip()) or "mon_an"
    filename=f"{safe_name}_{uuid.uuid4().hex[:8]}.jpg"
    try:
        image=Image.open(uploaded_file).convert("RGB")
        buffer=io.BytesIO(); image.save(buffer, "JPEG", quality=90)
        payload=buffer.getvalue()
        supabase.storage.from_(SUPABASE_BUCKET).upload(
            path=filename, file=payload,
            file_options={"content-type":"image/jpeg", "upsert":"true"}
        )
        return supabase.storage.from_(SUPABASE_BUCKET).get_public_url(filename)
    except Exception as e:
        st.error(f"Không thể tải ảnh lên Supabase Storage: {e}")
        return None

def image_preview(image_path, width=300):
    path = get_image(image_path)
    if path:
        st.image(path, width=width)
    else:
        st.markdown(
            "<div style='font-size:60px;text-align:center'>🍽️</div>",
            unsafe_allow_html=True
        )

def get_bill_items(bill_id):
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM bill_items WHERE bill_id = ?",
        conn,
        params=(bill_id,)
    )
    conn.close()
    return df

def create_receipt_text(bill_id):
    conn = get_connection()

    bill = pd.read_sql_query(
        "SELECT * FROM bills WHERE id = ?",
        conn,
        params=(bill_id,)
    )

    items = pd.read_sql_query(
        "SELECT * FROM bill_items WHERE bill_id = ?",
        conn,
        params=(bill_id,)
    )

    conn.close()

    if bill.empty:
        return ""

    b = bill.iloc[0]

    lines = [
        f"          {SHOP_NAME}",
        "================================",
        f"Ma hoa don: #{bill_id}",
        f"Khach hang: {b['customer']}",
        f"Thoi gian: {format_datetime(b['created_at'])}",
        "================================",
        "SAN PHAM:"
    ]

    for _, item in items.iterrows():
        lines.append(
            f"{item['product_name']} x {item['quantity']}"
        )
        lines.append(
            f"   {money(item['subtotal'])}"
        )

    lines.extend([
        "================================",
        f"TONG THANH TOAN: {money(b['total'])}",
        "Cam on quy khach!",
        "Hen gap lai!"
    ])

    return "\n".join(lines)

def show_receipt(bill_id):
    receipt = create_receipt_text(bill_id)

    if receipt:
        st.subheader(f"🧾 Hóa đơn #{bill_id}")
        st.code(receipt, language="text")

        st.download_button(
            "⬇️ Tải hóa đơn TXT",
            data=receipt.encode("utf-8"),
            file_name=f"hoa_don_{bill_id}.txt",
            mime="text/plain",
            key=f"download_bill_{bill_id}"
        )

# =====================================================
# 4. SESSION STATE
# =====================================================

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

if "last_bill" not in st.session_state:
    st.session_state.last_bill = None

# =====================================================
# 5. CSS
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Be Vietnam Pro', sans-serif;
}

.stApp {
    background: #fffaf4;
}

h1, h2, h3 {
    color: #9b3c19;
    font-weight: 800;
}

.welcome {
    background: linear-gradient(120deg, #ff7b36, #ffb347);
    padding: 28px;
    border-radius: 18px;
    text-align: center;
    color: white;
    margin-bottom: 20px;
}

.welcome h1 {
    color: white;
    font-size: 34px;
    margin: 0;
}

.marquee-box {
    background: #8f3217;
    color: white;
    overflow: hidden;
    white-space: nowrap;
    border-radius: 10px;
    padding: 12px 0;
    margin: 12px 0 20px 0;
}

.marquee-text {
    display: inline-block;
    padding-left: 100%;
    animation: marquee 16s linear infinite;
    font-weight: 700;
    font-size: 17px;
}

@keyframes marquee {
    0% { transform: translateX(0); }
    100% { transform: translateX(-100%); }
}

.product-card {
    background: white;
    border: 1px solid #f1d9c7;
    border-radius: 15px;
    padding: 12px;
    margin-bottom: 10px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #f1d9c7;
}

.stButton button {
    border-radius: 10px;
    font-weight: 600;
}

hr {
    border-color: #f0d7c5;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# 6. FIREWORKS
# =====================================================

if "fireworks_shown" not in st.session_state:
    st.session_state.fireworks_shown = True

    st.components.v1.html("""
    <canvas id="fireworks"
        style="position:fixed;top:0;left:0;
        width:100%;height:100%;pointer-events:none;
        z-index:999999;"></canvas>

    <script>
    const canvas = document.getElementById("fireworks");
    const ctx = canvas.getContext("2d");

    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;

    let particles = [];

    for(let i=0;i<100;i++){
        particles.push({
            x:Math.random()*canvas.width,
            y:Math.random()*canvas.height*0.6,
            vx:(Math.random()-0.5)*6,
            vy:(Math.random()-0.5)*6,
            life:70,
            color:`hsl(${Math.random()*360},100%,60%)`
        });
    }

    function animate(){
        ctx.clearRect(0,0,canvas.width,canvas.height);

        particles.forEach(p=>{
            ctx.fillStyle=p.color;
            ctx.beginPath();
            ctx.arc(p.x,p.y,3,0,Math.PI*2);
            ctx.fill();

            p.x+=p.vx;
            p.y+=p.vy;
            p.life--;
        });

        particles=particles.filter(p=>p.life>0);

        if(particles.length>0){
            requestAnimationFrame(animate);
        }else{
            canvas.remove();
        }
    }

    animate();
    </script>
    """, height=0)

# =====================================================
# 7. SIDEBAR
# =====================================================

st.sidebar.title("🍟 ĂN VẶT NHÀ MÌNH")

page = st.sidebar.radio(
    "Chọn trang",
    ["🏠 Trang chủ", "🛒 Giỏ hàng", "🧾 Lịch sử hóa đơn", "🤖 Chatbot", "🔐 Admin"]
)

st.sidebar.markdown("---")
st.sidebar.caption("Website quản lý bán hàng")

# =====================================================
# 8. HOME PAGE
# =====================================================

if page == "🏠 Trang chủ":

    st.markdown(f"""
    <div class="welcome">
        <h1>🍟 {SHOP_NAME} 🍹</h1>
        <p>Ăn ngon mỗi ngày - Giá cả hợp lý!</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="marquee-box">
        <div class="marquee-text">
            🎉 CHÀO MỪNG ĐẾN VỚI QUÁN ĂN CỦA CHÚNG TÔI
            ❤️ CẢM ƠN BẠN ĐÃ GHÉ THĂM ❤️
        </div>
    </div>
    """, unsafe_allow_html=True)

    banner_path = ASSET_FOLDER / "images" / "banner_chao_mung_quan_an.png"

    if banner_path.exists():
        st.image(str(banner_path), use_container_width=True)

    st.markdown("## 🍽️ MENU HÔM NAY")
    st.write("Chọn món ăn yêu thích của bạn nhé!")

    menu_df = get_menu()

    if menu_df.empty:
        st.info("Hiện chưa có món ăn nào.")
    else:
        categories = ["Tất cả"] + sorted(
            menu_df["category"].dropna().unique().tolist()
        )

        col1, col2 = st.columns([2, 1])

        with col1:
            keyword = st.text_input(
                "🔎 Tìm kiếm món ăn",
                placeholder="Nhập tên món..."
            )

        with col2:
            selected_category = st.selectbox(
                "Danh mục",
                categories
            )

        if selected_category != "Tất cả":
            menu_df = menu_df[
                menu_df["category"] == selected_category
            ]

        if keyword:
            menu_df = menu_df[
                menu_df["name"].str.contains(
                    keyword, case=False, na=False
                )
            ]

        if menu_df.empty:
            st.warning("Không tìm thấy món ăn phù hợp.")

        else:
            cols = st.columns(3)

            for index, (_, item) in enumerate(menu_df.iterrows()):
                with cols[index % 3]:

                    st.markdown(
                        '<div class="product-card">',
                        unsafe_allow_html=True
                    )

                    path = get_image(item["image"])

                    if path:
                        st.image(path, use_container_width=True)
                    else:
                        st.markdown(
                            "<div style='font-size:65px;text-align:center'>🍽️</div>",
                            unsafe_allow_html=True
                        )

                    st.markdown(f"### {item['name']}")
                    st.caption(item["description"] or item["category"])

                    st.markdown(
                        f"**{money(item['price'])}**"
                    )

                    st.caption(f"Còn lại: {item['stock']}")

                    if item["stock"] <= 0:
                        st.error("Hết hàng")
                    else:
                        quantity = st.number_input(
                            "Số lượng",
                            min_value=1,
                            max_value=int(item["stock"]),
                            value=1,
                            step=1,
                            key=f"quantity_{item['id']}"
                        )

                        if st.button(
                            "➕ Thêm vào giỏ",
                            key=f"add_{item['id']}",
                            use_container_width=True
                        ):
                            pid = int(item["id"])

                            current = st.session_state.cart.get(pid, 0)
                            new_quantity = current + int(quantity)

                            if new_quantity > int(item["stock"]):
                                st.warning("Số lượng vượt quá tồn kho.")
                            else:
                                st.session_state.cart[pid] = new_quantity
                                st.toast("Đã thêm món vào giỏ hàng!")
                                st.rerun()

                    st.markdown("</div>", unsafe_allow_html=True)

# =====================================================
# 9. CART PAGE
# =====================================================

elif page == "🛒 Giỏ hàng":

    st.title("🛒 Giỏ hàng của bạn")

    cart = st.session_state.cart

    if not cart:
        st.info("Giỏ hàng hiện đang trống.")
    else:
        menu_df = get_menu(active_only=False)
        total = 0
        rows = []

        for pid, qty in list(cart.items()):
            item = menu_df[menu_df["id"] == pid]

            if item.empty:
                continue

            product = item.iloc[0]
            subtotal = int(product["price"]) * qty
            total += subtotal

            rows.append({
                "Món ăn": product["name"],
                "Đơn giá": money(product["price"]),
                "Số lượng": qty,
                "Thành tiền": money(subtotal)
            })

        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )

            st.markdown(f"## Tổng tiền: {money(total)}")

            st.markdown("### Chỉnh sửa giỏ hàng")

            for pid, qty in list(cart.items()):
                item = menu_df[menu_df["id"] == pid]

                if item.empty:
                    continue

                product = item.iloc[0]

                c1, c2, c3 = st.columns([3, 2, 1])

                with c1:
                    st.write(product["name"])

                with c2:
                    new_qty = st.number_input(
                        "Số lượng",
                        min_value=0,
                        max_value=max(1, int(product["stock"])),
                        value=int(qty),
                        key=f"cart_edit_{pid}"
                    )

                with c3:
                    if st.button("🗑️", key=f"remove_{pid}"):
                        st.session_state.cart.pop(pid, None)
                        st.rerun()

                if new_qty == 0:
                    st.session_state.cart.pop(pid, None)
                elif new_qty != qty:
                    st.session_state.cart[pid] = int(new_qty)

            st.divider()

            customer = st.text_input(
                "Tên khách hàng",
                value="Khách lẻ"
            )

            if st.button(
                "💳 XÁC NHẬN THANH TOÁN",
                type="primary",
                use_container_width=True
            ):

                if not st.session_state.cart:
                    st.warning("Giỏ hàng đang trống.")
                else:
                    conn = get_connection()

                    try:
                        cur = conn.cursor()

                        # Kiểm tra tồn kho trước khi thanh toán
                        for pid, qty in st.session_state.cart.items():
                            cur.execute(
                                "SELECT name, price, cost, stock FROM menu WHERE id = ? AND active = 1",
                                (pid,)
                            )

                            product = cur.fetchone()

                            if product is None:
                                raise ValueError("Có món ăn không còn khả dụng.")

                            if qty > product[3]:
                                raise ValueError(
                                    f"Món {product[0]} không đủ số lượng tồn kho."
                                )

                        now = datetime.now().isoformat(timespec="seconds")

                        total = 0
                        bill_products = []

                        for pid, qty in st.session_state.cart.items():
                            cur.execute(
                                "SELECT name, price, cost FROM menu WHERE id = ?",
                                (pid,)
                            )

                            name, price, cost = cur.fetchone()
                            subtotal = int(price) * qty
                            total += subtotal

                            bill_products.append(
                                (pid, name, qty, price, cost, subtotal)
                            )

                        cur.execute("""
                            INSERT INTO bills (customer, total, created_at)
                            VALUES (?, ?, ?)
                        """, (customer.strip() or "Khách lẻ", total, now))

                        bill_id = cur.lastrowid

                        for pid, name, qty, price, cost, subtotal in bill_products:

                            cur.execute("""
                                INSERT INTO bill_items
                                (bill_id, product_id, product_name,
                                 quantity, price, cost, subtotal)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """, (
                                bill_id, pid, name, qty,
                                price, cost, subtotal
                            ))

                            cur.execute("""
                                UPDATE menu
                                SET stock = stock - ?
                                WHERE id = ?
                            """, (qty, pid))

                        conn.commit()

                        st.session_state.cart = {}
                        st.session_state.last_bill = bill_id

                        st.success("Thanh toán thành công!")
                        st.rerun()

                    except Exception as e:
                        conn.rollback()
                        st.error(f"Không thể thanh toán: {e}")

                    finally:
                        conn.close()

    if st.session_state.last_bill:
        st.divider()
        st.success("Hóa đơn gần nhất")
        show_receipt(st.session_state.last_bill)

# =====================================================
# 10. BILL HISTORY
# =====================================================

elif page == "🧾 Lịch sử hóa đơn":

    st.title("🧾 Lịch sử hóa đơn")

    conn = get_connection()

    bills = pd.read_sql_query(
        "SELECT * FROM bills ORDER BY id DESC",
        conn
    )

    conn.close()

    if bills.empty:
        st.info("Chưa có hóa đơn nào.")
    else:
        bills["Thời gian"] = bills["created_at"].apply(format_datetime)
        bills["Tổng tiền"] = bills["total"].apply(money)

        st.dataframe(
            bills[["id", "customer", "Thời gian", "Tổng tiền"]].rename(
                columns={
                    "id": "Mã hóa đơn",
                    "customer": "Khách hàng"
                }
            ),
            use_container_width=True,
            hide_index=True
        )

        bill_options = bills["id"].tolist()

        selected_bill = st.selectbox(
            "Chọn hóa đơn để xem",
            bill_options
        )

        show_receipt(int(selected_bill))

# =====================================================
# 11. GEMINI CHATBOT
# =====================================================

elif page == "🤖 Chatbot":

    st.title("🤖 Trợ lý Ăn Vặt Nhà Mình")
    st.write("Hỏi về menu, giá món ăn, danh mục, tồn kho hoặc nhờ gợi ý món nhé!")

    def get_gemini_api_key():
        """Đọc API key từ Streamlit secrets hoặc biến môi trường."""
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            key = ""
        return key or os.getenv("GEMINI_API_KEY", "")

    def build_shop_context():
        current_menu = get_menu(active_only=True)
        if current_menu.empty:
            menu_text = "Hiện tại cửa hàng chưa có món nào đang bán."
        else:
            menu_lines = []
            for _, row in current_menu.iterrows():
                menu_lines.append(
                    f"- {row['name']} | Danh mục: {row['category']} | "
                    f"Giá: {money(row['price'])} | Tồn kho: {int(row['stock'])} | "
                    f"Mô tả: {row['description'] or 'Chưa có mô tả'}"
                )
            menu_text = "\n".join(menu_lines)

        return (
            f"Bạn là chatbot chăm sóc khách hàng của {SHOP_NAME}, một cửa hàng ăn vặt tại Việt Nam.\n"
            "Trả lời bằng tiếng Việt, thân thiện, ngắn gọn và dễ hiểu.\n"
            "Chỉ khẳng định giá cả, món ăn và tồn kho theo dữ liệu menu bên dưới.\n"
            "Nếu khách hỏi thông tin không có trong dữ liệu, hãy nói rõ cửa hàng chưa cung cấp thông tin đó.\n"
            "Không tự tạo khuyến mãi, mã giảm giá, phí giao hàng, thời gian giao hàng hoặc chính sách chưa được cung cấp.\n"
            "Không yêu cầu khách gửi mật khẩu, API key, thông tin thẻ hoặc dữ liệu nhạy cảm.\n"
            "Không tự xác nhận đơn hàng hay thanh toán; khách phải thực hiện tại trang Giỏ hàng.\n\n"
            "MENU HIỆN TẠI:\n" + menu_text
        )

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    api_key = get_gemini_api_key()

    with st.expander("⚙️ Trạng thái kết nối Gemini", expanded=not bool(api_key)):
        if api_key:
            st.success(f"Đã tìm thấy API key. Model: {GEMINI_MODEL}")
        else:
            st.warning("Chưa tìm thấy GEMINI_API_KEY. Hãy cấu hình API key theo hướng dẫn bên dưới.")
            st.code('# Tạo file .streamlit/secrets.toml\nGEMINI_API_KEY = "DAN_API_KEY_CUA_BAN_VAO_DAY"', language="toml")

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_prompt = st.chat_input("Nhập câu hỏi của bạn...")

    if user_prompt:
        st.session_state.chat_messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        if not api_key:
            assistant_reply = "Chatbot chưa được kết nối Gemini. Chủ quán cần thêm GEMINI_API_KEY vào file .streamlit/secrets.toml rồi khởi động lại ứng dụng."
            with st.chat_message("assistant"):
                st.warning(assistant_reply)
            st.session_state.chat_messages.append({"role": "assistant", "content": assistant_reply})
        else:
            try:
                client = genai.Client(api_key=api_key)
                conversation_contents = []
                # Giới hạn 20 tin nhắn gần nhất để giữ hội thoại gọn.
                for item in st.session_state.chat_messages[-20:]:
                    conversation_contents.append({
                        "role": "user" if item["role"] == "user" else "model",
                        "parts": [{"text": item["content"]}]
                    })

                with st.chat_message("assistant"):
                    with st.spinner("Gemini đang trả lời..."):
                        response = client.models.generate_content(
                            model=GEMINI_MODEL,
                            contents=conversation_contents,
                            config=types.GenerateContentConfig(
                                system_instruction=build_shop_context(),
                                temperature=0.5,
                                max_output_tokens=800
                            )
                        )
                        assistant_reply = response.text or "Xin lỗi, mình chưa tạo được câu trả lời. Bạn thử hỏi lại nhé."
                        st.markdown(assistant_reply)

                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": assistant_reply
                })

            except Exception as e:
                error_text = str(e)
                if "API_KEY_INVALID" in error_text or "API key not valid" in error_text:
                    assistant_reply = "API key Gemini không hợp lệ. Bạn kiểm tra lại GEMINI_API_KEY trong secrets.toml nhé."
                elif "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                    assistant_reply = "Gemini đang giới hạn lượt gọi hoặc đã hết quota. Bạn thử lại sau nhé."
                else:
                    assistant_reply = f"Chưa kết nối được Gemini. Chi tiết lỗi: {error_text[:500]}"

                with st.chat_message("assistant"):
                    st.error(assistant_reply)
                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": assistant_reply
                })

    if st.session_state.chat_messages:
        if st.button("🗑️ Xóa cuộc trò chuyện", key="clear_chat"):
            st.session_state.chat_messages = []
            st.rerun()

# =====================================================
# 12. ADMIN LOGIN
# =====================================================

elif page == "🔐 Admin":

    st.title("🔐 QUẢN TRỊ VIÊN")

    if not st.session_state.admin_logged_in:

        st.info("Vui lòng đăng nhập để truy cập trang quản trị.")

        password = st.text_input(
            "Mật khẩu Admin",
            type="password"
        )

        if st.button("Đăng nhập", type="primary"):
            if password == ADMIN_PASSWORD:
                st.session_state.admin_logged_in = True
                st.success("Đăng nhập thành công!")
                st.rerun()
            else:
                st.error("Mật khẩu không chính xác.")

    else:

        st.success("Bạn đang đăng nhập với quyền Admin.")

        if st.button("Đăng xuất"):
            st.session_state.admin_logged_in = False
            st.rerun()

        admin_page = st.tabs([
            "📊 Tổng quan",
            "🍽️ Quản lý món ăn",
            "💸 Chi phí",
            "📈 Báo cáo",
            "🧾 Quản lý hóa đơn"
        ])

        # =================================================
        # 12. DASHBOARD
        # =================================================

        with admin_page[0]:

            st.subheader("📊 Tổng quan kinh doanh")

            col1, col2 = st.columns(2)

            with col1:
                start_date = st.date_input(
                    "Từ ngày",
                    value=date.today().replace(day=1),
                    key="dashboard_start"
                )

            with col2:
                end_date = st.date_input(
                    "Đến ngày",
                    value=date.today(),
                    key="dashboard_end"
                )

            if start_date > end_date:
                st.error("Ngày bắt đầu không được lớn hơn ngày kết thúc.")
            else:
                conn = get_connection()

                bills = pd.read_sql_query(
                    "SELECT * FROM bills",
                    conn
                )

                expenses = pd.read_sql_query(
                    "SELECT * FROM expenses",
                    conn
                )

                items = pd.read_sql_query(
                    "SELECT * FROM bill_items",
                    conn
                )

                conn.close()

                if not bills.empty:
                    bills["date"] = pd.to_datetime(
                        bills["created_at"], errors="coerce"
                    ).dt.date

                    filtered_bills = bills[
                        (bills["date"] >= start_date) &
                        (bills["date"] <= end_date)
                    ]

                    bill_ids = filtered_bills["id"].tolist()

                    filtered_items = items[
                        items["bill_id"].isin(bill_ids)
                    ]

                    revenue = int(filtered_bills["total"].sum())
                    cogs = int(
                        (
                            filtered_items["cost"] *
                            filtered_items["quantity"]
                        ).sum()
                    ) if not filtered_items.empty else 0

                    gross_profit = revenue - cogs
                    order_count = len(filtered_bills)

                else:
                    filtered_bills = pd.DataFrame()
                    revenue = 0
                    cogs = 0
                    gross_profit = 0
                    order_count = 0

                if not expenses.empty:
                    expenses["date"] = pd.to_datetime(
                        expenses["created_at"], errors="coerce"
                    ).dt.date

                    filtered_expenses = expenses[
                        (expenses["date"] >= start_date) &
                        (expenses["date"] <= end_date)
                    ]

                    expense_total = int(
                        filtered_expenses["amount"].sum()
                    )
                else:
                    expense_total = 0

                net_profit = gross_profit - expense_total

                c1, c2, c3 = st.columns(3)
                c1.metric("💰 Doanh thu", money(revenue))
                c2.metric("📦 Giá vốn", money(cogs))
                c3.metric("📈 Lợi nhuận gộp", money(gross_profit))

                c4, c5, c6 = st.columns(3)
                c4.metric("🧾 Số đơn hàng", order_count)
                c5.metric("💸 Chi phí khác", money(expense_total))
                c6.metric("💎 Lợi nhuận ròng", money(net_profit))

                st.caption(
                    "Lợi nhuận ròng = Doanh thu - Giá vốn - Chi phí khác."
                )

                st.divider()
                st.subheader("📉 Doanh thu theo ngày")

                if not filtered_bills.empty:
                    chart_data = filtered_bills.copy()

                    chart_data["Ngày"] = chart_data["date"].astype(str)

                    chart_data = chart_data.groupby(
                        "Ngày"
                    )["total"].sum()

                    st.bar_chart(chart_data)
                else:
                    st.info("Chưa có doanh thu trong khoảng thời gian này.")

        # =================================================
        # 13. PRODUCT MANAGEMENT
        # =================================================

        with admin_page[1]:

            st.subheader("🍽️ Quản lý món ăn")

            menu_all = get_menu(active_only=False)

            st.markdown("### Danh sách món ăn")

            if not menu_all.empty:

                for _, item in menu_all.iterrows():

                    with st.expander(
                        f"{item['name']} - {money(item['price'])}"
                    ):

                        c1, c2 = st.columns([1, 2])

                        with c1:
                            image_preview(item["image"], 180)

                        with c2:
                            st.write(f"**Danh mục:** {item['category']}")
                            st.write(f"**Giá bán:** {money(item['price'])}")
                            st.write(f"**Giá vốn:** {money(item['cost'])}")
                            st.write(f"**Tồn kho:** {item['stock']}")
                            st.write(
                                f"**Trạng thái:** {'Đang bán' if item['active'] else 'Ngừng bán'}"
                            )

                st.divider()

                st.markdown("### ✏️ Chỉnh sửa món ăn")

                selected_id = st.selectbox(
                    "Chọn món muốn chỉnh sửa",
                    menu_all["id"].tolist(),
                    format_func=lambda x: menu_all.loc[
                        menu_all["id"] == x, "name"
                    ].iloc[0]
                )

                selected = menu_all[
                    menu_all["id"] == selected_id
                ].iloc[0]

                image_preview(selected["image"], 220)

                edit_name = st.text_input(
                    "Tên món ăn",
                    value=selected["name"],
                    key=f"edit_name_{selected_id}"
                )

                edit_category = st.text_input(
                    "Danh mục",
                    value=selected["category"],
                    key=f"edit_category_{selected_id}"
                )

                edit_description = st.text_area(
                    "Mô tả món ăn",
                    value=selected["description"] or "",
                    key=f"edit_description_{selected_id}"
                )

                c1, c2, c3 = st.columns(3)

                with c1:
                    edit_price = st.number_input(
                        "Giá bán (VNĐ)",
                        min_value=0,
                        value=int(selected["price"]),
                        step=1000,
                        key=f"edit_price_{selected_id}"
                    )

                with c2:
                    edit_cost = st.number_input(
                        "Giá vốn (VNĐ)",
                        min_value=0,
                        value=int(selected["cost"]),
                        step=1000,
                        key=f"edit_cost_{selected_id}"
                    )

                with c3:
                    edit_stock = st.number_input(
                        "Số lượng tồn kho",
                        min_value=0,
                        value=int(selected["stock"]),
                        step=1,
                        key=f"edit_stock_{selected_id}"
                    )

                edit_active = st.checkbox(
                    "Đang kinh doanh",
                    value=bool(selected["active"]),
                    key=f"edit_active_{selected_id}"
                )

                st.markdown("#### 📸 Thay đổi ảnh món ăn")

                uploaded_edit_image = st.file_uploader(
                    "Tải ảnh mới từ máy tính",
                    type=["jpg", "jpeg", "png", "webp"],
                    key=f"edit_image_{selected_id}"
                )

                if uploaded_edit_image:
                    try:
                        st.image(
                            uploaded_edit_image,
                            caption="Ảnh mới sẽ được sử dụng",
                            width=220
                        )
                    except Exception:
                        st.error("Ảnh không hợp lệ.")

                if st.button(
                    "💾 Lưu thay đổi",
                    type="primary",
                    key=f"save_edit_{selected_id}"
                ):

                    if not edit_name.strip():
                        st.error("Tên món ăn không được để trống.")
                    else:
                        new_image_path = selected["image"]

                        if uploaded_edit_image is not None:
                            saved_path = save_uploaded_image(
                                uploaded_edit_image,
                                edit_name
                            )

                            if saved_path:
                                new_image_path = saved_path
                            else:
                                st.stop()

                        conn = get_connection()

                        conn.execute("""
                            UPDATE menu
                            SET name = ?, category = ?, price = ?,
                                cost = ?, stock = ?, image = ?,
                                description = ?, active = ?
                            WHERE id = ?
                        """, (
                            edit_name.strip(),
                            edit_category.strip() or "Khác",
                            int(edit_price),
                            int(edit_cost),
                            int(edit_stock),
                            new_image_path,
                            edit_description,
                            int(edit_active),
                            int(selected_id)
                        ))

                        conn.commit()
                        conn.close()

                        st.success("Đã cập nhật món ăn!")
                        st.rerun()

                if st.button(
                    "🗑️ Xóa món ăn này",
                    key=f"delete_product_{selected_id}"
                ):
                    conn = get_connection()

                    conn.execute(
                        "UPDATE menu SET active = 0 WHERE id = ?",
                        (int(selected_id),)
                    )

                    conn.commit()
                    conn.close()

                    st.success("Đã ngừng kinh doanh món ăn.")
                    st.rerun()

            st.divider()

            # ADD PRODUCT
            st.markdown("### ➕ Thêm món ăn mới")

            new_name = st.text_input(
                "Tên món mới",
                key="new_product_name"
            )

            new_category = st.text_input(
                "Danh mục món mới",
                value="Ăn vặt",
                key="new_product_category"
            )

            new_description = st.text_area(
                "Mô tả món mới",
                key="new_product_description"
            )

            c1, c2, c3 = st.columns(3)

            with c1:
                new_price = st.number_input(
                    "Giá bán",
                    min_value=0,
                    value=20000,
                    step=1000,
                    key="new_product_price"
                )

            with c2:
                new_cost = st.number_input(
                    "Giá vốn",
                    min_value=0,
                    value=10000,
                    step=1000,
                    key="new_product_cost"
                )

            with c3:
                new_stock = st.number_input(
                    "Số lượng ban đầu",
                    min_value=0,
                    value=20,
                    step=1,
                    key="new_product_stock"
                )

            st.markdown("#### 📸 Tải hình ảnh món ăn")

            uploaded_new_image = st.file_uploader(
                "Chọn ảnh món ăn từ máy tính",
                type=["jpg", "jpeg", "png", "webp"],
                key="new_product_image"
            )

            if uploaded_new_image is not None:
                try:
                    st.image(
                        uploaded_new_image,
                        caption="Ảnh xem trước",
                        width=250
                    )
                except Exception:
                    st.error("Không thể đọc ảnh này.")

            if st.button(
                "➕ THÊM MÓN ĂN",
                type="primary",
                use_container_width=True
            ):

                if not new_name.strip():
                    st.error("Vui lòng nhập tên món ăn.")

                elif new_price < 0 or new_cost < 0:
                    st.error("Giá bán và giá vốn không hợp lệ.")

                else:
                    image_path = ""

                    if uploaded_new_image is not None:
                        image_path = save_uploaded_image(
                            uploaded_new_image,
                            new_name
                        )

                        if not image_path:
                            st.stop()

                    conn = get_connection()

                    conn.execute("""
                        INSERT INTO menu
                        (name, category, price, cost, stock,
                         image, description, active)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                    """, (
                        new_name.strip(),
                        new_category.strip() or "Khác",
                        int(new_price),
                        int(new_cost),
                        int(new_stock),
                        image_path or "",
                        new_description
                    ))

                    conn.commit()
                    conn.close()

                    st.success("Đã thêm món ăn mới!")
                    st.rerun()

        # =================================================
        # 14. EXPENSE MANAGEMENT
        # =================================================

        with admin_page[2]:

            st.subheader("💸 Quản lý chi phí")

            with st.form("expense_form"):

                expense_name = st.text_input(
                    "Tên khoản chi",
                    placeholder="Ví dụ: Tiền điện, tiền thuê mặt bằng..."
                )

                expense_amount = st.number_input(
                    "Số tiền",
                    min_value=0,
                    value=0,
                    step=10000
                )

                expense_note = st.text_area("Ghi chú")

                submitted = st.form_submit_button(
                    "➕ Thêm khoản chi",
                    type="primary"
                )

                if submitted:

                    if not expense_name.strip():
                        st.error("Vui lòng nhập tên khoản chi.")

                    elif expense_amount <= 0:
                        st.error("Số tiền phải lớn hơn 0.")

                    else:
                        conn = get_connection()

                        conn.execute("""
                            INSERT INTO expenses
                            (name, amount, note, created_at)
                            VALUES (?, ?, ?, ?)
                        """, (
                            expense_name.strip(),
                            int(expense_amount),
                            expense_note,
                            datetime.now().isoformat(timespec="seconds")
                        ))

                        conn.commit()
                        conn.close()

                        st.success("Đã thêm khoản chi.")
                        st.rerun()

            st.divider()
            st.markdown("### Danh sách chi phí")

            conn = get_connection()

            expense_df = pd.read_sql_query(
                "SELECT * FROM expenses ORDER BY id DESC",
                conn
            )

            conn.close()

            if expense_df.empty:
                st.info("Chưa có khoản chi nào.")
            else:
                expense_df["Ngày"] = expense_df["created_at"].apply(
                    format_datetime
                )

                expense_df["Số tiền"] = expense_df["amount"].apply(
                    money
                )

                st.dataframe(
                    expense_df[
                        ["id", "name", "Ngày", "Số tiền", "note"]
                    ].rename(columns={
                        "id": "Mã",
                        "name": "Khoản chi",
                        "note": "Ghi chú"
                    }),
                    use_container_width=True,
                    hide_index=True
                )

                expense_id = st.selectbox(
                    "Chọn khoản chi cần xóa",
                    expense_df["id"].tolist(),
                    format_func=lambda x: expense_df.loc[
                        expense_df["id"] == x, "name"
                    ].iloc[0]
                )

                if st.button("🗑️ Xóa khoản chi"):
                    conn = get_connection()

                    conn.execute(
                        "DELETE FROM expenses WHERE id = ?",
                        (int(expense_id),)
                    )

                    conn.commit()
                    conn.close()

                    st.success("Đã xóa khoản chi.")
                    st.rerun()

        # =================================================
        # 15. REPORTS
        # =================================================

        with admin_page[3]:

            st.subheader("📈 Báo cáo kinh doanh")

            conn = get_connection()

            bills = pd.read_sql_query(
                "SELECT * FROM bills ORDER BY id DESC",
                conn
            )

            items = pd.read_sql_query(
                "SELECT * FROM bill_items",
                conn
            )

            menu_report = pd.read_sql_query(
                "SELECT * FROM menu",
                conn
            )

            conn.close()

            if bills.empty:
                st.info("Chưa có dữ liệu bán hàng.")
            else:
                bills["Ngày"] = pd.to_datetime(
                    bills["created_at"], errors="coerce"
                ).dt.date

                st.markdown("### Doanh thu theo ngày")

                daily = bills.groupby("Ngày")["total"].sum()
                st.line_chart(daily)

                st.markdown("### Món bán chạy")

                if not items.empty:
                    best_sellers = items.groupby(
                        "product_name"
                    )["quantity"].sum().sort_values(
                        ascending=False
                    )

                    st.bar_chart(best_sellers)

                    st.markdown("### Thống kê số lượng bán")

                    st.dataframe(
                        best_sellers.reset_index().rename(
                            columns={
                                "product_name": "Tên món",
                                "quantity": "Số lượng bán"
                            }
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

                st.markdown("### Cảnh báo tồn kho")

                low_stock = menu_report[
                    (menu_report["active"] == 1) &
                    (menu_report["stock"] <= 5)
                ]

                if low_stock.empty:
                    st.success("Không có món nào sắp hết hàng.")
                else:
                    st.warning("Các món cần nhập thêm hàng:")

                    st.dataframe(
                        low_stock[["name", "stock"]].rename(
                            columns={
                                "name": "Tên món",
                                "stock": "Tồn kho"
                            }
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

        # =================================================
        # 16. BILL MANAGEMENT
        # =================================================

        with admin_page[4]:

            st.subheader("🧾 Quản lý hóa đơn")

            conn = get_connection()

            all_bills = pd.read_sql_query(
                "SELECT * FROM bills ORDER BY id DESC",
                conn
            )

            conn.close()

            if all_bills.empty:
                st.info("Chưa có hóa đơn nào.")
            else:

                all_bills["Ngày tạo"] = all_bills["created_at"].apply(
                    format_datetime
                )

                all_bills["Tổng tiền"] = all_bills["total"].apply(
                    money
                )

                st.dataframe(
                    all_bills[
                        ["id", "customer", "Ngày tạo", "Tổng tiền"]
                    ].rename(columns={
                        "id": "Mã hóa đơn",
                        "customer": "Khách hàng"
                    }),
                    use_container_width=True,
                    hide_index=True
                )

                chosen_bill = st.selectbox(
                    "Chọn hóa đơn",
                    all_bills["id"].tolist(),
                    key="admin_selected_bill"
                )

                show_receipt(int(chosen_bill))

                st.markdown("### Chi tiết món trong hóa đơn")

                detail = get_bill_items(int(chosen_bill))

                if not detail.empty:
                    detail["Đơn giá"] = detail["price"].apply(money)
                    detail["Thành tiền"] = detail["subtotal"].apply(money)

                    st.dataframe(
                        detail[
                            ["product_name", "quantity",
                             "Đơn giá", "Thành tiền"]
                        ].rename(columns={
                            "product_name": "Món ăn",
                            "quantity": "Số lượng"
                        }),
                        use_container_width=True,
                        hide_index=True
                    )

# =====================================================
# 18. FOOTER
# =====================================================

st.markdown("---")

st.markdown(
    f"<div style='text-align:center;color:#9b3c19;'>"
    f"❤️ Cảm ơn bạn đã ghé thăm <b>{SHOP_NAME}</b> ❤️"
    f"</div>",
    unsafe_allow_html=True
)
