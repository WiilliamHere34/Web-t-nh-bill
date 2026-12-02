import streamlit as st
import json
import uuid
from pathlib import Path
from datetime import datetime

# =====================================================
# PHẦN 1: CẤU HÌNH WEBSITE
# =====================================================

st.set_page_config(
    page_title="Ăn Vặt Nhà Mình",
    page_icon="🍟",
    layout="wide"
)

BASE_DIR = Path(__file__).parent
IMAGE_DIR = BASE_DIR / "assets" / "images"
HISTORY_FILE = BASE_DIR / "bill_history.json"

IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# =====================================================
# PHẦN 2: THÔNG TIN NHÀ HÀNG
# =====================================================

RESTAURANT_NAME = "ĂN VẶT NHÀ MÌNH"
RESTAURANT_ADDRESS = "123 Đường Ăn Vặt, TP.HCM"
RESTAURANT_PHONE = "0900 123 456"

# =====================================================
# PHẦN 3: DANH SÁCH MÓN ĂN
# =====================================================

MENU = [
    {
        "id": "M001",
        "name": "Bánh tráng trộn",
        "category": "Đồ ăn",
        "price": 25000,
        "image": "banh_trang_tron.jpg",
        "image_url": "https://cdn-media.sforum.vn/storage/app/media/wp-content/uploads/2023/10/cach-lam-banh-trang-tron-thumb.jpg"
    },
    {
        "id": "M002",
        "name": "Tokbokki",
        "category": "Đồ ăn",
        "price": 35000,
        "image": "tokbokki.jpg",
        "image_url": "https://images.unsplash.com/photo-1635363638580-c2809d049eee?w=700"
    },
    {
        "id": "M003",
        "name": "Khoai tây chiên",
        "category": "Đồ ăn",
        "price": 30000,
        "image": "khoai_tay_chien.jpg",
        "image_url": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=700"
    },
    {
        "id": "M004",
        "name": "Gà viên chiên",
        "category": "Đồ ăn",
        "price": 35000,
        "image": "ga_vien_chien.jpg",
        "image_url": "https://images.unsplash.com/photo-1562967914-608f82629710?w=700"
    },
    {
        "id": "M005",
        "name": "Xúc xích chiên",
        "category": "Đồ ăn",
        "price": 20000,
        "image": "xuc_xich_chien.jpg",
        "image_url": "https://images.unsplash.com/photo-1558030006-450675393462?w=700"
    },
    {
        "id": "M006",
        "name": "Mì trộn",
        "category": "Đồ ăn",
        "price": 40000,
        "image": "mi_tron.jpg",
        "image_url": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=700"
    },
    {
        "id": "M007",
        "name": "Trà đào",
        "category": "Nước uống",
        "price": 25000,
        "image": "tra_dao.jpg",
        "image_url": "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=700"
    },
    {
        "id": "M008",
        "name": "Trà sữa trân châu",
        "category": "Nước uống",
        "price": 30000,
        "image": "tra_sua.jpg",
        "image_url": "https://images.unsplash.com/photo-1558857563-b371033873b8?w=700"
    },
    {
        "id": "M009",
        "name": "Nước suối",
        "category": "Nước uống",
        "price": 10000,
        "image": "nuoc_suoi.jpg",
        "image_url": "https://images.unsplash.com/photo-1523362628745-0c100150b504?w=700"
    }
]

# =====================================================
# PHẦN 4: HÀM HỖ TRỢ
# =====================================================

def format_money(amount):
    return f"{amount:,.0f} đ".replace(",", ".")


def get_image(item):
    local_image = IMAGE_DIR / item["image"]

    if local_image.exists():
        return str(local_image)

    return item["image_url"]


def load_history():
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []

    return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=4)


# =====================================================
# PHẦN 5: KHỞI TẠO DỮ LIỆU
# =====================================================

if "history" not in st.session_state:
    st.session_state.history = load_history()

if "current_bill" not in st.session_state:
    st.session_state.current_bill = None


# =====================================================
# PHẦN 6: THIẾT KẾ GIAO DIỆN
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #fffaf5;
}

[data-testid="stSidebar"] {
    background-color: #fff0e5;
}

