
import streamlit as st
import sqlite3
import os
import hmac
import uuid
from pathlib import Path
from datetime import datetime, date, timedelta
import pandas as pd
import streamlit.components.v1 as components

# =====================================================
# 1. CẤU HÌNH WEBSITE
# =====================================================

st.set_page_config(
    page_title="Ăn Vặt Nhà Mình",
    page_icon="🍟",
    layout="wide"
)

SHOP_NAME = "ĂN VẶT NHÀ MÌNH"

# MẬT KHẨU ĐĂNG NHẬP ADMIN
ADMIN_PASSWORD = "1234567899"

DB_FILE = "snack_shop.db"

IMAGE_FOLDER = Path("assets/images")
IMAGE_FOLDER.mkdir(parents=True, exist_ok=True)

BANNER_IMAGE = IMAGE_FOLDER / "banner_chao_mung_quan_an.png"


# =====================================================
# 2. KẾT NỐI DATABASE
# =====================================================

def get_connection():
    return sqlite3.connect(DB_FILE, check_same_thread=False)


def init_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            cost INTEGER NOT NULL DEFAULT 0,
            category TEXT,
            image TEXT,
            stock INTEGER DEFAULT 0,
            active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id TEXT PRIMARY KEY,
            created_at TEXT,
            total INTEGER,
            total_cost INTEGER,
            total_qty INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bill_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id TEXT,
            menu_id INTEGER,
            item_name TEXT,
            price INTEGER,
            unit_cost INTEGER,
            quantity INTEGER,
            subtotal INTEGER,
            cost_total INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_date TEXT,
            category TEXT,
            description TEXT,
            amount INTEGER,
            created_at TEXT
        )
    """)

    conn.commit()

    # Thêm menu mẫu nếu database chưa có món ăn
    cur.execute("SELECT COUNT(*) FROM menu")
    count = cur.fetchone()[0]

    if count == 0:
        sample_menu = [
            ("Bánh tráng trộn", 25000, 12000, "Đồ ăn", "https://cdn-media.sforum.vn/storage/app/media/wp-content/uploads/2023/10/cach-lam-banh-trang-tron-thumb.jpg", 50, 1),
            ("Tokbokki", 35000, 18000, "Đồ ăn", "https://storage.googleapis.com/onelife-public/blog.onelife.vn/2023/09/ed2d55a6-1.png", 40, 1),
            ("Khoai tây chiên", 30000, 13000, "Đồ ăn", "https://file.hstatic.net/200000700229/article/chien-khoai-tay-bang-noi-chien-khong-dau-thumb_924cdf6af0fe41eeba255eb227e58ad5.jpg", 50, 1),
            ("Gà viên chiên", 35000, 19000, "Đồ ăn", "https://nguyenhafood.vn/uploads/files/ga-chien-gion-cp%20%285%29.png", 40, 1),
            ("Xúc xích chiên", 20000, 10000, "Đồ ăn", "https://cdn-media.sforum.vn/storage/app/media/wp-content/uploads/2023/09/cach-nuong-xuc-xich.jpg", 50, 1),
            ("Mì trộn", 40000, 21000, "Đồ ăn", "https://tamlong.com.vn/wp-content/uploads/khoa-hoc-lam-mi-tron-truyen-thong-de-kinh-doanh-tphcm-1.jpg", 30, 1),
            ("Trà đào", 25000, 9000, "Nước uống", "https://vivastarcoffee.com/pb/api/files/products/enat9012zkpuw6x/tra_dao_chanh_sa_5_t8flicvxha.jpg", 50, 1),
            ("Trà sữa trân châu", 30000, 12000, "Nước uống", "https://bizweb.dktcdn.net/100/004/714/files/tra-sua-truyen-thong-58979725-ec2a-4f3e-9cb7-163ce294ad85.jpg?v=1631783303457", 50, 1),
            ("Nước suối", 10000, 4000, "Nước uống", "https://product.hstatic.net/200000534989/product/dsc08282-enhanced-nr_1_6b28545be8384dff9fa6e786214a2ed1_master.jpg", 50, 1)
        ]

        cur.executemany("""
            INSERT INTO menu
            (name, price, cost, category, image, stock, active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, sample_menu)

    conn.commit()
    conn.close()


