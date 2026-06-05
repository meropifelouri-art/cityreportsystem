import streamlit as st
import pandas as pd
from app.repository import Repository

st.set_page_config(layout="wide")

db = Repository()
st.title("CityReport - Admin Dashboard")

# fetch all reports once, put them in a DataFrame
reports = db.get_reports()
df = pd.DataFrame(reports)

# Sidebar filters (same idea as st_30_pandas.py)
st.sidebar.header("Filters")

# build options from the data itself
categories = ["All"] + sorted(df["category_id"].unique().tolist())
statuses = ["All"] + sorted(df["status_id"].unique().tolist())

selected_category = st.sidebar.selectbox("Category", categories)
selected_status = st.sidebar.selectbox("Status", statuses)

# filter the DataFrame (like the professor filters df in st_30)
df_filtered = df.copy()
if selected_category != "All":
    df_filtered = df_filtered[df_filtered["category_id"] == selected_category]
if selected_status != "All":
    df_filtered = df_filtered[df_filtered["status_id"] == selected_status]

# Show results
st.write(f"Showing {len(df_filtered)} reports")
st.dataframe(df_filtered, use_container_width=True)

# --- Change the status of a report ---
st.subheader("Change report status")

# only show this section if there are reports to work with
if len(df) > 0:
    # 1) pick which report to update (by ticket_id)
    ticket_ids = df["ticket_id"].tolist()
    selected_ticket = st.selectbox("Select report (ticket id)", ticket_ids)

    # 2) pick the new status (fill the dropdown from the database)
    statuses = db.get_statuses()
    status_ids = [s["status_id"] for s in statuses]
    new_status = st.selectbox("New status", status_ids)

    # 3) apply the change when the button is pressed
    if st.button("Update status"):
        result = db.update_report(selected_ticket, {"status_id": new_status})
        if result is not None:
            st.success(f"Report {selected_ticket} updated to {new_status}")
        else:
            st.error("Could not update the report")
else:
    st.info("No reports to update.")

# --- Show a report's photo ---
st.subheader("View report photo")

if len(df) > 0:
    # pick which report's photo to view
    photo_ticket = st.selectbox(
        "Select report to view its photo", df["ticket_id"].tolist(), key="photo_select"
    )

    # find that report's row in the DataFrame
    report_row = df[df["ticket_id"] == photo_ticket].iloc[0]
    photo_path = report_row["photo_path"]

    # show the photo if there is one, otherwise inform the user
    if photo_path:
        st.image(photo_path, caption=f"Photo for {photo_ticket}", width=400)
    else:
        st.info("This report has no photo.")
else:
    st.info("No reports to show.")