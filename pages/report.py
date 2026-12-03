import io

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as ReportImage
)

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4


# ============================================================
# PDF GENERATOR
# ============================================================

def generate_pdf(
    df,
    before_score,
    after_score,
    missing_before,
    missing_after,
    duplicates_before,
    duplicates_after,
    outliers_before,
    outliers_after
):

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()

    elements = []

    # ========================================================
    # TITLE
    # ========================================================

    elements.append(
        Paragraph(
            "AI-Based Data Cleaning Report",
            styles["Title"]
        )
    )

    elements.append(
        Spacer(1, 20)
    )

    # ========================================================
    # QUALITY SCORE TABLE
    # ========================================================

    quality_table_data = [
        [
            "Quality Score",
            "Before",
            "After"
        ],
        [
            "Data Quality",
            f"{before_score:.2f}%",
            f"{after_score:.2f}%"
        ]
    ]

    quality_table = Table(
        quality_table_data,
        colWidths=[
            180,
            120,
            120
        ]
    )

    quality_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (1, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            )
        ])
    )

    elements.append(
        quality_table
    )

    elements.append(
        Spacer(1, 25)
    )

    # ========================================================
    # CLEANING SUMMARY
    # ========================================================

    elements.append(
        Paragraph(
            "Cleaning Summary",
            styles["Heading2"]
        )
    )

    elements.append(
        Spacer(1, 10)
    )

    summary_data = [
        [
            "Data Quality Check",
            "Before",
            "After"
        ],
        [
            "Missing Values",
            str(missing_before),
            str(missing_after)
        ],
        [
            "Duplicate Records",
            str(duplicates_before),
            str(duplicates_after)
        ],
        [
            "Outliers",
            str(outliers_before),
            str(outliers_after)
        ]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[
            220,
            100,
            100
        ]
    )

    summary_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (1, 1),
                (-1, -1),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            )
        ])
    )

    elements.append(
        summary_table
    )

    elements.append(
        Spacer(1, 25)
    )

    # ========================================================
    # GRAPH 1
    # DATA QUALITY BEFORE VS AFTER
    # ========================================================

    graph_data = pd.DataFrame({

        "Issue": [
            "Missing Values",
            "Duplicate Records",
            "Outliers"
        ],

        "Before": [
            missing_before,
            duplicates_before,
            outliers_before
        ],

        "After": [
            missing_after,
            duplicates_after,
            outliers_after
        ]
    })

    fig, ax = plt.subplots(
        figsize=(8, 4.5)
    )

    positions = range(
        len(graph_data)
    )

    width = 0.35

    ax.bar(
        [
            position - width / 2
            for position in positions
        ],
        graph_data["Before"],
        width=width,
        label="Before"
    )

    ax.bar(
        [
            position + width / 2
            for position in positions
        ],
        graph_data["After"],
        width=width,
        label="After"
    )

    ax.set_xticks(
        list(positions)
    )

    ax.set_xticklabels(
        graph_data["Issue"]
    )

    ax.set_ylabel(
        "Count"
    )

    ax.set_title(
        "Data Quality Before vs After Cleaning"
    )

    ax.legend()

    fig.tight_layout()

    graph_buffer = io.BytesIO()

    fig.savefig(
        graph_buffer,
        format="png",
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)

    graph_buffer.seek(0)

    elements.append(
        ReportImage(
            graph_buffer,
            width=500,
            height=280
        )
    )

    elements.append(
        Spacer(1, 25)
    )

    # ========================================================
    # GRAPH 2
    # QUALITY SCORE
    # ========================================================

    quality_graph_data = pd.DataFrame({

        "Stage": [
            "Before Cleaning",
            "After Cleaning"
        ],

        "Quality Score": [
            before_score,
            after_score
        ]
    })

    fig2, ax2 = plt.subplots(
        figsize=(7, 4)
    )

    ax2.bar(
        quality_graph_data["Stage"],
        quality_graph_data["Quality Score"]
    )

    ax2.set_ylabel(
        "Quality Score (%)"
    )

    ax2.set_ylim(
        0,
        100
    )

    ax2.set_title(
        "Data Quality Score"
    )

    for index, value in enumerate(
        quality_graph_data["Quality Score"]
    ):

        ax2.text(
            index,
            value + 2,
            f"{value:.2f}%",
            ha="center"
        )

    fig2.tight_layout()

    quality_buffer = io.BytesIO()

    fig2.savefig(
        quality_buffer,
        format="png",
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig2)

    quality_buffer.seek(0)

    elements.append(
        ReportImage(
            quality_buffer,
            width=500,
            height=280
        )
    )

    elements.append(
        Spacer(1, 25)
    )

    # ========================================================
    # CLEANED DATASET PREVIEW
    # ========================================================

    elements.append(
        Paragraph(
            "Cleaned Dataset Preview",
            styles["Heading2"]
        )
    )

    elements.append(
        Spacer(1, 10)
    )

    preview = (
        df
        .head(10)
        .copy()
    )

    preview = preview.astype(str)

    # Keep PDF readable
    if len(preview.columns) > 8:

        preview = preview[
            preview.columns[:8]
        ]

    table_data = [
        preview.columns.tolist()
    ]

    table_data.extend(
        preview.values.tolist()
    )

    data_table = Table(
        table_data,
        repeatRows=1
    )

    data_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.grey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            )
        ])
    )

    elements.append(
        data_table
    )

    # ========================================================
    # NO FOOTER
    # NO BRANDING
    # NO EXTRA TEXT
    # ========================================================

    doc.build(
        elements
    )

    buffer.seek(0)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes


