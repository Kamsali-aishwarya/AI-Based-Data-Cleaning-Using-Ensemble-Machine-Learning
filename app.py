import streamlit as st
import os
import importlib.util


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AI-Based Data Cleaning System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ============================================================
# SESSION STATE
# ============================================================

defaults = {

    # Navigation
    "page": "login",

    # Authentication
    "logged_in": False,
    "username": None,

    # Dataset
    "df": None,
    "original_df": None,
    "cleaned_df": None,

    # File
    "uploaded_filename": None,

    # Quality
    "quality_before": None,
    "quality_after": None,

    # Missing values
    "missing_before": 0,
    "missing_after": 0,

    # Duplicate rows
    "duplicates_before": 0,
    "duplicates_after": 0,

    # Outliers
    "outliers_before": 0,
    "outliers_after": 0,
    "outlier_mask": None,

    # Statistical inconsistencies
    "inconsistency_changes": 0,

    # Cleaning status
    "cleaning_completed": False
}


for key, value in defaults.items():

    if key not in st.session_state:

        st.session_state[key] = value


# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)


PAGES_DIR = os.path.join(
    BASE_DIR,
    "pages"
)


# ============================================================
# LOAD STYLE
# ============================================================

style_path = os.path.join(
    BASE_DIR,
    "style.html"
)


if os.path.exists(style_path):

    with open(
        style_path,
        "r",
        encoding="utf-8"
    ) as file:

        st.markdown(
            file.read(),
            unsafe_allow_html=True
        )


# ============================================================
# NAVIGATION
# ============================================================

def go(page):

    st.session_state.page = page

    st.rerun()


# ============================================================
# LOAD PAGE
# ============================================================

def load_page(page_name):

    page_file = os.path.join(
        PAGES_DIR,
        page_name + ".py"
    )

    if not os.path.exists(page_file):

        st.error(
            f"❌ Page not found:\n\n{page_file}"
        )

        return None

    try:

        spec = importlib.util.spec_from_file_location(
            page_name,
            page_file
        )

        module = importlib.util.module_from_spec(
            spec
        )

        spec.loader.exec_module(module)

        return module

    except Exception as error:

        st.error(
            f"❌ Error loading {page_name}.py"
        )

        st.exception(error)

        return None


# ============================================================
# AUTHENTICATION PROTECTION
# ============================================================

protected_pages = [

    "upload",
    "cleaning",
    "insights",
    "report"

]


current_page = st.session_state.page


if (
    current_page in protected_pages
    and
    not st.session_state.logged_in
):

    st.session_state.page = "login"

    st.rerun()


# ============================================================
# CURRENT PAGE
# ============================================================

page = st.session_state.page


# ============================================================
# LOGIN
# ============================================================

if page == "login":

    module = load_page("login")

    if module:

        module.show(go)


# ============================================================
# REGISTER
# ============================================================

elif page == "register":

    module = load_page("register")

    if module:

        module.show(go)


# ============================================================
# UPLOAD
# ============================================================

elif page == "upload":

    module = load_page("upload")

    if module:

        module.show(go)


# ============================================================
# CLEANING
# ============================================================

elif page == "cleaning":

    module = load_page("cleaning")

    if module:

        module.show(go)


# ============================================================
# INSIGHTS
# ============================================================

elif page == "insights":

    module = load_page("insights")

    if module:

        module.show(go)


# ============================================================
# REPORT
# ============================================================

elif page == "report":

    module = load_page("report")

    if module:

        module.show(go)


# ============================================================
# FALLBACK
# ============================================================

else:

    st.session_state.page = "login"

    st.rerun()