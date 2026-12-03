import streamlit as st
import pandas as pd


# ============================================================
# UPLOAD PAGE
# ============================================================

def show(go):

    st.title("📂 Upload Dataset")

    # ========================================================
    # AUTH CHECK
    # ========================================================

    if not st.session_state.get(
        "logged_in",
        False
    ):

        st.error(
            "🔐 Please login first."
        )

        if st.button(
            "Go to Login"
        ):

            st.session_state.page = "login"

            st.rerun()

        return

    # ========================================================
    # UPLOAD
    # ========================================================

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        key="dataset_upload"
    )

    if uploaded_file is None:

        st.info(
            "📌 Please upload a CSV dataset."
        )

        return

    # ========================================================
    # READ CSV
    # ========================================================

    try:

        df = pd.read_csv(
            uploaded_file
        )

    except Exception as error:

        st.error(
            f"❌ Unable to read the CSV file.\n\n{error}"
        )

        return

    # ========================================================
    # EMPTY DATA CHECK
    # ========================================================

    if df.empty:

        st.error(
            "❌ The uploaded dataset is empty."
        )

        return

    # ========================================================
    # SAVE ORIGINAL DATA
    # ========================================================

    st.session_state.original_df = (
        df.copy()
    )

    st.session_state.df = (
        df.copy()
    )

    st.session_state.cleaned_df = None

    st.session_state.uploaded_filename = (
        uploaded_file.name
    )

    # ========================================================
    # RESET PREVIOUS RESULTS
    # ========================================================

    st.session_state.quality_before = None
    st.session_state.quality_after = None

    st.session_state.missing_before = 0
    st.session_state.missing_after = 0

    st.session_state.duplicates_before = 0
    st.session_state.duplicates_after = 0

    st.session_state.outliers_before = 0
    st.session_state.outliers_after = 0

    st.session_state.outlier_mask = None

    st.session_state.inconsistency_changes = 0

    st.session_state.cleaning_completed = False

    # ========================================================
    # SUCCESS
    # ========================================================

    st.success(
        f"✅ {uploaded_file.name} uploaded successfully!"
    )

    # ========================================================
    # DATASET OVERVIEW
    # ========================================================

    st.subheader(
        "📊 Dataset Overview"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rows",
        f"{df.shape[0]:,}"
    )

    c2.metric(
        "Columns",
        f"{df.shape[1]:,}"
    )

    c3.metric(
        "Missing Values",
        f"{int(df.isnull().sum().sum()):,}"
    )

    c4.metric(
        "Duplicate Rows",
        f"{int(df.duplicated().sum()):,}"
    )

    # ========================================================
    # COLUMN INFORMATION
    # ========================================================

    st.subheader(
        "📋 Column Information"
    )

    column_info = pd.DataFrame({

        "Column": df.columns,

        "Data Type": [
            str(df[column].dtype)
            for column in df.columns
        ],

        "Missing Values": [
            int(df[column].isnull().sum())
            for column in df.columns
        ],

        "Unique Values": [
            int(df[column].nunique())
            for column in df.columns
        ]
    })

    st.dataframe(
        column_info,
        use_container_width=True,
        hide_index=True
    )

    # ========================================================
    # PREVIEW
    # ========================================================

    st.subheader(
        "🔍 Data Preview"
    )

    st.dataframe(
        df.head(100),
        use_container_width=True
    )

    st.divider()

    # ========================================================
    # START ANALYSIS
    # ========================================================

    if st.button(
        "🤖 START AI DATA ANALYSIS",
        type="primary",
        use_container_width=True,
        key="start_analysis"
    ):

        st.session_state.page = "cleaning"

        st.rerun()