init_database()


# =====================================================
# 3. CÁC HÀM HỖ TRỢ
# =====================================================

def money(value):
    return f"{int(value):,} đ".replace(",", ".")


def get_menu(include_inactive=False):
    conn = get_connection()

    if include_inactive:
        query = "SELECT * FROM menu ORDER BY id"
        data = pd.read_sql_query(query, conn)
    else:
        query = "SELECT * FROM menu WHERE active = 1 ORDER BY id"
        data = pd.read_sql_query(query, conn)

    conn.close()
    return data


def get_bill_items(bill_id):
    conn = get_connection()
    data = pd.read_sql_query(
        "SELECT * FROM bill_items WHERE bill_id = ?",
        conn,
        params=(bill_id,)
    )
    conn.close()
    return data


def get_image(image_path):
    if image_path:
        path = Path(image_path)
        if path.exists():
            return str(path)

    return None


def show_receipt(bill_id):
    conn = get_connection()

    bill = pd.read_sql_query(
        "SELECT * FROM bills WHERE id = ?",
        conn,
        params=(bill_id,)
    )

    items = get_bill_items(bill_id)
    conn.close()

    if bill.empty:
        st.error("Không tìm thấy hóa đơn.")
        return

    info = bill.iloc[0]

    st.markdown("---")
    st.subheader("🧾 HÓA ĐƠN THANH TOÁN")
    st.markdown(f"**{SHOP_NAME}**")
    st.write(f"Mã hóa đơn: `{bill_id}`")
    st.write(f"Thời gian: {info['created_at']}")

    st.markdown("---")

    for _, item in items.iterrows():
        st.write(
            f"{item['item_name']} x {item['quantity']} "
            f"= {money(item['subtotal'])}"
        )

    st.markdown("---")
    st.markdown(f"### Tổng thanh toán: {money(info['total'])}")
    st.write("Cảm ơn bạn đã ủng hộ cửa hàng!")

    receipt_text = f"""
{SHOP_NAME}
HOA DON THANH TOAN

Ma hoa don: {bill_id}
Thoi gian: {info['created_at']}

"""

    for _, item in items.iterrows():
        receipt_text += (
            f"{item['item_name']} x {item['quantity']} "
            f"= {money(item['subtotal'])}\n"
        )

    receipt_text += f"\nTONG TIEN: {money(info['total'])}"
    receipt_text += "\nCam on quy khach!"

    st.download_button(
        "📥 Tải hóa đơn",
        data=receipt_text,
        file_name=f"hoa_don_{bill_id}.txt",
        mime="text/plain"
    )


# =====================================================
# 4. GIAO DIỆN VÀ HIỆU ỨNG
# =====================================================

