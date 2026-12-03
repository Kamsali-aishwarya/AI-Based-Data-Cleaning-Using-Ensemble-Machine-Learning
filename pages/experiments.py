import streamlit as st
import pandas as pd
import numpy as np

from sklearn.impute import KNNImputer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.cluster import DBSCAN


# ============================================================
# QUALITY SCORE
# ============================================================

def calculate_quality(df):

    if df is None or df.empty:
        return 0.0

    total_cells = df.shape[0] * df.shape[1]

    if total_cells == 0:
        return 0.0

    # Missing-value percentage
    missing_count = int(df.isna().sum().sum())
    missing_penalty = (missing_count / total_cells) * 100

    # Duplicate percentage
    duplicate_count = int(df.duplicated().sum())
    duplicate_penalty = (duplicate_count / len(df)) * 20

    # Start from 100
    quality = 100 - missing_penalty - duplicate_penalty

    return round(max(0, min(100, quality)), 2)


# ============================================================
# KNN CLEANING
# ============================================================

def knn_clean(df, k=5):

    result = df.copy()

    numeric_columns = list(
        result.select_dtypes(include=np.number).columns
    )

    if numeric_columns:

        numeric_data = result[numeric_columns].astype(float)

        # Scale before KNN
        scaler = StandardScaler()

        scaled_data = scaler.fit_transform(
            numeric_data
        )

        # KNN imputation
        imputer = KNNImputer(
            n_neighbors=k
        )

        imputed_data = imputer.fit_transform(
            scaled_data
        )

        # Convert back to original scale
        restored_data = scaler.inverse_transform(
            imputed_data
        )

        result[numeric_columns] = restored_data

    # Categorical columns
    categorical_columns = list(
        result.select_dtypes(
            exclude=np.number
        ).columns
    )

    for column in categorical_columns:

        if result[column].isna().any():

            mode = result[column].mode(
                dropna=True
            )

            if len(mode) > 0:
                result[column] = result[column].fillna(
                    mode.iloc[0]
                )
            else:
                result[column] = result[column].fillna(
                    "Unknown"
                )

    return result


# ============================================================
# OUTLIER DETECTION
# ============================================================

def detect_outliers(df):

    numeric_columns = list(
        df.select_dtypes(include=np.number).columns
    )

    if len(numeric_columns) == 0:
        return 0

    numeric_df = df[numeric_columns].copy()

    numeric_df = numeric_df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    numeric_df = numeric_df.fillna(
        numeric_df.median()
    )

    if len(numeric_df) < 3:
        return 0

    # Scale
    scaler = StandardScaler()

    try:
        X = scaler.fit_transform(
            numeric_df
        )
    except Exception:
        return 0

    # --------------------------------------------------------
    # Isolation Forest
    # --------------------------------------------------------

    try:

        if_model = IsolationForest(
            n_estimators=200,
            contamination="auto",
            random_state=42
        )

        if_prediction = if_model.fit_predict(X)

        if_anomaly = if_prediction == -1

    except Exception:

        if_anomaly = np.zeros(
            len(df),
            dtype=bool
        )

    # --------------------------------------------------------
    # LOF
    # --------------------------------------------------------

    try:

        n_neighbors = min(
            20,
            len(df) - 1
        )

        lof_model = LocalOutlierFactor(
            n_neighbors=max(2, n_neighbors),
            contamination="auto"
        )

        lof_prediction = lof_model.fit_predict(X)

        lof_anomaly = lof_prediction == -1

    except Exception:

        lof_anomaly = np.zeros(
            len(df),
            dtype=bool
        )

    # --------------------------------------------------------
    # DBSCAN
    # --------------------------------------------------------

    try:

        dbscan_model = DBSCAN(
            eps=1.5,
            min_samples=min(5, len(df))
        )

        labels = dbscan_model.fit_predict(X)

        dbscan_anomaly = labels == -1

    except Exception:

        dbscan_anomaly = np.zeros(
            len(df),
            dtype=bool
        )

    # --------------------------------------------------------
    # MAJORITY VOTING
    # --------------------------------------------------------

    votes = (
        if_anomaly.astype(int)
        + lof_anomaly.astype(int)
        + dbscan_anomaly.astype(int)
    )

    ensemble_anomaly = votes >= 2

    return int(
        ensemble_anomaly.sum()
    )


# ============================================================
# PROCESS ONE DATASET
# ============================================================

def process_dataset(
    file,
    dataset_name,
    k=5
):

    try:

        df = pd.read_csv(file)

    except Exception as e:

        return {
            "Dataset": dataset_name,
            "Status": f"Error: {e}"
        }

    if df.empty:

        return {
            "Dataset": dataset_name,
            "Status": "Empty dataset"
        }

    # --------------------------------------------------------
    # BEFORE
    # --------------------------------------------------------

    rows = len(df)

    columns = len(df.columns)

    missing_before = int(
        df.isna().sum().sum()
    )

    duplicate_count = int(
        df.duplicated().sum()
    )

    quality_before = calculate_quality(
        df
    )

    # --------------------------------------------------------
    # CLEAN
    # --------------------------------------------------------

    cleaned_df = knn_clean(
        df,
        k=k
    )

    # --------------------------------------------------------
    # AFTER
    # --------------------------------------------------------

    missing_after = int(
        cleaned_df.isna().sum().sum()
    )

    quality_after = calculate_quality(
        cleaned_df
    )

    # --------------------------------------------------------
    # ANOMALIES
    # --------------------------------------------------------

    anomaly_count = detect_outliers(
        cleaned_df
    )

    return {
        "Dataset": dataset_name,
        "Rows": rows,
        "Columns": columns,
        "Missing Before": missing_before,
        "Missing After": missing_after,
        "Duplicates": duplicate_count,
        "Quality Before (%)": quality_before,
        "Quality After (%)": quality_after,
        "Ensemble Anomalies": anomaly_count,
        "Quality Improvement (%)": round(
            quality_after - quality_before,
            2
        ),
        "Status": "Completed"
    }


