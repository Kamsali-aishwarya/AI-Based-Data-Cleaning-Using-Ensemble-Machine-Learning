import streamlit as st

def show(go):
    st.title("📊 FINAL DASHBOARD")

    if "df" not in st.session_state:
        st.error("No data")
        return

    st.dataframe(st.session_state.df)

    if st.button("⬅ Back"):
        go("cleaning")