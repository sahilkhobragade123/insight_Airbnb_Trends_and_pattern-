        fig = px.bar(agg, x=borough_col, y=price_col, color_discrete_sequence=[ACCENT], title="Average nightly price by neighbourhood group")
        left.plotly_chart(style_fig(fig), use_container_width=True)
    if "availability" in filtered and borough_col:
        agg = filtered.groupby(borough_col)["availability"].mean().reset_index()
        fig = px.bar(agg, x=borough_col, y="availability", color_discrete_sequence=[ACCENT_2], title="Average days available (out of 365)")
        right.plotly_chart(style_fig(fig), use_container_width=True)
    if price_col:
        valid = filtered[price_col].dropna()
        if len(valid):
            q1, q3 = valid.quantile([.25, .75])
            iqr = q3 - q1
            upper = q3 + 1.5 * iqr
            normal = filtered[filtered[price_col].between(max(0, q1 - 1.5 * iqr), upper)]
            fig = px.histogram(normal, x=price_col, nbins=40, color_discrete_sequence=[ACCENT],
                               title="Nightly price distribution (IQR outliers excluded)")
            st.plotly_chart(style_fig(fig), use_container_width=True)
            st.caption(f"Histogram excludes prices outside the IQR bounds ({money(max(0, q1-1.5*iqr))}–{money(upper)}); headline metrics above use the selected rows.")

with tab_guest:
    left, right = st.columns(2)
    if "rating" in filtered and room_col:
        agg = filtered.groupby(room_col)["rating"].mean().reset_index()
        fig = px.bar(agg, x=room_col, y="rating", color_discrete_sequence=[ACCENT], title="Average review rating by room type")
        left.plotly_chart(style_fig(fig), use_container_width=True)
    if reviews_col and room_col:
        agg = filtered.groupby(room_col)[reviews_col].mean().reset_index()
        fig = px.bar(agg, x=room_col, y=reviews_col, color_discrete_sequence=[ACCENT_2], title="Average reviews per listing by room type")
        right.plotly_chart(style_fig(fig), use_container_width=True)
    if "verified" in filtered and price_col:
        agg = filtered.groupby("verified")[price_col].mean().reset_index()
        fig = px.bar(agg, x="verified", y=price_col, color_discrete_sequence=[ACCENT], title="Average price by host verification")
        st.plotly_chart(style_fig(fig), use_container_width=True)

with tab_data:
    st.subheader("Filtered listing records")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered data as CSV", csv, "airbnb_filtered.csv", "text/csv")
    st.caption("The dashboard detects common column-name variations and skips charts when a required field is missing.")

st.divider()
st.caption("Airbnb Market Insights · Exploratory analysis, not official Airbnb pricing or booking data.")