.main-title {
    background: linear-gradient(120deg, #ff6b35, #ffad60);
    padding: 30px;
    border-radius: 18px;
    color: white;
    text-align: center;
    margin-bottom: 25px;
}

.main-title h1 {
    font-size: 36px;
    font-weight: bold;
}

.price {
    color: #e85d04;
    font-size: 20px;
    font-weight: bold;
}

.bill {
    background-color: white;
    border: 2px dashed #ff914d;
    border-radius: 15px;
    padding: 25px;
}

</style>
""", unsafe_allow_html=True)

/* BĂNG RÔN CHẠY NGANG */

.marquee-container {
    width: 100%;
    overflow: hidden;
    white-space: nowrap;
    background: linear-gradient(90deg, #ff4500, #ff9f43, #ff4500);
    border-radius: 12px;
    padding: 13px 0;
    margin: 15px 0;
    box-shadow: 0 4px 15px rgba(255,100,0,0.3);
}

.marquee-text {
    display: inline-block;
    padding-left: 100%;
    color: white;
    font-size: 20px;
    font-weight: bold;
    animation: marquee 12s linear infinite;
}

@keyframes marquee {
    from {
        transform: translateX(0);
    }
    to {
        transform: translateX(-100%);
    }
}

# =====================================================
# PHẦN 7: MENU ĐIỀU HƯỚNG
# =====================================================

st.sidebar.title("🍟 QUẢN LÝ QUÁN ĂN")

page = st.sidebar.radio(
    "Chọn chức năng",
    [
        "🛒 Thực đơn",
        "🧾 Lịch sử hóa đơn"
    ]
)


# =====================================================
# PHẦN 8: TRANG THỰC ĐƠN
# =====================================================

if page == "🛒 Thực đơn":

    
# BĂNG RÔN CHÀO MỪNG
st.markdown("""
<div class="marquee-container">
    <div class="marquee-text">
        🎉 CHÀO MỪNG ĐẾN VỚI QUÁN ĂN CỦA CHÚNG TÔI 🎉
        &nbsp;&nbsp;&nbsp;
        🍟 CHÚC QUÝ KHÁCH ĂN NGON MIỆNG 🍟
        &nbsp;&nbsp;&nbsp;
        ❤️ CẢM ƠN QUÝ KHÁCH ĐÃ GHÉ THĂM ❤️
    </div>
</div>
""", unsafe_allow_html=True)

# HÌNH ẢNH BANNER
banner_path = IMAGE_DIR / "banner_chao_mung_quan_an.png"

if banner_path.exists():
    st.image(
        str(banner_path),
        use_container_width=True
    )
else:
    st.warning("Bạn chưa thêm hình ảnh banner vào thư mục assets/images.")

    st.subheader("🍽️ DANH SÁCH MÓN ĂN")

    search = st.text_input(
        "🔎 Tìm kiếm món ăn",
        placeholder="Nhập tên món..."
    )

    category = st.selectbox(
        "Danh mục món ăn",
        ["Tất cả", "Đồ ăn", "Nước uống"]
    )

    filtered_menu = [
        item for item in MENU
        if search.lower() in item["name"].lower()
        and (
            category == "Tất cả"
            or item["category"] == category
        )
    ]

    # -------------------------------------------------
    # HIỂN THỊ MENU 3 CỘT
    # -------------------------------------------------

    for i in range(0, len(filtered_menu), 3):

        cols = st.columns(3)

        for col, item in zip(cols, filtered_menu[i:i+3]):

            with col:

                st.image(
                    get_image(item),
                    use_container_width=True
                )

                st.markdown(f"### {item['name']}")

                st.markdown(
                    f"<div class='price'>{format_money(item['price'])}</div>",
                    unsafe_allow_html=True
                )

                st.caption(item["category"])

                st.number_input(
                    "Số lượng",
                    min_value=0,
                    max_value=99,
                    step=1,
                    value=0,
                    key=f"qty_{item['id']}"
                )

    # =================================================
    # PHẦN 9: TÍNH TỔNG TIỀN
    # =================================================

    st.divider()

    st.subheader("🛒 GIỎ HÀNG")

    cart = []
    total = 0
    total_quantity = 0

    for item in MENU:

        quantity = st.session_state.get(
            f"qty_{item['id']}", 0
        )

        if quantity > 0:

            subtotal = quantity * item["price"]

            cart.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "subtotal": subtotal
            })

            total += subtotal
            total_quantity += quantity

    col1, col2, col3 = st.columns(3)

    col1.metric("Số loại món", len(cart))
    col2.metric("Tổng số lượng", total_quantity)
    col3.metric("Tổng tiền", format_money(total))

    # =================================================
    # PHẦN 10: NÚT TẠO BILL
    # =================================================

    btn_col1, btn_col2 = st.columns(2)

    with btn_col1:
        create_bill = st.button(
            "🧾 TẠO HÓA ĐƠN",
            type="primary",
            use_container_width=True
        )

    with btn_col2:
        clear_cart = st.button(
            "🗑️ XÓA GIỎ HÀNG",
            use_container_width=True
        )

    if clear_cart:

        for item in MENU:
            st.session_state[f"qty_{item['id']}"] = 0

        st.session_state.current_bill = None
        st.rerun()

    if create_bill:

        if len(cart) == 0:

            st.warning("Vui lòng chọn ít nhất một món ăn!")

        else:

            now = datetime.now()

            bill = {
                "bill_id": (
                    "HD"
                    + now.strftime("%Y%m%d%H%M%S")
                    + "-"
                    + uuid.uuid4().hex[:4].upper()
                ),
                "restaurant": RESTAURANT_NAME,
                "date": now.strftime("%d/%m/%Y"),
                "time": now.strftime("%H:%M:%S"),
                "items": cart,
                "total": total
            }

            st.session_state.current_bill = bill

            # Lưu vào lịch sử
            st.session_state.history.insert(0, bill)

            save_history(st.session_state.history)

    # =================================================
    # PHẦN 11: HIỂN THỊ HÓA ĐƠN
    # =================================================

    if st.session_state.current_bill:

        bill = st.session_state.current_bill

        st.divider()

        st.subheader("✅ HÓA ĐƠN THANH TOÁN")

        st.markdown(
            "<div class='bill'>",
            unsafe_allow_html=True
        )

        st.markdown(
            f"## {bill['restaurant']}"
        )

        st.write(f"Địa chỉ: {RESTAURANT_ADDRESS}")
        st.write(f"Điện thoại: {RESTAURANT_PHONE}")

        st.divider()

        st.write(f"Mã hóa đơn: {bill['bill_id']}")
        st.write(f"Ngày: {bill['date']}")
        st.write(f"Giờ: {bill['time']}")

        st.divider()

        st.markdown("### Chi tiết đơn hàng")

        for item in bill["items"]:

            st.write(
                f"**{item['name']}**"
            )

            st.write(
                f"{format_money(item['price'])} "
                f"x {item['quantity']} "
                f"= **{format_money(item['subtotal'])}**"
            )

        st.divider()

        st.markdown(
            f"### TỔNG THANH TOÁN: "
            f"<span style='color:#e85d04'>"
            f"{format_money(bill['total'])}"
            f"</span>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<center><b>Cảm ơn quý khách! ❤️</b></center>",
            unsafe_allow_html=True
        )

        st.markdown("</div>", unsafe_allow_html=True)

        # Tải hóa đơn
        receipt = (
            f"{bill['restaurant']}\n"
            f"Địa chỉ: {RESTAURANT_ADDRESS}\n"
            f"Mã hóa đơn: {bill['bill_id']}\n"
            f"Ngày: {bill['date']}\n"
            f"Giờ: {bill['time']}\n\n"
        )

        for item in bill["items"]:

            receipt += (
                f"{item['name']} x {item['quantity']} "
                f"= {format_money(item['subtotal'])}\n"
            )

        receipt += (
            f"\nTỔNG TIỀN: {format_money(bill['total'])}"
        )

        st.download_button(
            "⬇️ TẢI HÓA ĐƠN",
            data=receipt,
            file_name=f"{bill['bill_id']}.txt",
            mime="text/plain"
        )

# =====================================================
# HIỆU ỨNG PHÁO BÔNG KHI MỞ WEBSITE
# =====================================================

if "fireworks_shown" not in st.session_state:
    st.session_state.fireworks_shown = False

if not st.session_state.fireworks_shown:

    components.html("""
    <div style="width:100%; height:180px; overflow:hidden;">
        <canvas id="fireworks"
            style="width:100%; height:180px;
            background:transparent;">
        </canvas>
    </div>

    <script>
    const canvas = document.getElementById("fireworks");
    const ctx = canvas.getContext("2d");

    canvas.width = canvas.clientWidth * 2;
    canvas.height = 360;

    let particles = [];
    let start = Date.now();

    function createFirework() {
        const x = Math.random() * canvas.width;
        const y = Math.random() * 220 + 30;
        const colors = [
            "#ff4500", "#ffd700",
            "#ff69b4", "#00e5ff",
            "#ffffff"
        ];

        const color = colors[
            Math.floor(Math.random() * colors.length)
        ];

        for (let i = 0; i < 45; i++) {
            const angle = Math.PI * 2 * i / 45;
            const speed = Math.random() * 4 + 1;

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
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        if (Date.now() - start < 4500) {
            if (Math.random() < 0.07) {
                createFirework();
            }
        }

        particles.forEach((p, index) => {
            p.x += p.vx;
            p.y += p.vy;
            p.vy += 0.025;
            p.life -= 0.012;

            ctx.globalAlpha = Math.max(0, p.life);
            ctx.fillStyle = p.color;
            ctx.beginPath();
            ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
            ctx.fill();

            if (p.life <= 0) {
                particles.splice(index, 1);
            }
        });

        ctx.globalAlpha = 1;

        if (Date.now() - start < 5200 ||
            particles.length > 0) {
            requestAnimationFrame(animate);
        } else {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    }

    animate();
    </script>
    """, height=185)

    st.session_state.fireworks_shown = True

# =====================================================
# PHẦN 12: LỊCH SỬ HÓA ĐƠN
# =====================================================

elif page == "🧾 Lịch sử hóa đơn":

    st.title("🧾 LỊCH SỬ HÓA ĐƠN")

    history = st.session_state.history

    if len(history) == 0:

        st.info("Chưa có hóa đơn nào!")

    else:

        revenue = sum(
            bill["total"] for bill in history
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Tổng số hóa đơn",
            len(history)
        )

        col2.metric(
            "Tổng doanh thu",
            format_money(revenue)
        )

        st.divider()

        for bill in history:

            with st.expander(
                f"{bill['bill_id']} | "
                f"{bill['date']} {bill['time']} | "
                f"{format_money(bill['total'])}"
            ):

                st.write(
                    f"Nhà hàng: {bill['restaurant']}"
                )

                st.write(f"Ngày: {bill['date']}")
                st.write(f"Giờ: {bill['time']}")

                st.write("Chi tiết món ăn:")

                for item in bill["items"]:

                    st.write(
                        f"- {item['name']} "
                        f"x {item['quantity']} "
                        f"= {format_money(item['subtotal'])}"
                    )

                st.markdown(
                    f"**Tổng tiền: {format_money(bill['total'])}**"
                )

        st.divider()

        # Xuất dữ liệu lịch sử
        history_data = json.dumps(
            history,
            ensure_ascii=False,
            indent=4
        )

        st.download_button(
            "⬇️ TẢI LỊCH SỬ HÓA ĐƠN",
            data=history_data,
            file_name="bill_history.json",
            mime="application/json"
        )

        if st.button("⚠️ XÓA TOÀN BỘ LỊCH SỬ"):

            st.session_state.confirm_delete = True

        if st.session_state.get("confirm_delete", False):

            st.warning(
                "Bạn có chắc chắn muốn xóa lịch sử?"
            )

            if st.button("Xác nhận xóa"):

                st.session_state.history = []
                st.session_state.current_bill = None

                save_history([])

                st.session_state.confirm_delete = False

                st.rerun()


# =====================================================
# PHẦN 13: CHÂN TRANG
# =====================================================

st.sidebar.divider()

st.sidebar.caption(
    "© 2026 Ăn Vặt Nhà Mình"
)

st.sidebar.caption(
    "Website quản lý và tính tiền"
)
