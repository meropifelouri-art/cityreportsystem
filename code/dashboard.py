import streamlit as st                       # Streamlit for the web dashboard UI
import pandas as pd                          # pandas for holding and filtering the data
import plotly.express as px                  # plotly for the analytics charts (allowed by the assignment)
import requests                              # requests for calling the external APIs and the AI service
import datetime                              # datetime for converting sunrise/sunset timestamps
from app.repository import Repository        # the shared data access layer (same one the REST API uses)

# ------------------------------------------------------------------
# API keys: replace the placeholders below with your own keys.
#   - Groq key: get it for free at https://groq.com
#   - OpenWeatherMap key: get it for free at https://openweathermap.org
# ------------------------------------------------------------------
GROQ_API_KEY = "YOUR_GROQ_API_KEY"
OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_API_KEY"

# Make the page use the full width of the browser (like the professor's st_40_rest.py).
st.set_page_config(page_title="CityReport Admin Dashboard", layout="wide")

# Create the repository once. The dashboard talks DIRECTLY to the database through it,
# not through the REST API (as required for the admin dashboard).
db = Repository()


# Load all reports once and keep them in a DataFrame.
# Cached for 60 seconds so we do not hit the database on every interaction.
@st.cache_data(ttl=60)
def load_data():
    reports = db.get_reports()
    df = pd.DataFrame(reports)
    if df.empty:
        return df
    # Convert the date columns to real datetime values so they sort and compute correctly.
    for col in ("created_at", "resolved_at", "updated_at"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    # Compute resolution time in hours, only for reports that have been resolved.
    if "created_at" in df.columns and "resolved_at" in df.columns:
        df["resolution_hours"] = (
            (df["resolved_at"] - df["created_at"]).dt.total_seconds() / 3600
        ).where(df["resolved_at"].notna())
    return df


# Send a problem description to the Groq AI and return its advice.
def ask_ai(problem):
    url = "https://api.groq.com/openai/v1/chat/completions"
    system_instruction = (
        "You are a support system. For each problem described by the user, "
        "return: 1) Problem Category, 2) Priority (Low/Medium/High), "
        "3) Brief suggested resolution actions."
    )
    data = {
        "model": "llama3-70b-8192",
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": problem},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {GROQ_API_KEY}",
    }
    try:
        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()
        answer = response.json()
        return answer["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error communicating with AI: {e}"


df = load_data()

# ---------------- Sidebar filters ----------------
st.sidebar.title("CityReport")
st.sidebar.caption("Admin Dashboard")
st.sidebar.header("Filters")

if not df.empty:
    # Build the filter options from the data itself: "All" plus the real values.
    selected_category = st.sidebar.selectbox(
        "Category", ["All"] + sorted(df["category_id"].dropna().unique().tolist())
    )
    selected_status = st.sidebar.selectbox(
        "Status", ["All"] + sorted(df["status_id"].dropna().unique().tolist())
    )

    # Filter the DataFrame based on the chosen options
    # (same pandas filtering idea as the professor's st_30_pandas.py).
    df_copy = df.copy()
    if selected_category != "All":
        df_copy = df_copy[df_copy["category_id"] == selected_category]
    if selected_status != "All":
        df_copy = df_copy[df_copy["status_id"] == selected_status]
else:
    df_copy = df.copy()

# ---------------- Header ----------------
st.title("CityReport - Admin Dashboard")

# ---------------- Tabs ----------------
# Five tabs split the dashboard into clear sections (like the professor's st_08_tabs.py).
tab_reports, tab_manage, tab_analytics, tab_apis, tab_ai = st.tabs(
    ["Reports", "Manage", "Analytics", "External APIs", "AI Assistant"]
)

# ===================================================================
# TAB 1 - REPORTS TABLE + PHOTO VIEWER
# ===================================================================
with tab_reports:
    st.subheader(f"Showing {len(df_copy)} reports")

    if df_copy.empty:
        st.info("No reports match the current filters.")
    else:
        # Show all (filtered) reports as a table.
        st.dataframe(df_copy, use_container_width=True, height=420)

        # Photo viewer: pick a report and show its photo if it has one.
        st.subheader("View report photo")
        photo_ticket = st.selectbox(
            "Select report", df_copy["ticket_id"].tolist(), key="photo_select"
        )
        row = df_copy[df_copy["ticket_id"] == photo_ticket].iloc[0]
        photo_path = row.get("photo_path")
        if photo_path:
            st.image(photo_path, caption=f"Photo for {photo_ticket}", width=420)
        else:
            st.info("This report has no photo.")

# ===================================================================
# TAB 2 - MANAGE (change status, add comment)
# ===================================================================
with tab_manage:
    if df.empty:
        st.info("No reports available.")
    else:
        st.subheader("Update report")

        # Pick which report to manage (by its ticket id).
        selected_ticket = st.selectbox(
            "Select report (ticket ID)", df["ticket_id"].tolist(), key="manage_ticket"
        )
        report_row = df[df["ticket_id"] == selected_ticket].iloc[0]

        # Show the current details of the selected report.
        with st.expander("Current report details", expanded=True):
            detail_cols = [
                c
                for c in [
                    "ticket_id", "title", "category_id", "status_id",
                    "description", "created_at", "updated_at", "resolved_at",
                    "photo_path",
                ]
                if c in report_row.index
            ]
            st.table(report_row[detail_cols].rename("Value").to_frame())

        # Two columns: status change on the left, comment on the right.
        col_left, col_right = st.columns(2)

        # --- Change the status ---
        with col_left:
            st.subheader("Status change")
            statuses_list = db.get_statuses()
            status_ids = [s["status_id"] for s in statuses_list]
            current_status = report_row["status_id"]
            # Pre-select the report's current status in the dropdown.
            current_idx = (
                status_ids.index(current_status)
                if current_status in status_ids
                else 0
            )
            new_status = st.selectbox("New status", status_ids, index=current_idx)

            if st.button("Update status", use_container_width=True):
                if current_status == new_status:
                    st.warning("This is already the current status. Pick a different one.")
                else:
                    result = db.update_report(selected_ticket, {"status_id": new_status})
                    if result is not None:
                        st.success(f"Status updated from {current_status} to {new_status}.")
                        st.cache_data.clear()   # refresh the cached data
                    else:
                        st.error("The report could not be updated.")

        # --- Add a comment ---
        with col_right:
            st.subheader("Add comment")
            comment = st.text_area(
                "Write a comment", height=140, placeholder="Add a comment..."
            )
            if st.button("Save comment", use_container_width=True):
                if comment.strip():
                    # The admin is always the author here (this dashboard is admin-only).
                    result = db.add_comment(selected_ticket, "admin", comment)
                    if result is not None:
                        st.success("Comment saved successfully.")
                        st.cache_data.clear()
                    else:
                        st.error("Comment could not be saved.")
                else:
                    st.warning("Please enter a comment before saving.")

# ===================================================================
# TAB 3 - ANALYTICS (statistics and charts)
# ===================================================================
with tab_analytics:
    if df_copy.empty:
        st.info("No data to analyse. Adjust the sidebar filters.")
    else:
        # ---- Distribution by category (bar) and by status (pie) ----
        st.subheader("Distribution of reports")
        col1, col2 = st.columns(2)

        with col1:
            # Count how many reports fall in each category.
            category_counts = df_copy["category_id"].value_counts().reset_index()
            category_counts.columns = ["Category", "Count"]
            fig_category = px.bar(
                category_counts, x="Category", y="Count", title="Reports by category"
            )
            st.plotly_chart(fig_category, use_container_width=True)

        with col2:
            # Count how many reports are in each status, shown as a pie.
            status_counts = df_copy["status_id"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            fig_status = px.pie(
                status_counts, names="Status", values="Count", title="Reports by status"
            )
            st.plotly_chart(fig_status, use_container_width=True)

        # ---- Average resolution time per category ----
        st.subheader("Average resolution time")
        if "resolution_hours" in df_copy.columns and df_copy["resolution_hours"].notna().any():
            avg_by_cat = (
                df_copy.groupby("category_id")["resolution_hours"].mean().reset_index()
            )
            avg_by_cat.columns = ["Category", "Avg Hours"]
            fig_res = px.bar(
                avg_by_cat, x="Category", y="Avg Hours",
                title="Average resolution time by category (hours)",
            )
            st.plotly_chart(fig_res, use_container_width=True)
        else:
            st.info("No resolution time data available yet (no resolved reports).")

        # ---- Submission trend over time (by month) ----
        st.subheader("Submission trend")
        if "created_at" in df_copy.columns and df_copy["created_at"].notna().any():
            trend_df = df_copy.copy()
            trend_df["month"] = trend_df["created_at"].dt.to_period("M").astype(str)
            monthly = trend_df.groupby("month").size().reset_index(name="Reports")
            fig_trend = px.line(
                monthly, x="month", y="Reports", markers=True,
                title="Monthly submission trend",
            )
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("No date data available for the trend.")

        # ---- Top categories table ----
        st.subheader("Top issues")
        top_df = df_copy["category_id"].value_counts().reset_index()
        top_df.columns = ["Category", "Reports"]
        st.dataframe(top_df, use_container_width=True, hide_index=True)

        # ---- Geographic heatmap of report locations ----
        st.subheader("Geographic heatmap")
        if "latitude" in df_copy.columns and "longitude" in df_copy.columns:
            map_df = df_copy[["latitude", "longitude"]].dropna()
            if not map_df.empty:
                fig_map = px.density_mapbox(
                    map_df, lat="latitude", lon="longitude",
                    radius=18, zoom=11, mapbox_style="open-street-map",
                    title="Report density map",
                )
                st.plotly_chart(fig_map, use_container_width=True)
            else:
                st.info("No coordinates available for the current filter.")
        else:
            st.info("No coordinate columns found.")

# ===================================================================
# TAB 4 - EXTERNAL APIS (address lookup + weather)
# ===================================================================
with tab_apis:
    # ---- Address lookup using OpenStreetMap Nominatim ----
    st.subheader("Address lookup")
    address = st.text_input("Enter an address")
    if st.button("Search address"):
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": address, "format": "jsonv2", "limit": 1, "accept-language": "en"}
        # Nominatim requires a User-Agent header identifying the application.
        headers = {"User-Agent": "CityReport/1.0"}
        try:
            response = requests.get(url, params=params, headers=headers)
            if response.status_code == 200 and response.json():
                place = response.json()[0]
                st.success(f"Found: {place['display_name']}")
                st.write(f"Latitude: {place['lat']}, Longitude: {place['lon']}")
            else:
                st.error("Location not found.")
        except Exception as e:
            st.error(f"Error contacting the service: {e}")

    st.divider()

    # ---- Weather lookup using OpenWeatherMap ----
    st.subheader("Weather forecast")
    lat = st.text_input("Enter latitude")
    lon = st.text_input("Enter longitude")
    if st.button("Get weather"):
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"}
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                # Convert the sunrise/sunset UNIX timestamps to readable time.
                sunrise = datetime.datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M:%S")
                sunset = datetime.datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M:%S")
                st.write(f"City: {data['name']}")
                st.write(f"Weather: {data['weather'][0]['description'].capitalize()}")
                st.write(f"Temperature: {data['main']['temp']} C")
                st.write(f"Humidity: {data['main']['humidity']} %")
                st.write(f"Wind speed: {data['wind']['speed']} m/s")
                st.write(f"Sunrise: {sunrise} | Sunset: {sunset}")
            else:
                st.error("Could not retrieve weather. Check the coordinates or API key.")
        except Exception as e:
            st.error(f"Error contacting the service: {e}")

# ===================================================================
# TAB 5 - AI ASSISTANT (Groq)
# ===================================================================
with tab_ai:
    st.subheader("AI problem assistant")
    st.write("Describe a problem and the AI suggests a category, priority and actions.")

    problem = st.text_area("Describe the problem", height=140)
    if st.button("Ask AI"):
        if problem.strip():
            with st.spinner("Analyzing..."):
                answer = ask_ai(problem)
            st.write(answer)
        else:
            st.warning("Please describe the problem first.")