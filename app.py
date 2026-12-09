
import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import os
import hmac
import uuid

from pathlib import Path
from datetime import datetime, date, timedelta

# ==========================================
# 1. CẤU HÌNH WEBSITE
# ==========================================

st.set_page_config(
    page_title="Ăn Vặt Nhà Mình",
    page_icon="🍟",
    layout="wide"
)

BASE = Path(__file__).parent
IMG = BASE / "assets" / "images"
DB = BASE / "snack_shop.db"

SHOP = "ĂN VẶT NHÀ MÌNH"
BANNER = IMG / "banner_chao_mung_quan_an.png"


# ==========================================
# 2. MẬT KHẨU ADMIN
# ==========================================

def get_admin_password():
    try:
        password = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:
        password = ""

    return str(password or os.getenv("ADMIN_PASSWORD", ""))


# ==========================================
# 3. KẾT NỐI DATABASE
# ==========================================

def db():
    conn = sqlite3.connect(DB, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ==========================================
# 4. DỮ LIỆU MÓN ĂN BAN ĐẦU
# ==========================================

SEED_MENU = [
    ("M001", "Bánh tráng trộn", 25000, 12000, "Đồ ăn", "banh_trang_tron.jpg", 100),
    ("M002", "Tokbokki", 35000, 18000, "Đồ ăn", "tokbokki.jpg", 100),
    ("M003", "Khoai tây chiên", 30000, 13000, "Đồ ăn", "khoai_tay_chien.jpg", 100),
    ("M004", "Gà viên chiên", 35000, 19000, "Đồ ăn", "ga_vien_chien.jpg", 100),
    ("M005", "Xúc xích chiên", 20000, 10000, "Đồ ăn", "xuc_xich_chien.jpg", 100),
    ("M006", "Mì trộn", 40000, 21000, "Đồ ăn", "mi_tron.jpg", 100),
    ("M007", "Trà đào", 25000, 9000, "Nước uống", "tra_dao.jpg", 100),
    ("M008", "Trà sữa trân châu", 30000, 12000, "Nước uống", "tra_sua_tran_chau.jpg", 100),
    ("M009", "Nước suối", 10000, 4000, "Nước uống", "nuoc_suoi.jpg", 100),
]


# ==========================================
# 5. KHỞI TẠO DATABASE
# ==========================================

def init_db():

    with db() as conn:

        conn.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            cost INTEGER NOT NULL,
            category TEXT NOT NULL,
            image TEXT,
            stock INTEGER NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id TEXT PRIMARY KEY,
            created_at TEXT,
            total INTEGER,
            total_cost INTEGER,
            total_qty INTEGER
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS bill_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id TEXT,
            menu_id TEXT,
            item_name TEXT,
            price INTEGER,
            unit_cost INTEGER,
            quantity INTEGER,
            subtotal INTEGER,
            cost_total INTEGER,
            FOREIGN KEY(bill_id)
            REFERENCES bills(id)
            ON DELETE CASCADE
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_date TEXT,
            category TEXT,
            description TEXT,
            amount INTEGER,
            created_at TEXT
        )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM menu"
        ).fetchone()[0]

        if count == 0:
            conn.executemany("""
            INSERT INTO menu
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, SEED_MENU)


init_db()


# ==========================================
# 6. HÀM HỖ TRỢ
# ==========================================

def money(number):
    return f"{int(number or 0):,}".replace(",", ".") + " đ"


def get_menu(active_only=True):

    with db() as conn:

        sql = "SELECT * FROM menu"

        if active_only:
            sql += " WHERE active=1"

        sql += " ORDER BY name"

        return [
            dict(row)
            for row in conn.execute(sql).fetchall()
        ]


def get_bill_items(bill_id):

    with db() as conn:

        rows = conn.execute(
            "SELECT * FROM bill_items WHERE bill_id=?",
            (bill_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def get_food_image(item):

    image_path = IMG / (item.get("image") or "")

    if image_path.is_file():
        return str(image_path)

    fallback = {
        "M001": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=700",
        "M002": "https://images.unsplash.com/photo-1635363638580-c2809d049eee?w=700",
        "M003": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=700",
        "M004": "https://images.unsplash.com/photo-1562967914-608f82629710?w=700",
        "M005": "https://images.unsplash.com/photo-1558030006-450675393462?w=700",
        "M006": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=700",
        "M007": "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=700",
        "M008": "https://images.unsplash.com/photo-1558857563-b371033873b8?w=700",
        "M009": "https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=700",
    }

    return fallback.get(
        item["id"],
        "https://placehold.co/600x400?text=Food"
    )


def make_receipt(bill, items):

    lines = [
        SHOP,
        "HOA DON THANH TOAN",
        "=" * 35,
        f"Ma hoa don: {bill['id']}",
        f"Thoi gian: {bill['created_at']}",
        "-" * 35
    ]

    for item in items:

        lines.append(
            f"{item['item_name']} x {item['quantity']} = "
            f"{money(item['subtotal'])}"
        )

    lines += [
        "-" * 35,
        f"TONG THANH TOAN: {money(bill['total'])}",
        "Cam on quy khach!"
    ]

    return "\n".join(lines)


# ==========================================
# 7. GIAO DIỆN WEBSITE
# ==========================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Be Vietnam Pro', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #fffaf5, #fff0e3);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #fff0df, #ffe2c4);
}

.hero {
    text-align: center;
    padding: 10px;
}

.hero h1 {
    color: #d94b08;
    font-weight: 800;
}

.marquee {
    overflow: hidden;
    white-space: nowrap;
    background: linear-gradient(90deg, #f04b00, #ff9d28, #f04b00);
    border: 2px solid #ffd36a;
    border-radius: 14px;
    padding: 12px 0;
    margin: 12px 0 18px;
}

.marquee span {
    display: inline-block;
    padding-left: 100%;
    color: white;
    font-weight: 800;
    font-size: 18px;
    animation: move 18s linear infinite;
}

@keyframes move {
    from {
        transform: translateX(0);
    }

    to {
        transform: translateX(-100%);
    }
}

.price {
    color: #f05a0a;
    font-size: 19px;
    font-weight: 800;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 700;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 8. PHẦN CHÀO MỪNG VÀ PHÁO BÔNG
# ==========================================

def welcome_section():

    st.markdown(f"""
    <div class="hero">
        <h1>🍟 {SHOP} 🍹</h1>
        <p>Ăn ngon mỗi ngày - Giá cả hợp lý</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.get("fireworks_seen", False):

        components.html("""
        <canvas id="fireworks"
        style="width:100%;height:140px"></canvas>

        <script>

        const canvas = document.getElementById("fireworks");
        const ctx = canvas.getContext("2d");

        canvas.width = canvas.clientWidth * 2;
        canvas.height = 280;

        let particles = [];
        let start = Date.now();

        const colors = [
            "#ff4d00",
            "#ffbf00",
            "#ff5ca8",
            "#20c5ff",
            "#ffffff"
        ];

        function burst() {

            let x = Math.random() * canvas.width;
            let y = Math.random() * 230;

            let color = colors[
                Math.floor(Math.random() * colors.length)
            ];

            for (let i = 0; i < 36; i++) {

                let angle = 2 * Math.PI * i / 36;
                let speed = 1 + Math.random() * 4;

                particles.push({
                    x: x,
                    y: y,
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    life: 1,
                    color: color
                });
            }
        }

        function animate() {

            ctx.clearRect(
                0, 0, canvas.width, canvas.height
            );

            if (
                Date.now() - start < 4000 &&
                Math.random() < 0.1
            ) {
                burst();
            }

            particles = particles.filter(
                p => p.life > 0
            );

            for (let p of particles) {

                p.x += p.vx;
                p.y += p.vy;
                p.vy += 0.02;
                p.life -= 0.016;

                ctx.globalAlpha = p.life;
                ctx.fillStyle = p.color;

                ctx.beginPath();
                ctx.arc(p.x, p.y, 3, 0, 7);
                ctx.fill();
            }

            ctx.globalAlpha = 1;

            if (
                Date.now() - start < 4500 ||
                particles.length > 0
            ) {
                requestAnimationFrame(animate);
            }
        }

        animate();

        </script>
        """, height=145)

        st.session_state.fireworks_seen = True

    st.markdown("""
    <div class="marquee">
        <span>
        🎉 CHÀO MỪNG ĐẾN VỚI QUÁN ĂN CỦA CHÚNG TÔI 🎉
        🍟 CHÚC QUÝ KHÁCH ĂN NGON MIỆNG 🍟
        ❤️ CẢM ƠN QUÝ KHÁCH ❤️
        </span>
    </div>
    """, unsafe_allow_html=True)

    if BANNER.is_file():
        st.image(
            str(BANNER),
            use_container_width=True
        )


# ==========================================
# 9. TRANG THỰC ĐƠN KHÁCH HÀNG
# ==========================================

def customer_menu():

    welcome_section()

    st.markdown("## 🍽️ DANH SÁCH MÓN ĂN")

    col1, col2 = st.columns([2, 1])

    search = col1.text_input(
        "Tìm món",
        placeholder="Nhập tên món..."
    )

    category = col2.selectbox(
        "Danh mục",
        ["Tất cả", "Đồ ăn", "Nước uống"]
    )

    items = [
        item for item in get_menu()
        if search.lower() in item["name"].lower()
        and (
            category == "Tất cả"
            or item["category"] == category
        )
    ]

    quantities = {}

    version = st.session_state.get("cart_version", 0)

    for i in range(0, len(items), 3):

        cols = st.columns(3)

        for col, item in zip(cols, items[i:i+3]):

            with col:

                st.image(
                    get_food_image(item),
                    use_container_width=True
                )

                st.markdown(f"**{item['name']}**")

                st.markdown(
                    f"<div class='price'>{money(item['price'])}</div>",
                    unsafe_allow_html=True
                )

                st.caption(
                    f"{item['category']} · Tồn kho: {item['stock']}"
                )

                quantities[item["id"]] = st.number_input(
                    "Số lượng",
                    min_value=0,
                    max_value=max(0, item["stock"]),
                    value=0,
                    step=1,
                    key=f"quantity_{item['id']}_{version}",
                    disabled=item["stock"] <= 0
                )

    # TÍNH GIỎ HÀNG

    selected = []
    total_quantity = 0
    total_money = 0

    for item in get_menu():

        quantity = int(quantities.get(item["id"], 0))

        if quantity > 0:

            subtotal = quantity * item["price"]

            selected.append(
                (item, quantity, subtotal)
            )

            total_quantity += quantity
            total_money += subtotal

    st.divider()

    st.markdown("## 🛒 GIỎ HÀNG")

    c1, c2, c3 = st.columns(3)

    c1.metric("Số loại món", len(selected))
    c2.metric("Tổng số lượng", total_quantity)
    c3.metric("Tổng tiền", money(total_money))

    for item, quantity, subtotal in selected:

        st.write(
            f"- {item['name']} × {quantity}: **{money(subtotal)}**"
        )

    if st.button(
        "🧾 TẠO HÓA ĐƠN",
        type="primary",
        use_container_width=True,
        disabled=not selected
    ):

        now = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        bill_id = (
            "HD-"
            + datetime.now().strftime("%Y%m%d-%H%M%S")
            + "-"
            + uuid.uuid4().hex[:4].upper()
        )

        total_cost = sum(
            quantity * item["cost"]
            for item, quantity, subtotal in selected
        )

        try:

            with db() as conn:

                # Kiểm tra tồn kho trước khi tạo hóa đơn

                for item, quantity, subtotal in selected:

                    row = conn.execute(
                        "SELECT stock FROM menu WHERE id=?",
                        (item["id"],)
                    ).fetchone()

                    if not row or row["stock"] < quantity:

                        raise ValueError(
                            f"{item['name']} không đủ tồn kho."
                        )

                conn.execute(
                    "INSERT INTO bills VALUES (?, ?, ?, ?, ?)",
                    (
                        bill_id,
                        now,
                        total_money,
                        total_cost,
                        total_quantity
                    )
                )

                for item, quantity, subtotal in selected:

                    conn.execute("""
                    INSERT INTO bill_items
                    (
                        bill_id,
                        menu_id,
                        item_name,
                        price,
                        unit_cost,
                        quantity,
                        subtotal,
                        cost_total
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        bill_id,
                        item["id"],
                        item["name"],
                        item["price"],
                        item["cost"],
                        quantity,
                        subtotal,
                        quantity * item["cost"]
                    ))

                    conn.execute(
                        "UPDATE menu SET stock=stock-? WHERE id=?",
                        (quantity, item["id"])
                    )

            st.session_state.last_bill = bill_id
            st.session_state.cart_version = version + 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))

    # HIỂN THỊ HÓA ĐƠN VỪA TẠO

    last_bill = st.session_state.get("last_bill")

    if last_bill:

        with db() as conn:

            row = conn.execute(
                "SELECT * FROM bills WHERE id=?",
                (last_bill,)
            ).fetchone()

        if row:

            bill = dict(row)
            bill_items = get_bill_items(last_bill)

            st.markdown("### 🧾 HÓA ĐƠN VỪA TẠO")

            st.write(
                f"Mã hóa đơn: `{last_bill}`"
            )

            st.write(
                f"Thời gian: {bill['created_at']}"
            )

            st.table([
                {
                    "Món": x["item_name"],
                    "Đơn giá": money(x["price"]),
                    "Số lượng": x["quantity"],
                    "Thành tiền": money(x["subtotal"])
                }
                for x in bill_items
            ])

            st.subheader(
                f"Tổng thanh toán: {money(bill['total'])}"
            )

            st.download_button(
                "⬇️ TẢI HÓA ĐƠN",
                make_receipt(bill, bill_items),
                file_name=f"{last_bill}.txt"
            )


# ==========================================
# 10. LỊCH SỬ HÓA ĐƠN KHÁCH HÀNG
# ==========================================

def customer_history():

    st.title("🧾 LỊCH SỬ HÓA ĐƠN")

    with db() as conn:

        rows = conn.execute(
            "SELECT * FROM bills ORDER BY created_at DESC"
        ).fetchall()

    if not rows:

        st.info("Chưa có hóa đơn nào.")
        return

    for row in rows:

        bill = dict(row)

        with st.expander(
            f"{bill['id']} · {bill['created_at']} · {money(bill['total'])}"
        ):

            items = get_bill_items(bill["id"])

            st.table([
                {
                    "Món": x["item_name"],
                    "Số lượng": x["quantity"],
                    "Thành tiền": money(x["subtotal"])
                }
                for x in items
            ])

            st.download_button(
                "Tải hóa đơn",
                make_receipt(bill, items),
                file_name=f"{bill['id']}.txt",
                key=f"history_{bill['id']}"
            )


# ==========================================
# 11. ĐĂNG NHẬP ADMIN
# ==========================================

def admin_login():

    st.title("🔐 ĐĂNG NHẬP ADMIN")

    password = get_admin_password()

    if not password:

        st.error(
            "Bạn chưa thiết lập mật khẩu Admin."
        )

        st.code(
            'ADMIN_PASSWORD = "MatKhauRiengCuaBan"',
            language="toml"
        )

        st.info(
            "Hãy tạo file .streamlit/secrets.toml "
            "và đặt mật khẩu tại đó."
        )

        return

    with st.form("admin_login_form"):

        entered_password = st.text_input(
            "Nhập mật khẩu Admin",
            type="password"
        )

        login = st.form_submit_button(
            "ĐĂNG NHẬP",
            type="primary",
            use_container_width=True
        )

    if login:

        if hmac.compare_digest(
            entered_password,
            password
        ):

            st.session_state.admin_logged_in = True
            st.rerun()

        else:

            st.error("Mật khẩu không chính xác!")


# ==========================================
# 12. DASHBOARD DOANH THU ADMIN
# ==========================================

def admin_dashboard():

    st.title("📊 TỔNG QUAN KINH DOANH")

    col1, col2 = st.columns(2)

    start_date = col1.date_input(
        "Từ ngày",
        date.today() - timedelta(days=29),
        key="dashboard_start"
    )

    end_date = col2.date_input(
        "Đến ngày",
        date.today(),
        key="dashboard_end"
    )

    if start_date > end_date:

        st.error("Khoảng ngày không hợp lệ.")
        return

    start = datetime.combine(
        start_date,
        datetime.min.time()
    ).strftime("%Y-%m-%d %H:%M:%S")

    end = datetime.combine(
        end_date + timedelta(days=1),
        datetime.min.time()
    ).strftime("%Y-%m-%d %H:%M:%S")

    with db() as conn:

        stats = conn.execute("""
        SELECT
            COUNT(*) AS bills,
            COALESCE(SUM(total), 0) AS revenue,
            COALESCE(SUM(total_cost), 0) AS cost,
            COALESCE(SUM(total_qty), 0) AS quantity
        FROM bills
        WHERE created_at >= ? AND created_at < ?
        """, (start, end)).fetchone()

        expenses = conn.execute("""
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE expense_date >= ? AND expense_date <= ?
        """, (
            start_date.isoformat(),
            end_date.isoformat()
        )).fetchone()[0]

        daily = conn.execute("""
        SELECT
            substr(created_at, 1, 10) AS day,
            SUM(total) AS revenue
        FROM bills
        WHERE created_at >= ? AND created_at < ?
        GROUP BY day
        ORDER BY day
        """, (start, end)).fetchall()

    gross_profit = stats["revenue"] - stats["cost"]

    net_profit = gross_profit - expenses

    # THỐNG KÊ

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "💰 DOANH THU",
        money(stats["revenue"])
    )

    c2.metric(
        "🧾 SỐ HÓA ĐƠN",
        stats["bills"]
    )

    c3.metric(
        "🍱 MÓN ĐÃ BÁN",
        stats["quantity"]
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "📦 GIÁ VỐN",
        money(stats["cost"])
    )

    c2.metric(
        "📈 LỢI NHUẬN GỘP",
        money(gross_profit)
    )

    c3.metric(
        "💸 CHI PHÍ",
        money(expenses)
    )

    st.divider()

    st.subheader("🏦 LỢI NHUẬN SAU CHI PHÍ")

    st.header(money(net_profit))

    if net_profit < 0:

        st.warning("Kỳ này đang bị âm lợi nhuận.")

    elif net_profit > 0:

        st.success("Kỳ này đang có lợi nhuận.")

    if daily:

        st.subheader("📈 DOANH THU THEO NGÀY")

        st.line_chart([
            {
                "Ngày": row["day"],
                "Doanh thu": row["revenue"]
            }
            for row in daily
        ], x="Ngày", y="Doanh thu")

    st.caption(
        "Lợi nhuận gộp = Doanh thu - Giá vốn hàng bán. "
        "Lợi nhuận sau chi phí = Lợi nhuận gộp - Chi phí vận hành."
    )


# ==========================================
# 13. QUẢN LÝ MÓN ĂN ADMIN
# ==========================================

def admin_products():

    st.title("🍽️ QUẢN LÝ MÓN ĂN")

    st.info(
        "Bạn có thể thay đổi giá bán, giá vốn, tồn kho "
        "và trạng thái hiển thị của món."
    )

    for item in get_menu(False):

        with st.expander(item["name"]):

            with st.form(f"edit_{item['id']}"):

                name = st.text_input(
                    "Tên món",
                    item["name"]
                )

                price = st.number_input(
                    "Giá bán",
                    min_value=0,
                    step=1000,
                    value=int(item["price"])
                )

                cost = st.number_input(
                    "Giá vốn mỗi phần",
                    min_value=0,
                    step=500,
                    value=int(item["cost"])
                )

                stock = st.number_input(
                    "Tồn kho",
                    min_value=0,
                    value=int(item["stock"])
                )

                category = st.selectbox(
                    "Danh mục",
                    ["Đồ ăn", "Nước uống"],
                    index=(
                        0 if item["category"] == "Đồ ăn"
                        else 1
                    )
                )

                active = st.checkbox(
                    "Hiển thị cho khách",
                    bool(item["active"])
                )

                save = st.form_submit_button("LƯU THAY ĐỔI")

            if save:

                if not name.strip():

                    st.error("Tên món không được để trống.")

                else:

                    with db() as conn:

                        conn.execute("""
                        UPDATE menu
                        SET name=?, price=?, cost=?,
                            stock=?, category=?, active=?
                        WHERE id=?
                        """, (
                            name.strip(),
                            price,
                            cost,
                            stock,
                            category,
                            int(active),
                            item["id"]
                        ))

                    st.success("Đã cập nhật món ăn.")
                    st.rerun()

    # THÊM MÓN MỚI

    st.divider()

    st.subheader("➕ THÊM MÓN MỚI")

    with st.form("add_new_product", clear_on_submit=True):

        product_id = st.text_input(
            "Mã món, ví dụ M010"
        ).strip().upper()

        name = st.text_input("Tên món")

        col1, col2 = st.columns(2)

        price = col1.number_input(
            "Giá bán",
            min_value=0,
            step=1000,
            value=20000
        )

        cost = col2.number_input(
            "Giá vốn",
            min_value=0,
            step=500,
            value=8000
        )

        category = st.selectbox(
            "Danh mục",
            ["Đồ ăn", "Nước uống"]
        )

        stock = st.number_input(
            "Tồn kho ban đầu",
            min_value=0,
            value=50
        )

        image = st.text_input(
            "Tên file ảnh, ví dụ mon_moi.jpg"
        )

        add = st.form_submit_button(
            "THÊM MÓN",
            type="primary"
        )

    if add:

        if not product_id or not name.strip():

            st.error("Bạn cần nhập mã và tên món.")

        else:

            try:

                with db() as conn:

                    conn.execute("""
                    INSERT INTO menu
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                    """, (
                        product_id,
                        name.strip(),
                        price,
                        cost,
                        category,
                        image.strip(),
                        stock
                    ))

                st.success("Đã thêm món mới.")
                st.rerun()

            except sqlite3.IntegrityError:

                st.error("Mã món đã tồn tại.")


# ==========================================
# 14. QUẢN LÝ CHI PHÍ ADMIN
# ==========================================

def admin_expenses():

    st.title("💸 QUẢN LÝ CHI PHÍ")

    with st.form("add_expense", clear_on_submit=True):

        expense_date = st.date_input(
            "Ngày chi",
            date.today()
        )

        category = st.selectbox(
            "Loại chi phí",
            [
                "Nguyên liệu",
                "Thuê mặt bằng",
                "Điện nước",
                "Lương nhân viên",
                "Bao bì / dụng cụ",
                "Marketing",
                "Khác"
            ]
        )

        description = st.text_input(
            "Nội dung chi phí"
        )

        amount = st.number_input(
            "Số tiền",
            min_value=0,
            step=1000
        )

        add = st.form_submit_button(
            "LƯU CHI PHÍ",
            type="primary"
        )

    if add:

        if not description.strip() or amount <= 0:

            st.error("Vui lòng nhập nội dung và số tiền hợp lệ.")

        else:

            with db() as conn:

                conn.execute("""
                INSERT INTO expenses
                (
                    expense_date,
                    category,
                    description,
                    amount,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """, (
                    expense_date.isoformat(),
                    category,
                    description.strip(),
                    amount,
                    datetime.now().isoformat(
                        sep=" ",
                        timespec="seconds"
                    )
                ))

            st.success("Đã lưu chi phí.")
            st.rerun()

    st.divider()

    st.subheader("📋 DANH SÁCH CHI PHÍ")

    start = st.date_input(
        "Từ ngày",
        date.today() - timedelta(days=30),
        key="expense_start"
    )

    end = st.date_input(
        "Đến ngày",
        date.today(),
        key="expense_end"
    )

    if start > end:

        st.error("Khoảng ngày không hợp lệ.")
        return

    with db() as conn:

        rows = conn.execute("""
        SELECT *
        FROM expenses
        WHERE expense_date >= ?
        AND expense_date <= ?
        ORDER BY expense_date DESC, id DESC
        """, (
            start.isoformat(),
            end.isoformat()
        )).fetchall()

    total_expense = sum(
        row["amount"] for row in rows
    )

    st.metric(
        "TỔNG CHI PHÍ",
        money(total_expense)
    )

    for row in rows:

        col1, col2, col3, col4 = st.columns(
            [1.2, 1.5, 3, 1.5]
        )

        col1.write(row["expense_date"])
        col2.write(row["category"])
        col3.write(row["description"])
        col4.write(money(row["amount"]))

        if col4.button(
            "Xóa",
            key=f"delete_expense_{row['id']}"
        ):

            with db() as conn:

                conn.execute(
                    "DELETE FROM expenses WHERE id=?",
                    (row["id"],)
                )

            st.rerun()


# ==========================================
# 15. BÁO CÁO KINH DOANH ADMIN
# ==========================================

def admin_reports():

    st.title("📦 BÁO CÁO KINH DOANH")

    with db() as conn:

        best_sellers = conn.execute("""
        SELECT
            item_name,
            SUM(quantity) AS quantity,
            SUM(subtotal) AS revenue,
            SUM(cost_total) AS cost
        FROM bill_items
        GROUP BY item_name
        ORDER BY quantity DESC
        """).fetchall()

    st.subheader("🏆 MÓN BÁN CHẠY")

    if best_sellers:

        st.dataframe([
            {
                "Món": row["item_name"],
                "Số lượng bán": row["quantity"],
                "Doanh thu": money(row["revenue"]),
                "Giá vốn": money(row["cost"]),
                "Lãi gộp": money(
                    row["revenue"] - row["cost"]
                )
            }
            for row in best_sellers
        ], use_container_width=True, hide_index=True)

    else:

        st.info("Chưa có dữ liệu bán hàng.")

    st.divider()

    st.subheader("⚠️ KIỂM TRA TỒN KHO")

    stock_items = get_menu(False)

    low_stock = [
        item["name"]
        for item in stock_items
        if item["active"] and item["stock"] <= 10
    ]

    if low_stock:

        st.warning(
            "Các món sắp hết hàng: "
            + ", ".join(low_stock)
        )

    else:

        st.success("Tồn kho hiện tại ổn định.")

    st.dataframe([
        {
            "Mã món": item["id"],
            "Tên món": item["name"],
            "Giá bán": money(item["price"]),
            "Giá vốn": money(item["cost"]),
            "Tồn kho": item["stock"],
            "Trạng thái": (
                "Đang bán" if item["active"] else "Đang ẩn"
            )
        }
        for item in stock_items
    ], use_container_width=True, hide_index=True)


# ==========================================
# 16. QUẢN LÝ HÓA ĐƠN ADMIN
# ==========================================

def admin_bills():

    st.title("🧾 QUẢN LÝ HÓA ĐƠN")

    start = st.date_input(
        "Từ ngày",
        date.today() - timedelta(days=30),
        key="admin_bill_start"
    )

    end = st.date_input(
        "Đến ngày",
        date.today(),
        key="admin_bill_end"
    )

    if start > end:

        st.error("Khoảng ngày không hợp lệ.")
        return

    start_text = datetime.combine(
        start,
        datetime.min.time()
    ).strftime("%Y-%m-%d %H:%M:%S")

    end_text = datetime.combine(
        end + timedelta(days=1),
        datetime.min.time()
    ).strftime("%Y-%m-%d %H:%M:%S")

    with db() as conn:

        rows = conn.execute("""
        SELECT *
        FROM bills
        WHERE created_at >= ?
        AND created_at < ?
        ORDER BY created_at DESC
        """, (
            start_text,
            end_text
        )).fetchall()

    if not rows:

        st.info("Không có hóa đơn trong khoảng thời gian này.")
        return

    for row in rows:

        bill = dict(row)

        with st.expander(
            f"{bill['id']} · {bill['created_at']} · {money(bill['total'])}"
        ):

            items = get_bill_items(bill["id"])

            st.table([
                {
                    "Món": item["item_name"],
                    "Số lượng": item["quantity"],
                    "Giá bán": money(item["price"]),
                    "Giá vốn": money(item["unit_cost"]),
                    "Thành tiền": money(item["subtotal"])
                }
                for item in items
            ])

            gross = bill["total"] - bill["total_cost"]

            st.write(
                f"Doanh thu: {money(bill['total'])}"
            )

            st.write(
                f"Giá vốn: {money(bill['total_cost'])}"
            )

            st.write(
                f"Lợi nhuận gộp: {money(gross)}"
            )

            st.download_button(
                "TẢI HÓA ĐƠN",
                make_receipt(bill, items),
                file_name=f"{bill['id']}.txt",
                key=f"admin_download_{bill['id']}"
            )


# ==========================================
# 17. KHỞI TẠO SESSION
# ==========================================

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

if "fireworks_seen" not in st.session_state:
    st.session_state.fireworks_seen = False

if "cart_version" not in st.session_state:
    st.session_state.cart_version = 0


# ==========================================
# 18. MENU ĐIỀU HƯỚNG
# ==========================================

with st.sidebar:

    st.markdown(
        f"<h2 style='text-align:center;color:#d94b08'>🍿 {SHOP}</h2>",
        unsafe_allow_html=True
    )

    page = st.radio(
        "MENU WEBSITE",
        [
            "🛒 Thực đơn",
            "🧾 Lịch sử hóa đơn",
            "🔐 Admin"
        ]
    )

    if st.session_state.admin_logged_in:

        st.success("Admin đã đăng nhập")

        if st.button(
            "ĐĂNG XUẤT ADMIN",
            use_container_width=True
        ):

            st.session_state.admin_logged_in = False
            st.rerun()

    st.caption("Khu vực quản trị cần mật khẩu.")


# ==========================================
# 19. HIỂN THỊ CÁC TRANG
# ==========================================

if page == "🛒 Thực đơn":

    customer_menu()

elif page == "🧾 Lịch sử hóa đơn":

    customer_history()

elif page == "🔐 Admin":

    if not st.session_state.admin_logged_in:

        admin_login()

    else:

        st.markdown("## 🔐 KHU VỰC QUẢN TRỊ")

        tab = st.selectbox(
            "CHỌN CHỨC NĂNG ADMIN",
            [
                "📊 Tổng quan kinh doanh",
                "🍽️ Quản lý món ăn",
                "💸 Quản lý chi phí",
                "📦 Báo cáo kinh doanh",
                "🧾 Quản lý hóa đơn"
            ]
        )

        if tab == "📊 Tổng quan kinh doanh":

            admin_dashboard()

        elif tab == "🍽️ Quản lý món ăn":

            admin_products()

        elif tab == "💸 Quản lý chi phí":

            admin_expenses()

        elif tab == "📦 Báo cáo kinh doanh":

            admin_reports()

        elif tab == "🧾 Quản lý hóa đơn":

            admin_bills()


# ==========================================
# 20. FOOTER
# ==========================================

st.markdown("---")

st.caption(
    f"© {date.today().year} {SHOP} · Powered by Streamlit"
)
