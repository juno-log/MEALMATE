import streamlit as st
from common import S, api


def public_reviews(row):
    st.subheader("MEALMATE 공개 리뷰")
    reviews = api("reviews/public", params={"restaurant": row["review_key"]},soft=True)
    if reviews is None:
        return
    if not reviews:
        st.caption("첫 리뷰를 남겨 보세요.")
    for review in reviews:
        st.text(f"{review['nickname']}   {review['rating']}점")
        st.text(review["body"])
        if S.user:
            with st.expander("신고"):
                reason = st.selectbox(
                    "사유",
                    ["광고", "욕설", "허위 정보", "기타"],
                    key="reason" + review["review_id"],
                )
                if st.button("신고 접수", key="report" + review["review_id"]):
                    api(
                        "reviews/" + review["review_id"] + "/report",
                        "POST",
                        params={"reason": reason},
                    )
                    st.success("접수했습니다.")
