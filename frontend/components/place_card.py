import streamlit as st


def stats(row):
    minutes = row.get("minutes")
    distance = f"직선 {row['meters']:,}m"
    st.text(f"약 {minutes}분  ·  {distance}" if minutes is not None else distance)
    if row.get("google_rating") is not None:
        count = row.get("google_count")
        st.caption(
            f"Google ★ {row['google_rating']:.1f}"
            + (f"  ·  평가 {count:,}개" if count is not None else "")
        )
    st.caption(f"MEALMATE ★ {row.get('rating') or '—'}  ·  리뷰 {row['count']}건")


def credits(row):
    st.caption("Google Maps")
    for a in row.get("attributions", []):
        if a.get("providerUri", "").startswith("https://"):
            st.link_button(a.get("provider") or "출처", a["providerUri"])
        else:
            st.text(a.get("provider", ""))
