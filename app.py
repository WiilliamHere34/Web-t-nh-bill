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
