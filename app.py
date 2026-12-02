            subtotal = 0
            for item in cart_items:
                qty = st.session_state.cart[item["id"]]
                line_total = qty * item["price"]
                subtotal += line_total
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.write(f"**{item['name']}**")
                    st.caption(f"{qty} × {money(item['price'])}")
                with c2:
                    st.markdown(f"**{money(line_total)}**")
            st.divider()
            st.markdown(f"### Tổng cộng: :orange[{money(subtotal)}]")
            if st.button("🗑️ Xóa giỏ hàng", use_container_width=True):
                st.session_state.cart = {}
                st.rerun()

            if st.button("🧾 TẠO BILL / THANH TOÁN", type="primary", use_container_width=True):
                now = datetime.now()
                bill_id = f"MM{now.strftime('%Y%m%d%H%M%S')}"
                lines = []
                for item in cart_items:
                    qty = st.session_state.cart[item["id"]]
                    lines.append({
                        "name": item["name"], "qty": qty,
                        "price": item["price"], "amount": qty * item["price"]
                    })
                bill = {
                    "id": bill_id,
                    "datetime": now.strftime("%d/%m/%Y %H:%M:%S"),
                    "items": lines,
                    "total": subtotal
                }
                st.session_state.history.insert(0, bill)
                st.session_state.last_bill = bill
                st.session_state.cart = {}
                st.rerun()

    # Bill mới nhất hiển thị dưới trang bán hàng
    if st.session_state.last_bill:
        bill = st.session_state.last_bill
        st.divider()
        st.subheader("✅ Hóa đơn vừa tạo")
        st.markdown('<div class="bill">', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="bill-title">
          <h2>{SHOP_NAME}</h2>
          <div>{SHOP_TAGLINE}</div>
          <p><b>HÓA ĐƠN THANH TOÁN</b></p>
          <div class="bill-muted">Mã bill: {bill['id']}<br>Ngày giờ: {bill['datetime']}</div>
        </div>
        """, unsafe_allow_html=True)
        bill_df = pd.DataFrame([
            {"Món ăn": x["name"], "Số lượng": x["qty"],
             "Đơn giá": money(x["price"]), "Thành tiền": money(x["amount"])}
            for x in bill["items"]
        ])
        st.dataframe(bill_df, hide_index=True, use_container_width=True)
        total_qty = sum(x["qty"] for x in bill["items"])
        st.markdown(f"""
        <div class="total-line"><span>Tổng số lượng: {total_qty}</span>
        <span style="color:#e96e38">{money(bill['total'])}</span></div>
        <p style="text-align:center;margin-top:18px">Cảm ơn quý khách và hẹn gặp lại! ❤️</p>
        """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ---------- LỊCH SỬ ----------
elif page == "🧾 Lịch sử hóa đơn":
    st.markdown(f"""
    <div class="hero"><h1>🧾 Lịch sử hóa đơn</h1>
    <p>Danh sách các hóa đơn đã tạo trong phiên chạy ứng dụng.</p></div>
    """, unsafe_allow_html=True)
    history = st.session_state.history
    if not history:
        st.info("Chưa có hóa đơn nào. Hãy tạo bill ở trang Bán hàng.")
    else:
        summary = pd.DataFrame([
            {"Mã bill": b["id"], "Ngày giờ": b["datetime"],
             "Số loại món": len(b["items"]),
             "Tổng số lượng": sum(x["qty"] for x in b["items"]),
             "Tổng tiền": money(b["total"])}
            for b in history
        ])
        st.dataframe(summary, hide_index=True, use_container_width=True)
        st.divider()
        selected_id = st.selectbox("Chọn mã hóa đơn để xem chi tiết", [b["id"] for b in history])
        selected_bill = next(b for b in history if b["id"] == selected_id)
        st.markdown(f"### Chi tiết bill {selected_bill['id']}")
        detail = pd.DataFrame([
            {"Món ăn": x["name"], "Số lượng": x["qty"],
             "Đơn giá": money(x["price"]), "Thành tiền": money(x["amount"])}
            for x in selected_bill["items"]
        ])
        st.dataframe(detail, hide_index=True, use_container_width=True)
        st.markdown(f"**Thời gian:** {selected_bill['datetime']}  \n**Tổng thanh toán:** :orange[{money(selected_bill['total'])}]")
        if st.button("🧹 Xóa toàn bộ lịch sử", type="secondary"):
            st.session_state.history = []
            st.session_state.last_bill = None
            st.rerun()

# ---------- THÔNG TIN ----------
else:
    st.markdown(f"""
    <div class="hero"><h1>ℹ️ Thông tin quán</h1>
    <p>Thông tin cửa hàng và hướng dẫn sử dụng hệ thống.</p></div>
    """, unsafe_allow_html=True)
    st.subheader(f"🍟 {SHOP_NAME}")
    st.write(SHOP_TAGLINE)
    st.write("Địa chỉ: Bạn có thể cập nhật địa chỉ quán tại phần cấu hình trong file app.py.")
    st.write("Hotline: 0900 000 000 (số mẫu, hãy thay bằng số thật của quán).")
    st.info("Lưu ý: Bản mẫu lưu giỏ hàng và lịch sử hóa đơn trong session của Streamlit. Khi khởi động lại ứng dụng hoặc phiên làm việc kết thúc, dữ liệu có thể bị mất. Nếu dùng bán hàng thực tế, nên kết nối SQLite để lưu hóa đơn lâu dài.")

st.markdown("---")
st.caption("© Măm Măm Snack House · Demo Streamlit POS")