st.markdown("""
<style>
    .stApp {
        background-color: #fffaf4;
    }

    h1, h2, h3 {
        color: #8b3e16;
    }

    .welcome {
        background: linear-gradient(120deg, #ffb347, #ffcc80);
        padding: 25px;
        border-radius: 15px;
        text-align: center;
        color: #542400;
        margin-bottom: 20px;
    }

    .marquee {
        overflow: hidden;
        white-space: nowrap;
        background: #8b3e16;
        color: white;
        padding: 12px;
        border-radius: 10px;
        font-weight: bold;
        font-size: 18px;
        margin-bottom: 20px;
    }

    .marquee span {
        display: inline-block;
        padding-left: 100%;
        animation: marquee 15s linear infinite;
    }

    @keyframes marquee {
        0% { transform: translateX(0); }
        100% { transform: translateX(-100%); }
    }

    .product-card {
        background: white;
        border: 1px solid #f0d7bd;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 10px;
    }

    div.stButton > button {
        background-color: #e87924;
        color: white;
        border-radius: 8px;
        border: none;
    }

    div.stButton > button:hover {
        background-color: #bd5712;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 5. TRANG CHÀO MỪNG
# =====================================================

if "fireworks_seen" not in st.session_state:
    st.session_state.fireworks_seen = False

st.markdown(f"""
<div class="welcome">
    <h1>🍟 {SHOP_NAME} 🍹</h1>
    <h3>Ăn ngon mỗi ngày - Vui vẻ mỗi lúc!</h3>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="marquee">
    <span>🎉 CHÀO MỪNG ĐẾN VỚI QUÁN ĂN CỦA CHÚNG TÔI 🎉</span>
</div>
""", unsafe_allow_html=True)

# Pháo hoa chỉ chạy một lần khi mở phiên
if not st.session_state.fireworks_seen:
    components.html("""
    <script>
    const canvas = document.createElement("canvas");
    canvas.width = 700;
    canvas.height = 250;
    canvas.style.width = "100%";
    canvas.style.height = "250px";
    canvas.style.position = "relative";
    document.body.appendChild(canvas);

    const ctx = canvas.getContext("2d");
    let particles = [];

    for (let i = 0; i < 100; i++) {
        particles.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            r: Math.random() * 4 + 1,
            dx: (Math.random() - 0.5) * 5,
            dy: (Math.random() - 0.5) * 5,
            life: 80
        });
    }

    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        particles.forEach((p) => {
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
            ctx.fillStyle = `hsl(${Math.random()*360},100%,60%)`;
            ctx.fill();

            p.x += p.dx;
            p.y += p.dy;
            p.life--;
        });

        particles = particles.filter(p => p.life > 0);

        if (particles.length > 0) {
            requestAnimationFrame(animate);
        } else {
            canvas.remove();
        }
    }

    animate();
    </script>
    """, height=270)

    st.session_state.fireworks_seen = True

if BANNER_IMAGE.exists():
    st.image(str(BANNER_IMAGE), use_container_width=True)


# =====================================================
# 6. SIDEBAR - ĐIỀU HƯỚNG
# =====================================================

st.sidebar.title("🍟 MENU QUÁN ĂN")

if "page" not in st.session_state:
    st.session_state.page = "Trang chủ"

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

page = st.sidebar.radio(
    "Chọn trang",
    [
        "Trang chủ",
        "Menu món ăn",
        "Lịch sử hóa đơn",
        "Admin"
    ],
    key="navigation"
)

st.sidebar.markdown("---")
st.sidebar.caption("© 2026 - Ăn Vặt Nhà Mình")


# =====================================================
# 7. TRANG CHỦ
# =====================================================

if page == "Trang chủ":

    st.title("🏠 Chào mừng đến với cửa hàng!")

    st.write("""
    Chúng tôi mang đến những món ăn vặt thơm ngon,
    hấp dẫn với mức giá phù hợp.
    """)

    col1, col2, col3 = st.columns(3)

    col1.metric("🍟 Món ăn", len(get_menu()))
    col2.metric("🛒 Đặt hàng", "Nhanh chóng")
    col3.metric("❤️ Chất lượng", "Tận tâm")

    st.info("Hãy chọn mục **Menu món ăn** để bắt đầu đặt hàng nhé!")


# =====================================================
# 8. TRANG MENU VÀ ĐẶT HÀNG
# =====================================================

elif page == "Menu món ăn":

    st.title("🍟 MENU MÓN ĂN")

    menu = get_menu()

    if menu.empty:
        st.warning("Hiện chưa có món ăn nào.")
    else:
        search = st.text_input("🔍 Tìm kiếm món ăn")

        categories = ["Tất cả"] + sorted(
            menu["category"].dropna().unique().tolist()
        )

        category = st.selectbox("Danh mục", categories)

        if search:
            menu = menu[
                menu["name"].str.contains(search, case=False, na=False)
            ]

        if category != "Tất cả":
            menu = menu[menu["category"] == category]

        st.markdown("---")

        quantities = {}

        for _, item in menu.iterrows():

            with st.container(border=True):
                col1, col2, col3 = st.columns([1, 2, 1])

                with col1:
                    image_path = get_image(item["image"])

                    if image_path:
                        st.image(image_path, use_container_width=True)
                    else:
                        st.markdown("### 🍽️")

                with col2:
                    st.subheader(item["name"])
                    st.write(f"Giá: **{money(item['price'])}**")
                    st.caption(f"Danh mục: {item['category']}")
                    st.caption(f"Còn lại: {item['stock']} phần")

                with col3:
                    quantity = st.number_input(
                        "Số lượng",
                        min_value=0,
                        max_value=max(0, int(item["stock"])),
                        value=0,
                        step=1,
                        key=f"quantity_{item['id']}"
                    )

                    if st.button(
                        "Thêm vào giỏ",
                        key=f"add_{item['id']}"
                    ):
                        if quantity > 0:
                            current = st.session_state.cart.get(
                                int(item["id"]), 0
                            )
                            new_quantity = current + int(quantity)

                            if new_quantity <= int(item["stock"]):
                                st.session_state.cart[int(item["id"])] = (
                                    new_quantity
                                )
                                st.success("Đã thêm vào giỏ hàng!")
                            else:
                                st.error("Số lượng vượt quá tồn kho.")

    # GIỎ HÀNG
    st.markdown("---")
    st.title("🛒 GIỎ HÀNG")

    conn = get_connection()
    cart_total = 0
    cart_items = []

    for menu_id, quantity in list(st.session_state.cart.items()):
        item = conn.execute(
            "SELECT * FROM menu WHERE id = ? AND active = 1",
            (menu_id,)
        ).fetchone()

        if item is None:
            continue

        item_id, name, price, cost, category, image, stock, active = item

        if quantity > stock:
            quantity = stock
            st.session_state.cart[menu_id] = quantity

        if quantity <= 0:
            continue

        subtotal = price * quantity
        cart_total += subtotal

        cart_items.append({
            "id": item_id,
            "name": name,
            "price": price,
            "cost": cost,
            "quantity": quantity,
            "subtotal": subtotal,
            "stock": stock
        })

    conn.close()

    if not cart_items:
        st.info("Giỏ hàng của bạn đang trống.")
    else:
        for item in cart_items:
            col1, col2, col3 = st.columns([3, 2, 1])

            col1.write(item["name"])
            col2.write(
                f"{item['quantity']} x {money(item['price'])}"
            )
            col3.write(money(item["subtotal"]))

        st.markdown(f"### Tổng tiền: {money(cart_total)}")

        if st.button("🗑️ Xóa toàn bộ giỏ hàng"):
            st.session_state.cart = {}
            st.rerun()

        if st.button("💳 XÁC NHẬN THANH TOÁN", type="primary"):

            conn = get_connection()
            cur = conn.cursor()

            # Kiểm tra tồn kho lần cuối trước khi thanh toán
            valid = True

            for item in cart_items:
                stock_row = cur.execute(
                    "SELECT stock FROM menu WHERE id = ?",
                    (item["id"],)
                ).fetchone()

                if stock_row is None or stock_row[0] < item["quantity"]:
                    valid = False
                    break

            if not valid:
                st.error("Tồn kho đã thay đổi. Vui lòng kiểm tra lại giỏ hàng.")
                conn.close()
            else:
                bill_id = str(uuid.uuid4())[:8].upper()
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

                total_cost = sum(
                    item["cost"] * item["quantity"]
                    for item in cart_items
                )

                total_qty = sum(
                    item["quantity"] for item in cart_items
                )

                cur.execute("""
                    INSERT INTO bills
                    (id, created_at, total, total_cost, total_qty)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    bill_id, now, cart_total, total_cost, total_qty
                ))

                for item in cart_items:
                    cur.execute("""
                        INSERT INTO bill_items
                        (bill_id, menu_id, item_name, price,
                         unit_cost, quantity, subtotal, cost_total)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        bill_id,
                        item["id"],
                        item["name"],
                        item["price"],
                        item["cost"],
                        item["quantity"],
                        item["subtotal"],
                        item["cost"] * item["quantity"]
                    ))

                    cur.execute("""
                        UPDATE menu
                        SET stock = stock - ?
                        WHERE id = ?
                    """, (item["quantity"], item["id"]))

                conn.commit()
                conn.close()

                st.session_state.cart = {}
                st.session_state.last_bill = bill_id

                st.success("Thanh toán thành công!")
                st.rerun()

    if st.session_state.get("last_bill"):
        st.markdown("---")
        st.success("Hóa đơn mới nhất của bạn:")
        show_receipt(st.session_state.last_bill)


# =====================================================
# 9. LỊCH SỬ HÓA ĐƠN
# =====================================================

elif page == "Lịch sử hóa đơn":

    st.title("📜 LỊCH SỬ HÓA ĐƠN")

    conn = get_connection()

    bills = pd.read_sql_query(
        "SELECT * FROM bills ORDER BY created_at DESC",
        conn
    )

    conn.close()

    if bills.empty:
        st.info("Chưa có hóa đơn nào.")
    else:
        st.dataframe(
            bills[["id", "created_at", "total", "total_qty"]],
            use_container_width=True,
            hide_index=True
        )

        selected_bill = st.selectbox(
            "Chọn hóa đơn để xem",
            bills["id"].tolist()
        )

        show_receipt(selected_bill)


# =====================================================
# 10. TRANG ADMIN - ĐĂNG NHẬP
# =====================================================

elif page == "Admin":

    st.title("🔐 QUẢN TRỊ CỬA HÀNG")

    if not st.session_state.admin_logged_in:

        st.subheader("Đăng nhập Admin")

        password = st.text_input(
            "Nhập mật khẩu Admin",
            type="password"
        )

        if st.button("ĐĂNG NHẬP", type="primary"):

            if hmac.compare_digest(password, ADMIN_PASSWORD):
                st.session_state.admin_logged_in = True
                st.success("Đăng nhập thành công!")
                st.rerun()
            else:
                st.error("Mật khẩu không chính xác!")

    else:

        st.success("Bạn đang đăng nhập với quyền Admin.")

        if st.button("Đăng xuất"):
            st.session_state.admin_logged_in = False
            st.rerun()

        admin_page = st.selectbox(
            "Chọn chức năng quản trị",
            [
                "Tổng quan",
                "Quản lý món ăn",
                "Quản lý chi phí",
                "Báo cáo bán hàng",
                "Quản lý hóa đơn"
            ]
        )

        # =================================================
        # 11. DASHBOARD
        # =================================================

        if admin_page == "Tổng quan":

            st.header("📊 TỔNG QUAN KINH DOANH")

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

                bills = pd.read_sql_query("""
                    SELECT * FROM bills
                    WHERE substr(created_at, 7, 4) || '-' ||
                          substr(created_at, 4, 2) || '-' ||
                          substr(created_at, 1, 2)
                          BETWEEN ? AND ?
                """, conn, params=(
                    start_date.isoformat(),
                    end_date.isoformat()
                ))

                expenses = pd.read_sql_query("""
                    SELECT * FROM expenses
                    WHERE expense_date BETWEEN ? AND ?
                """, conn, params=(
                    start_date.isoformat(),
                    end_date.isoformat()
                ))

                conn.close()

                revenue = int(bills["total"].sum()) if not bills.empty else 0
                cost = int(bills["total_cost"].sum()) if not bills.empty else 0
                expense_total = (
                    int(expenses["amount"].sum())
                    if not expenses.empty else 0
                )
                profit = revenue - cost
                net_profit = profit - expense_total

                col1, col2, col3 = st.columns(3)
                col1.metric("💰 Doanh thu", money(revenue))
                col2.metric("📦 Giá vốn", money(cost))
                col3.metric("📈 Lợi nhuận gộp", money(profit))

                col4, col5, col6 = st.columns(3)
                col4.metric("🧾 Số hóa đơn", len(bills))
                col5.metric("💸 Chi phí khác", money(expense_total))
                col6.metric("💵 Lợi nhuận ròng", money(net_profit))

                st.markdown("---")
                st.subheader("📅 Doanh thu theo ngày")

                if not bills.empty:
                    bills["day"] = bills["created_at"].str[:10]
                    daily = (
                        bills.groupby("day")["total"]
                        .sum()
                        .reset_index()
                    )
                    daily.columns = ["Ngày", "Doanh thu"]

                    st.line_chart(
                        daily.set_index("Ngày")
                    )
                else:
                    st.info("Chưa có doanh thu trong khoảng thời gian này.")

        # =================================================
        # 12. QUẢN LÝ MÓN ĂN
        # =================================================

        elif admin_page == "Quản lý món ăn":

            st.header("🍟 QUẢN LÝ MENU")

            menu = get_menu(include_inactive=True)

            st.dataframe(
                menu,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("---")
            st.subheader("Chỉnh sửa món ăn")

            if not menu.empty:
                selected_id = st.selectbox(
                    "Chọn món",
                    menu["id"].tolist()
                )

                selected = menu[menu["id"] == selected_id].iloc[0]

                with st.form("edit_product"):
                    name = st.text_input("Tên món", selected["name"])
                    price = st.number_input(
                        "Giá bán",
                        min_value=0,
                        value=int(selected["price"]),
                        step=1000
                    )
                    cost = st.number_input(
                        "Giá vốn",
                        min_value=0,
                        value=int(selected["cost"]),
                        step=1000
                    )
                    category = st.text_input(
                        "Danh mục",
                        str(selected["category"] or "")
                    )
                    image = st.text_input(
                        "Đường dẫn hình ảnh",
                        str(selected["image"] or "")
                    )
                    stock = st.number_input(
                        "Tồn kho",
                        min_value=0,
                        value=int(selected["stock"])
                    )
                    active = st.checkbox(
                        "Đang bán",
                        value=bool(selected["active"])
                    )

                    submitted = st.form_submit_button("Lưu thay đổi")

                    if submitted:
                        conn = get_connection()
                        conn.execute("""
                            UPDATE menu
                            SET name=?, price=?, cost=?, category=?,
                                image=?, stock=?, active=?
                            WHERE id=?
                        """, (
                            name, price, cost, category, image,
                            stock, int(active), selected_id
                        ))
                        conn.commit()
                        conn.close()

                        st.success("Đã cập nhật món ăn!")
                        st.rerun()

            st.markdown("---")
            st.subheader("➕ Thêm món ăn mới")

            with st.form("add_product"):
                new_name = st.text_input("Tên món mới")
                new_price = st.number_input(
                    "Giá bán mới",
                    min_value=0,
                    step=1000,
                    key="new_price"
                )
                new_cost = st.number_input(
                    "Giá vốn mới",
                    min_value=0,
                    step=1000,
                    key="new_cost"
                )
                new_category = st.text_input("Danh mục mới")
                new_image = st.text_input(
                    "Đường dẫn hình ảnh mới"
                )
                new_stock = st.number_input(
                    "Số lượng tồn kho",
                    min_value=0,
                    step=1,
                    key="new_stock"
                )

                add_submitted = st.form_submit_button("Thêm món")

                if add_submitted:
                    if not new_name.strip():
                        st.error("Vui lòng nhập tên món.")
                    else:
                        conn = get_connection()
                        conn.execute("""
                            INSERT INTO menu
                            (name, price, cost, category,
                             image, stock, active)
                            VALUES (?, ?, ?, ?, ?, ?, 1)
                        """, (
                            new_name, new_price, new_cost,
                            new_category, new_image, new_stock
                        ))
                        conn.commit()
                        conn.close()

                        st.success("Đã thêm món ăn!")
                        st.rerun()

        # =================================================
        # 13. QUẢN LÝ CHI PHÍ
        # =================================================

        elif admin_page == "Quản lý chi phí":

            st.header("💸 QUẢN LÝ CHI PHÍ")

            with st.form("add_expense"):
                expense_date = st.date_input(
                    "Ngày chi phí",
                    value=date.today()
                )
                expense_category = st.selectbox(
                    "Loại chi phí",
                    [
                        "Tiền điện",
                        "Tiền nước",
                        "Tiền thuê mặt bằng",
                        "Lương nhân viên",
                        "Marketing",
                        "Khác"
                    ]
                )
                description = st.text_input("Mô tả")
                amount = st.number_input(
                    "Số tiền",
                    min_value=0,
                    step=1000
                )

                if st.form_submit_button("Thêm chi phí"):
                    if amount > 0:
                        conn = get_connection()
                        conn.execute("""
                            INSERT INTO expenses
                            (expense_date, category, description,
                             amount, created_at)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            expense_date.isoformat(),
                            expense_category,
                            description,
                            amount,
                            datetime.now().isoformat()
                        ))
                        conn.commit()
                        conn.close()

                        st.success("Đã thêm chi phí!")
                        st.rerun()

            st.markdown("---")
            st.subheader("Danh sách chi phí")

            conn = get_connection()
            expenses = pd.read_sql_query(
                "SELECT * FROM expenses ORDER BY expense_date DESC",
                conn
            )
            conn.close()

            if expenses.empty:
                st.info("Chưa có chi phí.")
            else:
                st.dataframe(
                    expenses,
                    use_container_width=True,
                    hide_index=True
                )

                expense_id = st.selectbox(
                    "Chọn mã chi phí để xóa",
                    expenses["id"].tolist()
                )

                if st.button("🗑️ Xóa chi phí đã chọn"):
                    conn = get_connection()
                    conn.execute(
                        "DELETE FROM expenses WHERE id=?",
                        (expense_id,)
                    )
                    conn.commit()
                    conn.close()

                    st.success("Đã xóa chi phí!")
                    st.rerun()

        # =================================================
        # 14. BÁO CÁO BÁN HÀNG
        # =================================================

        elif admin_page == "Báo cáo bán hàng":

            st.header("📈 BÁO CÁO BÁN HÀNG")

            conn = get_connection()

            report = pd.read_sql_query("""
                SELECT
                    item_name AS 'Tên món',
                    SUM(quantity) AS 'Số lượng bán',
                    SUM(subtotal) AS 'Doanh thu',
                    SUM(cost_total) AS 'Giá vốn',
                    SUM(subtotal - cost_total) AS 'Lợi nhuận gộp'
                FROM bill_items
                GROUP BY item_name
                ORDER BY SUM(quantity) DESC
            """, conn)

            stock = pd.read_sql_query("""
                SELECT name AS 'Tên món',
                       stock AS 'Tồn kho'
                FROM menu
                WHERE active = 1
                ORDER BY stock ASC
            """, conn)

            conn.close()

            st.subheader("🏆 Các món bán chạy")
            if report.empty:
                st.info("Chưa có dữ liệu bán hàng.")
            else:
                st.dataframe(
                    report,
                    use_container_width=True,
                    hide_index=True
                )

            st.markdown("---")
            st.subheader("⚠️ Cảnh báo tồn kho")

            if not stock.empty:
                low_stock = stock[stock["Tồn kho"] <= 10]

                if low_stock.empty:
                    st.success("Tồn kho hiện tại ổn định.")
                else:
                    st.warning("Một số món sắp hết hàng!")
                    st.dataframe(
                        low_stock,
                        use_container_width=True,
                        hide_index=True
                    )

        # =================================================
        # 15. QUẢN LÝ HÓA ĐƠN ADMIN
        # =================================================

        elif admin_page == "Quản lý hóa đơn":

            st.header("🧾 QUẢN LÝ HÓA ĐƠN")

            conn = get_connection()

            bills = pd.read_sql_query(
                "SELECT * FROM bills ORDER BY created_at DESC",
                conn
            )

            conn.close()

            if bills.empty:
                st.info("Chưa có hóa đơn.")
            else:
                st.dataframe(
                    bills,
                    use_container_width=True,
                    hide_index=True
                )

                selected_bill = st.selectbox(
                    "Chọn hóa đơn để xem chi tiết",
                    bills["id"].tolist()
                )

                show_receipt(selected_bill)


# =====================================================
# 16. FOOTER
# =====================================================

st.markdown("---")
st.caption(
    f"© {datetime.now().year} {SHOP_NAME} | "
    "Cảm ơn bạn đã ghé thăm!"
)