# ============================================================
# PAGE
# ============================================================

def show(go=None):

    st.title(
        "🧪 Multi-Dataset Experimental Evaluation"
    )

    st.write(
        "Evaluate the AI-Based Data Cleaning System "
        "across multiple datasets."
    )

    st.info(
        "Upload datasets from different domains to compare "
        "the performance of the cleaning and anomaly detection "
        "pipeline."
    )

    st.divider()

    # ========================================================
    # K VALUE
    # ========================================================

    st.subheader(
        "⚙️ KNN Configuration"
    )

    k = st.selectbox(
        "Select K value for KNN imputation",
        [3, 5, 7, 9],
        index=1
    )

    st.caption(
        f"KNN will use K = {k} nearest neighbors."
    )

    st.divider()

    # ========================================================
    # DATASET UPLOAD
    # ========================================================

    st.subheader(
        "📂 Upload Multiple Datasets"
    )

    uploaded_files = st.file_uploader(
        "Upload CSV datasets",
        type=["csv"],
        accept_multiple_files=True
    )

    if not uploaded_files:

        st.warning(
            "⚠️ Upload at least two datasets "
            "for a meaningful comparison."
        )

        return

    st.success(
        f"✅ {len(uploaded_files)} dataset(s) uploaded."
    )

    st.divider()

    # ========================================================
    # PROCESS
    # ========================================================

    if st.button(
        "🚀 Run Multi-Dataset Experiment",
        type="primary",
        width="stretch"
    ):

        results = []

        progress = st.progress(0)

        status = st.empty()

        total = len(uploaded_files)

        for index, file in enumerate(
            uploaded_files
        ):

            status.write(
                f"Processing **{file.name}**..."
            )

            result = process_dataset(
                file=file,
                dataset_name=file.name,
                k=k
            )

            results.append(
                result
            )

            progress.progress(
                (index + 1) / total
            )

        status.success(
            "All datasets processed successfully."
        )

        progress.empty()

        # ----------------------------------------------------
        # DATAFRAME
        # ----------------------------------------------------

        results_df = pd.DataFrame(
            results
        )

        st.session_state[
            "multi_dataset_results"
        ] = results_df

    # ========================================================
    # DISPLAY RESULTS
    # ========================================================

    if (
        "multi_dataset_results"
        not in st.session_state
    ):

        return

    results_df = st.session_state[
        "multi_dataset_results"
    ]

    st.divider()

    st.subheader(
        "📊 Experimental Comparison"
    )

    st.dataframe(
        results_df,
        width="stretch",
        hide_index=True
    )

    # ========================================================
    # SUMMARY
    # ========================================================

    completed = results_df[
        results_df["Status"] == "Completed"
    ]

    if completed.empty:
        return

    st.divider()

    st.subheader(
        "📈 Experimental Summary"
    )

    c1, c2, c3 = st.columns(3)

    with c1:

        st.metric(
            "Datasets Tested",
            len(completed)
        )

    with c2:

        avg_before = completed[
            "Quality Before (%)"
        ].mean()

        st.metric(
            "Average Quality Before",
            f"{avg_before:.2f}%"
        )

    with c3:

        avg_after = completed[
            "Quality After (%)"
        ].mean()

        st.metric(
            "Average Quality After",
            f"{avg_after:.2f}%"
        )

    # ========================================================
    # QUALITY IMPROVEMENT
    # ========================================================

    st.subheader(
        "📊 Quality Improvement by Dataset"
    )

    chart_data = completed[
        [
            "Dataset",
            "Quality Before (%)",
            "Quality After (%)"
        ]
    ].copy()

    chart_data = chart_data.set_index(
        "Dataset"
    )

    st.bar_chart(
        chart_data
    )

    # ========================================================
    # ANOMALY COMPARISON
    # ========================================================

    st.subheader(
        "🔍 Ensemble Anomaly Comparison"
    )

    anomaly_chart = completed[
        [
            "Dataset",
            "Ensemble Anomalies"
        ]
    ].copy()

    anomaly_chart = anomaly_chart.set_index(
        "Dataset"
    )

    st.bar_chart(
        anomaly_chart
    )

    # ========================================================
    # DOWNLOAD RESULTS
    # ========================================================

    st.divider()

    csv_data = results_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download Experimental Results",
        data=csv_data,
        file_name="multi_dataset_experiment_results.csv",
        mime="text/csv",
        width="stretch"
    )

    # ========================================================
    # RESEARCH NOTE
    # ========================================================

    st.divider()

    st.subheader(
        "📝 Research Interpretation"
    )

    st.write(
        """
        The multi-dataset experiment evaluates the proposed
        data-cleaning framework across datasets with different
        sizes, structures and data-quality characteristics.

        The comparison includes missing-value reduction,
        duplicate detection, data-quality scores and ensemble
        anomaly detection results.

        These results can be used to support the generalization
        analysis of the proposed framework.
        """
    )


# ============================================================
# DIRECT EXECUTION
# ============================================================

if __name__ == "__main__":
    show()