# ============================================================
# PLOTLY BAR HELPER
# ============================================================

def px_bar_chart(
    data,
    x="Issue",
    y="Count",
    title="Data Quality Before vs After Cleaning",
    text="Count"
):

    fig = px.bar(
        data,
        x=x,
        y=y,
        color=(
            "Stage"
            if "Stage" in data.columns
            else None
        ),
        barmode="group",
        title=title,
        text=text
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_layout(
        xaxis_title=x,
        yaxis_title=y
    )

    return fig


# ============================================================
# REPORT PAGE
# ============================================================

def show(go):

    st.title(
        "📄 AI-Based Data Cleaning Report"
    )

    # ========================================================
    # CHECK CLEANED DATA
    # ========================================================

    if (
        "cleaned_df" not in st.session_state
        or st.session_state.cleaned_df is None
    ):

        st.error(
            "❌ No cleaned dataset available."
        )

        if st.button(
            "⬅ Back to Insights",
            width="stretch"
        ):

            go("insights")

        return

    # ========================================================
    # DATA
    # ========================================================

    df = (
        st.session_state
        .cleaned_df
        .copy()
    )

    # ========================================================
    # GET SAVED RESULTS
    # ========================================================

    before_score = float(
        st.session_state.get(
            "quality_before",
            0.0
        )
    )

    after_score = float(
        st.session_state.get(
            "quality_after",
            0.0
        )
    )

    missing_before = int(
        st.session_state.get(
            "missing_before",
            0
        )
    )

    missing_after = int(
        st.session_state.get(
            "missing_after",
            0
        )
    )

    duplicates_before = int(
        st.session_state.get(
            "duplicates_before",
            0
        )
    )

    duplicates_after = int(
        st.session_state.get(
            "duplicates_after",
            0
        )
    )

    outliers_before = int(
        st.session_state.get(
            "outliers_before",
            0
        )
    )

    outliers_after = int(
        st.session_state.get(
            "outliers_after",
            0
        )
    )

    # ========================================================
    # QUALITY RESULTS
    # ========================================================

    st.subheader(
        "📊 Quality Results"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Before Cleaning",
        f"{before_score:.2f}%"
    )

    c2.metric(
        "After Cleaning",
        f"{after_score:.2f}%"
    )

    c3.metric(
        "Improvement",
        f"{after_score - before_score:+.2f}%"
    )

    st.divider()

    # ========================================================
    # CLEANING SUMMARY
    # ========================================================

    st.subheader(
        "🧾 Cleaning Summary"
    )

    summary = pd.DataFrame({

        "Data Quality Check": [
            "Missing Values",
            "Duplicate Records",
            "Outliers"
        ],

        "Before": [
            missing_before,
            duplicates_before,
            outliers_before
        ],

        "After": [
            missing_after,
            duplicates_after,
            outliers_after
        ]
    })

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Duplicate records are detected but preserved."
    )

    st.divider()

    # ========================================================
    # DATA QUALITY GRAPH
    # ========================================================

    st.subheader(
        "📈 Data Quality Comparison"
    )

    graph_data = pd.DataFrame({

        "Issue": [
            "Missing Values",
            "Duplicate Records",
            "Outliers"
        ],

        "Before": [
            missing_before,
            duplicates_before,
            outliers_before
        ],

        "After": [
            missing_after,
            duplicates_after,
            outliers_after
        ]
    })

    graph_long = graph_data.melt(
        id_vars="Issue",
        var_name="Stage",
        value_name="Count"
    )

    fig = px_bar_chart(
        graph_long,
        x="Issue",
        y="Count",
        title="Data Quality Before vs After Cleaning",
        text="Count"
    )

    # Keep Before and After as clearly separated grouped bars.
    # A zero-height bar is mathematically correct but is invisible,
    # so explicitly display its 0 value at the baseline.
    fig.update_layout(
        barmode="group",
        legend_title_text="Stage",
        yaxis_title="Count",
        xaxis_title="Issue",
        uniformtext_minsize=10,
        uniformtext_mode="hide"
    )

    fig.update_traces(
        texttemplate="%{y}",
        textposition="outside",
        cliponaxis=False
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    # ========================================================
    # QUALITY SCORE GRAPH
    # ========================================================

    st.subheader(
        "📊 Quality Score"
    )

    quality_data = pd.DataFrame({

        "Stage": [
            "Before Cleaning",
            "After Cleaning"
        ],

        "Quality Score": [
            before_score,
            after_score
        ]
    })

    quality_fig = px_bar_chart(
        quality_data,
        x="Stage",
        y="Quality Score",
        title="Quality Score Before vs After",
        text="Quality Score"
    )

    quality_fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    quality_fig.update_layout(
        yaxis_title="Quality Score (%)",
        yaxis_range=[
            0,
            100
        ]
    )

    st.plotly_chart(
        quality_fig,
        width="stretch"
    )

    # ========================================================
    # CLEANED DATASET
    # ========================================================

    with st.expander(
        "✨ View Cleaned Dataset",
        expanded=False
    ):

        st.dataframe(
            df.head(100),
            width="stretch"
        )

    # ========================================================
    # DOWNLOAD CLEANED CSV
    # ========================================================

    st.divider()

    csv_data = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇ Download Cleaned CSV",
        data=csv_data,
        file_name="cleaned_data.csv",
        mime="text/csv",
        width="stretch"
    )

    # ========================================================
    # GENERATE PDF
    # ========================================================

    if "report_pdf_bytes" not in st.session_state:
        st.session_state.report_pdf_bytes = generate_pdf(
            df=df,
            before_score=before_score,
            after_score=after_score,
            missing_before=missing_before,
            missing_after=missing_after,
            duplicates_before=duplicates_before,
            duplicates_after=duplicates_after,
            outliers_before=outliers_before,
            outliers_after=outliers_after
        )

    pdf = st.session_state.report_pdf_bytes

    # ========================================================
    # DOWNLOAD PDF
    # ========================================================

    st.download_button(
        "📄 Download PDF Report",
        data=pdf,
        file_name="AI_Data_Cleaning_Report.pdf",
        mime="application/pdf",
        width="stretch",
        key="download_pdf_report"
    )

    # ========================================================
    # NAVIGATION
    # ========================================================

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "⬅ Back to Insights",
            width="stretch"
        ):

            go("insights")

    with col2:

        if st.button(
            "🔄 Start New Dataset",
            type="primary",
            width="stretch"
        ):

            st.session_state.original_df = None
            st.session_state.cleaned_df = None

            st.session_state.quality_before = None
            st.session_state.quality_after = None

            st.session_state.missing_before = 0
            st.session_state.missing_after = 0

            st.session_state.duplicates_before = 0
            st.session_state.duplicates_after = 0

            st.session_state.outliers_before = 0
            st.session_state.outliers_after = 0

            st.session_state.outlier_records_before = None
            st.session_state.outlier_records_after = None

            if "report_pdf_bytes" in st.session_state:
                del st.session_state["report_pdf_bytes"]

            st.session_state.page = "upload"

            st.rerun()