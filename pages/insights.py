import streamlit as st
import pandas as pd
import plotly.express as px


# ============================================================
# INSIGHTS DASHBOARD
# ============================================================

# Maximum number of records sent to interactive charts.
# The original cleaned dataset is NEVER changed.
BAR_LINE_LIMIT = 2000
SCATTER_LIMIT = 5000


# ============================================================
# SAFE COLUMN HELPERS
# ============================================================

def get_numeric_columns(df):
    """
    Safely return numeric column names.

    This avoids calling .tolist() on a DataFrame.
    """

    numeric_df = df.select_dtypes(
        include="number"
    )

    return list(
        numeric_df.columns
    )


def get_all_columns(df):
    """
    Safely return all column names.
    """

    return list(
        df.columns
    )


# ============================================================
# INSIGHTS PAGE
# ============================================================

def show(go):

    st.title("📊 Data Insights")

    # ========================================================
    # CHECK CLEANED DATA
    # ========================================================

    if (
        "cleaned_df" not in st.session_state
        or
        st.session_state.cleaned_df is None
    ):

        st.error(
            "❌ No cleaned dataset found. "
            "Please complete AI Data Cleaning first."
        )

        if st.button(
            "⬅ Back to Cleaning",
            width="stretch"
        ):

            go("cleaning")

        return

    # ========================================================
    # DATA
    # ========================================================

    # Do NOT make an unnecessary full copy.
    df = st.session_state.cleaned_df

    if not isinstance(df, pd.DataFrame):

        st.error(
            "❌ Invalid dataset format."
        )

        return

    total_rows = len(df)

    total_columns = len(
        df.columns
    )

    numeric_columns = get_numeric_columns(
        df
    )

    all_columns = get_all_columns(
        df
    )

    # ========================================================
    # DATASET OVERVIEW
    # ========================================================

    st.subheader(
        "📌 Dataset Overview"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Rows",
        f"{total_rows:,}"
    )

    c2.metric(
        "Columns",
        f"{total_columns:,}"
    )

    c3.metric(
        "Numeric Columns",
        f"{len(numeric_columns):,}"
    )

    st.divider()

    # ========================================================
    # CHART SELECTION
    # ========================================================

    st.subheader(
        "📈 Create Visualization"
    )

    chart_type = st.selectbox(
        "Select Chart Type",
        [
            "Bar Chart",
            "Line Chart",
            "Pie Chart",
            "Scatter Plot",
            "Duplicate Records",
            "Q-Q Plot"
        ],
        key="insight_chart_type"
    )

    # ========================================================
    # DUPLICATE RECORDS
    # ========================================================

    if chart_type == "Duplicate Records":

        st.subheader(
            "🔁 Duplicate Record Analysis"
        )

        # ----------------------------------------------------
        # SAVED COUNTS
        # ----------------------------------------------------

        duplicate_before = int(
            st.session_state.get(
                "duplicates_before",
                0
            )
        )

        duplicate_after = int(
            st.session_state.get(
                "duplicates_after",
                0
            )
        )

        # ----------------------------------------------------
        # DUPLICATE CALCULATION
        # ----------------------------------------------------

        actual_duplicate_rows = int(
            df.duplicated().sum()
        )

        unique_rows = (
            total_rows -
            actual_duplicate_rows
        )

        # ----------------------------------------------------
        # METRICS
        # ----------------------------------------------------

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Records",
            f"{total_rows:,}"
        )

        c2.metric(
            "Unique Records",
            f"{unique_rows:,}"
        )

        c3.metric(
            "Duplicate Records",
            f"{actual_duplicate_rows:,}"
        )

        st.divider()

        # ----------------------------------------------------
        # UNIQUE VS DUPLICATE
        # ----------------------------------------------------

        duplicate_chart = pd.DataFrame(
            {
                "Record Type": [
                    "Unique Records",
                    "Duplicate Records"
                ],
                "Count": [
                    unique_rows,
                    actual_duplicate_rows
                ]
            }
        )

        fig = px.bar(
            duplicate_chart,
            x="Record Type",
            y="Count",
            title="Unique Records vs Duplicate Records",
            text="Count"
        )

        fig.update_traces(
            textposition="outside"
        )

        fig.update_layout(
            xaxis_title="Record Type",
            yaxis_title="Number of Records"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        # ----------------------------------------------------
        # BEFORE VS AFTER
        # ----------------------------------------------------

        comparison = pd.DataFrame(
            {
                "Stage": [
                    "Before Cleaning",
                    "After Cleaning"
                ],
                "Duplicate Records": [
                    duplicate_before,
                    duplicate_after
                ]
            }
        )

        fig2 = px.bar(
            comparison,
            x="Stage",
            y="Duplicate Records",
            title="Duplicate Records Before vs After Cleaning",
            text="Duplicate Records"
        )

        fig2.update_traces(
            textposition="outside"
        )

        fig2.update_layout(
            xaxis_title="Cleaning Stage",
            yaxis_title="Duplicate Records"
        )

        st.plotly_chart(
            fig2,
            width="stretch"
        )

        st.info(
            "Duplicate records are detected but preserved "
            "in the cleaned dataset."
        )

        # ----------------------------------------------------
        # VIEW DUPLICATES
        # ----------------------------------------------------

        with st.expander(
            "📋 View Duplicate Records",
            expanded=False
        ):

            duplicate_data = df[
                df.duplicated(
                    keep=False
                )
            ]

            if duplicate_data.empty:

                st.success(
                    "No duplicate records found."
                )

            else:

                st.dataframe(
                    duplicate_data,
                    width="stretch",
                    hide_index=True
                )

    # ========================================================
    # SCATTER PLOT
    # ========================================================

    elif chart_type == "Scatter Plot":

        if len(numeric_columns) < 2:

            st.error(
                "❌ Scatter Plot requires at least "
                "two numeric columns."
            )

            return

        st.caption(
            f"⚡ Maximum {SCATTER_LIMIT:,} points "
            "are displayed for performance. "
            "The original dataset is unchanged."
        )

        col1, col2 = st.columns(2)

        with col1:

            x_column = st.selectbox(
                "Select X-axis",
                numeric_columns,
                key="scatter_x"
            )

        with col2:

            y_options = [
                column
                for column in numeric_columns
                if column != x_column
            ]

            y_column = st.selectbox(
                "Select Y-axis",
                y_options,
                key="scatter_y"
            )

        # ----------------------------------------------------
        # REQUIRED COLUMNS ONLY
        # ----------------------------------------------------

        scatter_data = df[
            [
                x_column,
                y_column
            ]
        ]

        # ----------------------------------------------------
        # REMOVE INVALID VALUES
        # ----------------------------------------------------

        scatter_data = (
            scatter_data
            .dropna(
                subset=[
                    x_column,
                    y_column
                ]
            )
        )

        if scatter_data.empty:

            st.warning(
                "⚠️ No valid numeric records available."
            )

            return

        # ----------------------------------------------------
        # LIMIT PLOT DATA
        # ----------------------------------------------------

        if len(scatter_data) > SCATTER_LIMIT:

            scatter_data = (
                scatter_data
                .sample(
                    n=SCATTER_LIMIT,
                    random_state=42
                )
            )

        # ----------------------------------------------------
        # CREATE SCATTER
        # ----------------------------------------------------

        fig = px.scatter(
            scatter_data,
            x=x_column,
            y=y_column,
            title=f"{x_column} vs {y_column}",
            opacity=0.65
        )

        fig.update_layout(
            xaxis_title=x_column,
            yaxis_title=y_column
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            f"📌 {len(scatter_data):,} points displayed."
        )

    # ========================================================
    # BAR CHART
    # ========================================================

    elif chart_type == "Bar Chart":

        if not numeric_columns:

            st.error(
                "❌ No numeric columns available."
            )

            return

        st.caption(
            f"⚡ Maximum {BAR_LINE_LIMIT:,} records "
            "are displayed in the interactive chart."
        )

        col1, col2 = st.columns(2)

        with col1:

            x_column = st.selectbox(
                "Select X-axis",
                all_columns,
                key="bar_x"
            )

        with col2:

            y_column = st.selectbox(
                "Select Y-axis",
                numeric_columns,
                key="bar_y"
            )

        # ----------------------------------------------------
        # REQUIRED COLUMNS ONLY
        # ----------------------------------------------------

        chart_data = df[
            [
                x_column,
                y_column
            ]
        ]

        # ----------------------------------------------------
        # REMOVE INVALID Y VALUES
        # ----------------------------------------------------

        chart_data = (
            chart_data
            .dropna(
                subset=[
                    y_column
                ]
            )
        )

        if chart_data.empty:

            st.warning(
                "⚠️ No valid values available."
            )

            return

        # ----------------------------------------------------
        # LIMIT DATA
        # ----------------------------------------------------

        if len(chart_data) > BAR_LINE_LIMIT:

            chart_data = (
                chart_data
                .head(
                    BAR_LINE_LIMIT
                )
            )

        # ----------------------------------------------------
        # CREATE UNIQUE DISPLAY LABELS
        #
        # Example:
        #
        # Aishu (1)
        # Aishu (2)
        #
        # Duplicate values stay separate.
        # ----------------------------------------------------

        values = []

        for value in chart_data[x_column]:

            if pd.isna(value):

                values.append(
                    "Unknown"
                )

            else:

                values.append(
                    str(value)
                )

        counts = {}

        labels = []

        for value in values:

            counts[value] = (
                counts.get(
                    value,
                    0
                ) + 1
            )

            labels.append(
                f"{value} ({counts[value]})"
            )

        # ----------------------------------------------------
        # CREATE SMALL COPY
        # ----------------------------------------------------

        chart_data = chart_data.copy()

        chart_data["_Display_X"] = labels

        # ----------------------------------------------------
        # BAR CHART
        # ----------------------------------------------------

        fig = px.bar(
            chart_data,
            x="_Display_X",
            y=y_column,
            title=f"{y_column} by {x_column}",
            text=y_column
        )

        fig.update_traces(
            textposition="outside"
        )

        fig.update_layout(
            xaxis_title=x_column,
            yaxis_title=y_column
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            f"📌 {len(chart_data):,} records displayed."
        )

        # ----------------------------------------------------
        # VIEW DATA
        # ----------------------------------------------------

        with st.expander(
            "📋 View Chart Data",
            expanded=False
        ):

            st.dataframe(
                chart_data[
                    [
                        x_column,
                        y_column
                    ]
                ],
                width="stretch",
                hide_index=True
            )

    # ========================================================
    # LINE CHART
    # ========================================================

    elif chart_type == "Line Chart":

        if not numeric_columns:

            st.error(
                "❌ No numeric columns available."
            )

            return

        st.caption(
            f"⚡ Maximum {BAR_LINE_LIMIT:,} records "
            "are displayed in the interactive chart."
        )

        col1, col2 = st.columns(2)

        with col1:

            x_column = st.selectbox(
                "Select X-axis",
                all_columns,
                key="line_x"
            )

        with col2:

            y_column = st.selectbox(
                "Select Y-axis",
                numeric_columns,
                key="line_y"
            )

        # ----------------------------------------------------
        # ONLY NUMERIC COLUMN IS NEEDED
        # ----------------------------------------------------

        chart_data = df[
            [
                y_column
            ]
        ].dropna()

        if chart_data.empty:

            st.warning(
                "⚠️ No valid values available."
            )

            return

        # ----------------------------------------------------
        # LIMIT DATA
        # ----------------------------------------------------

        if len(chart_data) > BAR_LINE_LIMIT:

            chart_data = (
                chart_data
                .head(
                    BAR_LINE_LIMIT
                )
            )

        # ----------------------------------------------------
        # RECORD NUMBER
        #
        # Duplicate values are NOT merged.
        # ----------------------------------------------------

        chart_data = chart_data.copy()

        chart_data["_Record_Number"] = list(
            range(
                1,
                len(chart_data) + 1
            )
        )

        # ----------------------------------------------------
        # LINE CHART
        # ----------------------------------------------------

        fig = px.line(
            chart_data,
            x="_Record_Number",
            y=y_column,
            markers=True,
            title=f"{y_column} by Record"
        )

        fig.update_layout(
            xaxis_title="Record Number",
            yaxis_title=y_column
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            f"📌 {len(chart_data):,} records displayed."
        )

        # ----------------------------------------------------
        # VIEW DATA
        # ----------------------------------------------------

        with st.expander(
            "📋 View Chart Data",
            expanded=False
        ):

            st.dataframe(
                chart_data[
                    [
                        y_column
                    ]
                ],
                width="stretch",
                hide_index=True
            )

    # ========================================================
    # PIE CHART
    # ========================================================

    elif chart_type == "Pie Chart":

        if not numeric_columns:

            st.error(
                "❌ No numeric columns available."
            )

            return

        col1, col2 = st.columns(2)

        with col1:

            category_column = st.selectbox(
                "Select Category",
                all_columns,
                key="pie_category"
            )

        with col2:

            value_column = st.selectbox(
                "Select Value",
                numeric_columns,
                key="pie_value"
            )

        # ----------------------------------------------------
        # GROUPING IS INTENTIONAL FOR PIE CHART
        # ----------------------------------------------------

        chart_data = (
            df
            .groupby(
                category_column,
                dropna=False
            )[value_column]
            .sum()
            .reset_index()
        )

        chart_data[
            category_column
        ] = (
            chart_data[
                category_column
            ]
            .fillna("Unknown")
            .astype(str)
        )

        # ----------------------------------------------------
        # TOP 10 CATEGORIES
        # ----------------------------------------------------

        if len(chart_data) > 10:

            chart_data = (
                chart_data
                .sort_values(
                    value_column,
                    ascending=False
                )
                .head(10)
            )

        # ----------------------------------------------------
        # PIE CHART
        # ----------------------------------------------------

        fig = px.pie(
            chart_data,
            names=category_column,
            values=value_column,
            title=(
                f"{value_column} Distribution "
                f"by {category_column}"
            )
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        # ----------------------------------------------------
        # VIEW DATA
        # ----------------------------------------------------

        with st.expander(
            "📋 View Chart Data",
            expanded=False
        ):

            st.dataframe(
                chart_data,
                width="stretch",
                hide_index=True
            )

    # ========================================================
    # Q-Q PLOT
    # ========================================================

    elif chart_type == "Q-Q Plot":

        st.subheader("📉 Q-Q Plot")

        st.caption(
            "A Q-Q plot compares the ordered observed values with theoretical "
            "quantiles from a standard normal distribution."
        )

        if not numeric_columns:

            st.info(
                "ℹ️ Q-Q Plot requires at least one numerical column."
            )

        else:

            try:

                import numpy as np
                from scipy import stats

                # No column dropdown and no calculation details are shown.
                # The first available numerical column is used automatically.
                qq_column = numeric_columns[0]

                qq_values = pd.to_numeric(
                    df[qq_column],
                    errors="coerce"
                ).dropna()

                if len(qq_values) < 2:

                    st.warning(
                        "⚠️ At least two valid numerical observations are required "
                        "to create a Q-Q Plot."
                    )

                else:

                    # Keep large datasets responsive without changing the
                    # original dataframe.
                    if len(qq_values) > SCATTER_LIMIT:
                        qq_values = qq_values.sample(
                            SCATTER_LIMIT,
                            random_state=42
                        )

                    theoretical_quantiles, ordered_values = stats.probplot(
                        qq_values.to_numpy(dtype=float),
                        dist="norm",
                        fit=False
                    )

                    theoretical_quantiles = np.asarray(
                        theoretical_quantiles,
                        dtype=float
                    )
                    ordered_values = np.asarray(
                        ordered_values,
                        dtype=float
                    )

                    slope, intercept, _, _, _ = stats.linregress(
                        theoretical_quantiles,
                        ordered_values
                    )

                    qq_data = pd.DataFrame(
                        {
                            "Theoretical Quantiles": theoretical_quantiles,
                            "Ordered Data": ordered_values
                        }
                    )

                    qq_fig = px.scatter(
                        qq_data,
                        x="Theoretical Quantiles",
                        y="Ordered Data",
                        title=f"Q-Q Plot — {qq_column}"
                    )

                    x_min = float(theoretical_quantiles.min())
                    x_max = float(theoretical_quantiles.max())

                    qq_fig.add_scatter(
                        x=[x_min, x_max],
                        y=[
                            intercept + slope * x_min,
                            intercept + slope * x_max
                        ],
                        mode="lines",
                        name="Reference Line"
                    )

                    qq_fig.update_layout(
                        xaxis_title="Theoretical Quantiles",
                        yaxis_title="Ordered Data"
                    )

                    st.plotly_chart(
                        qq_fig,
                        width="stretch"
                    )

            except ImportError:

                st.error(
                    "❌ scipy is required for the Q-Q Plot. "
                    "Install it using: pip install scipy"
                )

            except Exception as error:

                st.error(
                    f"❌ Unable to create Q-Q Plot: {error}"
                )

    # ========================================================
    # FACET ANALYSIS
    # ========================================================

    st.divider()
    st.header("🔎 Facet Analysis")
    st.caption(
        "OpenRefine-style exploration using the actual cleaned dataset."
    )

    facet_type = st.radio(
        "Select Facet Type",
        ["Categorical / Text Facet", "Numerical / Range Facet"],
        horizontal=True,
        key="facet_type"
    )

    # --------------------------------------------------------
    # CATEGORICAL / TEXT FACET
    # --------------------------------------------------------

    if facet_type == "Categorical / Text Facet":

        categorical_columns = [
            column
            for column in all_columns
            if column not in numeric_columns
        ]

        if not categorical_columns:

            st.info(
                "ℹ️ No categorical/text columns are available."
            )

        else:

            facet_column = st.selectbox(
                "Select categorical/text column",
                categorical_columns,
                key="categorical_facet_column"
            )

            facet_series = df[facet_column].fillna(
                "Missing"
            ).astype(str)

            facet_counts = (
                facet_series
                .value_counts(dropna=False)
                .rename_axis("Value")
                .reset_index(name="Count")
            )

            st.subheader(
                f"📊 Facet Counts — {facet_column}"
            )

            st.dataframe(
                facet_counts,
                width="stretch",
                hide_index=True
            )

            values = facet_counts["Value"].tolist()

            selected_values = st.multiselect(
                "Filter by value",
                values,
                key="categorical_facet_values"
            )

            if selected_values:

                filtered_df = df[
                    facet_series.isin(selected_values)
                ]

                st.success(
                    f"Showing {len(filtered_df):,} of "
                    f"{len(df):,} records."
                )

                st.dataframe(
                    filtered_df,
                    width="stretch",
                    hide_index=True
                )

            else:

                st.info(
                    "Select one or more values above "
                    "to filter the dataset."
                )

    # --------------------------------------------------------
    # NUMERICAL / RANGE FACET
    # --------------------------------------------------------

    else:

        if not numeric_columns:

            st.info(
                "ℹ️ No numerical columns are available."
            )

        else:

            facet_column = st.selectbox(
                "Select numerical column",
                numeric_columns,
                key="numeric_facet_column"
            )

            numeric_values = pd.to_numeric(
                df[facet_column],
                errors="coerce"
            ).dropna()

            if numeric_values.empty:

                st.warning(
                    "⚠️ This column does not contain "
                    "valid numerical values."
                )

            else:

                actual_min = float(
                    numeric_values.min()
                )

                actual_max = float(
                    numeric_values.max()
                )

                st.write(
                    f"**Actual minimum:** {actual_min:g}"
                )

                st.write(
                    f"**Actual maximum:** {actual_max:g}"
                )

                if actual_min == actual_max:

                    selected_min = actual_min
                    selected_max = actual_max

                    st.info(
                        "All valid values are identical."
                    )

                else:

                    selected_range = st.slider(
                        "Select numerical range",
                        min_value=actual_min,
                        max_value=actual_max,
                        value=(actual_min, actual_max),
                        key="numeric_facet_range"
                    )

                    selected_min = selected_range[0]
                    selected_max = selected_range[1]

                numeric_series = pd.to_numeric(
                    df[facet_column],
                    errors="coerce"
                )

                filtered_df = df[
                    numeric_series.between(
                        selected_min,
                        selected_max,
                        inclusive="both"
                    )
                ]

                st.success(
                    f"Showing {len(filtered_df):,} of "
                    f"{len(df):,} records."
                )

                st.dataframe(
                    filtered_df,
                    width="stretch",
                    hide_index=True
                )

    # ========================================================
    # NUMERICAL VS ALPHABETIC DATA
    # ========================================================

    st.divider()
    st.header("🔢 Numerical & Alphabetic Data")

    numeric_count = len(numeric_columns)
    categorical_columns = [
        column
        for column in all_columns
        if column not in numeric_columns
    ]
    categorical_count = len(categorical_columns)

    type_summary = pd.DataFrame(
        {
            "Data Type": [
                "Numerical",
                "Alphabetic / Categorical"
            ],
            "Number of Columns": [
                numeric_count,
                categorical_count
            ],
            "Columns": [
                ", ".join(map(str, numeric_columns))
                if numeric_columns
                else "None",
                ", ".join(map(str, categorical_columns))
                if categorical_columns
                else "None"
            ]
        }
    )

    st.dataframe(
        type_summary,
        width="stretch",
        hide_index=True
    )

    # ========================================================
    # NAVIGATION
    # ========================================================

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "⬅ Back to Cleaning",
            width="stretch"
        ):

            go("cleaning")

    with col2:

        if st.button(
            "📄 Go to Report",
            type="primary",
            width="stretch"
        ):

            go("report")