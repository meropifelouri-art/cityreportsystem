import streamlit as st # Importation of streamlit library used for applications fast creation, execution and publishing to online data analysis
import pandas as pd # Importation of pandas library used for data management, process and analysis
import plotly.express as px # Importation of the plotly library for creating interactive charts and visual analytics
import requests # Importation of requests library for communication with external REST APIs and AI services
import datetime # Importation of datetime library for time access
from geopy.geocoders import Nominatim # Importation of nominatim library for reverse geocoding operation
from geopy.extra.rate_limiter import RateLimiter # Importation of rateLimiter library for limits usage and excessive requests prevention
from app.repository import Repository # Importation of the created class "Repository" used for database operations

# Definition of API keys for external API services and Groq
OPENWEATHER_API_KEY = "31a5ee49e788bdfd0ed31b775b9aa810"
GROQ_API_KEY = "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"

# Definition of webpage width
st.set_page_config(page_title="CityReport Admin Dashboard", layout="wide")

# Creation of repository for database connection
db = Repository()

#Conversion of geographical coordinates into a district name via OpenStreetMap Nominatim
@st.cache_data
def get_district_from_coords(lat, lon):
    geolocator = Nominatim(user_agent="city_report_app_v1")
    reverse = RateLimiter(geolocator.reverse, min_delay_seconds=1)
    try:
        # Conversion of location for security reason
        location = reverse((float(lat), float(lon)), language='el')
        # Checking that specific location exists.
        if location and 'address' in location.raw:
            addr = location.raw['address']
            return addr.get('city_district') or addr.get('suburb') or addr.get('municipality') or "Unknown"
    except:
    	# Return of error
        return "Error"
    # Return of unknown value
    return "Unknown"

# Loading of all reports once and keeping them in a DataFrame after 60 seconds.
@st.cache_data(ttl=60)
def load_data():
    reports = db.get_reports()
    df = pd.DataFrame(reports)
    if df.empty:
        return df
    # Conversion of the date columns into real datetime values for correct sortation and calculation
    for col in ("created_at", "resolved_at", "updated_at"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    # Calculation of resolution time in hours for resolved reports
    if "created_at" in df.columns and "resolved_at" in df.columns:
        df["resolution_hours"] = (
            (df["resolved_at"] - df["created_at"]).dt.total_seconds() / 3600
        ).where(df["resolved_at"].notna())
    # Creation of dynamic latitude and longitude columns
    lat_col = next((c for c in df.columns if "lat" in c.lower()), None)
    lon_col = next((c for c in df.columns if "lon" in c.lower() or "lng" in c.lower()), None)

    # Checking that latitude and longitude don't exist
    if lat_col and lon_col and "district" not in df.columns:
        # Conversion of coordinate columns into numeric values.
        df[lat_col] = pd.to_numeric(df[lat_col], errors='coerce')
        df[lon_col] = pd.to_numeric(df[lon_col], errors='coerce')
        
        # Calculation of districts based on latitude and longitude
        df["district"] = df.apply(
            lambda row: get_district_from_coords(row[lat_col], row[lon_col]) 
            if pd.notnull(row[lat_col]) and pd.notnull(row[lon_col]) else "Unknown", axis=1
        )
    return df

def ask_ai(problem):
    url = "https://api.groq.com/openai/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are a support system. Return: 1) Problem Category, 2) Priority, 3) Suggested resolution."},
            {"role": "user", "content": problem},
        ],
    }
    
    try:
        # Χρήση του json=payload που προσθέτει αυτόματα το σωστό Content-Type
        response = requests.post(url, json=payload, headers=headers)
        
        # Έλεγχος για σφάλματα HTTP
        response.raise_for_status()
        
        return response.json()["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as http_err:
        return f"HTTP error occurred: {http_err} - Response: {response.text}"
    except Exception as e:
        return f"Error communicating with AI: {e}"

df = load_data() # Loading of all reports and keeping them in a DataFrame

# Definition of title and search filter of navigation line
st.sidebar.title("CityReport")
st.sidebar.caption("Admin Dashboard")
st.sidebar.header("Filters")

if not df.empty:
    # Building of search filter by category
    selected_category = st.sidebar.selectbox(
        "Category", ["All"] + sorted(df["category_id"].dropna().unique().tolist())
    )
    # Building of search filter by status
    selected_status = st.sidebar.selectbox(
        "Status", ["All"] + sorted(df["status_id"].dropna().unique().tolist())
    )
    # Building of search filter by submission date
    if "created_at" in df.columns:
        date_range = st.sidebar.date_input("Date range", value=(df["created_at"].min().date(), df["created_at"].max().date()), min_value=df["created_at"].min().date(), max_value=df["created_at"].max().date())
    else:
        date_range = None

    # Copying of data frame
    df_copy = df.copy()
    # Filling of data frame copy with reports based on selected category
    if selected_category != "All":
        df_copy = df_copy[df_copy["category_id"] == selected_category]
    # Filling of data frame copy with reports based on selected status
    if selected_status != "All":
        df_copy = df_copy[df_copy["status_id"] == selected_status]
    # Filling of data frame copy with reports based on selected date
    if date_range and len(date_range) == 2 and "created_at" in df.columns:
        df_copy = df_copy[
            (df_copy["created_at"].dt.date >= date_range[0]) &
            (df_copy["created_at"].dt.date <= date_range[1])    
        ]
else:
    # Creation of data frame copy
    df_copy = df.copy()

# Definition of header title
st.title("CityReport - Admin Dashboard")

# ---------------- Tabs ----------------
# Definition of subsystems
tab_reports, tab_manage, tab_analytics, tab_apis, tab_ai = st.tabs(
    ["Reports", "Manage", "Analytics", "External APIs", "AI Assistant"]
)

# Definition of reports gathering subsystem
with tab_reports:
    st.subheader(f"Showing {len(df_copy)} reports")
    # Checking that data frame copy is empty
    if df_copy.empty:
        st.info("No reports match the current filters.")
    else:
        # Display of all reports as a table.
        st.dataframe(df_copy, use_container_width=True, height=420)

        # Definition of photograph subheader and report selectbox
        st.subheader("View report photo")
        # Building of search filter by image
        photo_ticket = st.selectbox(
            "Select report", df_copy["ticket_id"].tolist(), key="photo_select"
        )
        row = df_copy[df_copy["ticket_id"] == photo_ticket].iloc[0]
        photo_path = row.get("photo_path")
        #Checking the photograph display when it exists, otherwise appropriate message display 
        if photo_path:
            st.image(photo_path, caption=f"Photo for {photo_ticket}", width=420)
        else:
            st.info("This report has no photo.")

# Definition of reports management subsystem
with tab_manage:
    #Checking of appropriate message display when data frame is empty, otherwise subheader display
    if df.empty:
        st.info("No reports available.")
    else:
        st.subheader("Update report")

        # Filling of data frame copy with report based on ticket id
        selected_ticket = st.selectbox(
            "Select report (ticket ID)", df["ticket_id"].tolist(), key="manage_ticket"
        )
        report_row = df[df["ticket_id"] == selected_ticket].iloc[0]

        # Display of the current details of report based on ticket id.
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
            df_display = report_row[detail_cols].rename("Value").to_frame().reset_index()
            df_display = df_display.rename(columns={"index": "Characteristics"})
            st.table(df_display)

        # Definition of two columns (status change on the left, comment addition on the right)
        col_left, col_right = st.columns(2)

        # Definition of status change section
        with col_left:
            # Display of subheader
            st.subheader("Status change")
            # Retrieval of all reports statuses from the database
            statuses_list = db.get_statuses()
            # Exportation of a report with specific status id
            status_ids = [s["status_id"] for s in statuses_list]
            # Getting of selected report current status.
            current_status = report_row["status_id"]
            # Preselection of the report's current status in the dropdown.
            current_idx = (
                status_ids.index(current_status)
                if current_status in status_ids
                else 0
            )
            # Creation of dropdown menu for specific status selections
            new_status = st.selectbox("New status", status_ids, index=current_idx)
            # Display of appropriate message, after button pressing 
            if st.button("Update status", use_container_width=True):
                if current_status == new_status:
                    st.warning("This is already the current status. Pick a different one.")
                else:
                    # Updating of report status change
                    result = db.update_report(selected_ticket, {"status_id": new_status})
                    if result is not None:
                        st.success(f"Status updated from {current_status} to {new_status}.")
                        load_data.clear() # Clear only the database cache to fetch fresh reports and protect OpenStreetMap API limits
                    else:
                        st.error("The report couldn't be updated.")

        # Definition of comment addition section
        with col_right:
            # Display of subheader
            st.subheader("Add comment")
            # Creation of text area for comment addition
            comment = st.text_area(
                "Write a comment", height=140, placeholder="Add a comment..."
            )
            # Display of appropriate message, after button pressing 
            if st.button("Save comment", use_container_width=True):
                # Checking of the comment in text area
                if comment.strip():
                    # Addition of the comment
                    result = db.add_comment(selected_ticket, "admin", comment)
                    if result is not None:
                        st.success("Comment saved successfully.")
                        load_data.clear() # Clear only the database cache to fetch fresh reports and protect OpenStreetMap API limits
                    else:
                        st.error("Comment could not be saved.")
                else:
                    st.warning("Please enter a comment before saving.")

# Definition of reports management subsystem
with tab_analytics:
    # Display of appropriate message, when the data frame copy is empty, otherwise two columns creation
    if df_copy.empty:
        st.info("No data to analyse. Adjust the sidebar filters.")
    else:
        column1, column2 = st.columns(2)
        
        # Definition of reports distribution and frequency diagrams titles
        with column1:
            st.subheader("Frequency of reports")
        with column2:
            st.subheader("Distribution of reports")
            
        r1c1, r1c2 = st.columns(2)
	
	# Definition of reports distribution diagrams section
        with r1c1:
            # Calculation of reports count in each category
            category_counts = df_copy["category_id"].value_counts().reset_index()
            category_counts.columns = ["Category", "Count"]
            # Diagram representation of reports count in each category
            fig_category = px.bar(
                category_counts, x="Category", y="Count", title="Reports by category"
            )
            st.plotly_chart(fig_category, use_container_width=True)
            
            # Calculation of reports count in each status
            status_counts = df_copy["status_id"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            # Diagram representation of reports count in each status
            fig_status = px.bar(
                status_counts, x="Status", y="Count", title="Reports by status"
            )
            st.plotly_chart(fig_status, use_container_width=True)
            
            # Calculation of reports count in each district
            district_counts = df_copy["district"].value_counts().reset_index()
            district_counts.columns = ["District", "Count"]
            # Diagram representation of reports count in each district
            fig_district = px.bar(
                district_counts, x="District", y="Count", title="Reports by district"
            )
            st.plotly_chart(fig_district, use_container_width=True)
	
	# Definition of reports frequencies diagrams section
        with r1c2:
            # Calculation of reports count in each category
            category_counts = df_copy["category_id"].value_counts().reset_index()
            category_counts.columns = ["Category", "Count"]
            # Diagram representation of reports count in each category
            fig_category = px.pie(
                category_counts, names="Category", values="Count", title="Reports by category"
            )
            st.plotly_chart(fig_category, use_container_width=True)
        
            # Calculation of reports count in each status
            status_counts = df_copy["status_id"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            # Diagram representation of reports count in each status
            fig_status = px.pie(
                status_counts, names="Status", values="Count", title="Reports by status"
            )
            st.plotly_chart(fig_status, use_container_width=True)

            # Calculation of reports count in each district
            district_counts = df_copy["district"].value_counts().reset_index()
            district_counts.columns = ["District", "Count"]
            # Diagram representation of reports count in each district
            fig_district = px.pie(
                district_counts, names="District", values="Count", title="Reports by district"
            )
            st.plotly_chart(fig_district, use_container_width=True)

        r2c1, r2c2 = st.columns(2)
	
	# Definition of average resolution time by category section
        with r2c1:
            st.subheader("Average resolution time")
            # Calculation and diagram representation of average resolution time by category
            if "resolution_hours" in df_copy.columns and df_copy["resolution_hours"].notna().any():
                avg_by_cat = (df_copy.groupby("category_id")["resolution_hours"].mean().reset_index())
                avg_by_cat.columns = ["Category", "Avg Hours"]
                fig_res = px.bar(
                    avg_by_cat, x="Category", y="Avg Hours",
                    title="Average resolution time by category (hours)",
                )
                st.plotly_chart(fig_res, use_container_width=True)
            else:
                st.info("No resolution time data available yet (no resolved reports).")

       	# Definition of monthly submission trend section
        with r2c2:
            st.subheader("Submission trend")
            if "created_at" in df_copy.columns and df_copy["created_at"].notna().any():
                # Calculation and diagram representation of average resolution time by category
                trend_df = df_copy.copy()
                # Grouping of the reports by creation month
                trend_df["month"] = trend_df["created_at"].dt.strftime('%Y-%m')
                monthly = trend_df.groupby("month").size().reset_index(name="Reports")
                fig_trend = px.line(monthly, x="month", y="Reports", markers=True, title="Monthly Submission Trend", labels={"Month": "Month", "Reports": "# Reports"})
                st.plotly_chart(fig_trend, use_container_width=True)
            else:
                st.info("No date data available for the trend.")
                
        r3c1, r3c2 = st.columns(2)
        
        # Definition of top problem section 
        with r3c1:
            st.subheader("Top issues")
            # Calculation of reports per category and display of the most frequent ones
            top_df = df_copy["category_id"].value_counts().reset_index()
            top_df.columns = ["Category", "Reports"]
            st.dataframe(top_df, use_container_width=True, hide_index=True)

	# Definition of heatmap problems based on coordinates section 
        with r3c2:
            st.subheader("Geographic heatmap")
            
            # Search for latitude and longitude columns 
            lat_col = next((c for c in df_copy.columns if "lat" in c.lower()), None)
            lon_col = next((c for c in df_copy.columns if "lon" in c.lower() or "lng" in c.lower()), None)

            # Creation of heatmap based on latitude and longitude
            if lat_col and lon_col:
                map_df = df_copy[[lat_col, lon_col]].dropna().rename(columns={lat_col: "lat", lon_col: "lon"})
                if not map_df.empty:
                    fig_map = px.density_mapbox(map_df, lat="lat", lon="lon",radius=18, zoom=11,mapbox_style="carto-positron",title="Report Density Map",color_continuous_scale="YlOrRd",)
                    fig_map.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
                    st.plotly_chart(fig_map, use_container_width=True)
                else:
                    st.info("No valid coordinates available for the current filter.")
            else:
                st.info("No coordinate columns (lat/lon) found — geographic heatmap unavailable.")

# Definition of external API services subsystem
with tab_apis:
    st.subheader("Address lookup")
    # Creation of an input for address entering
    address = st.text_input("Enter an address")
    if st.button("Search address"):
        # Definition of OpenStreetMap Nominatim API endpoint and parameters
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": address, "format": "jsonv2", "limit": 1, "accept-language": "en"}
        # Required User-Agent according to OpenStreetMap Nominatim policy
        headers = {"User-Agent": "CityReport/1.0"}
        try:
            # Verification that the user-agent header is completed according to OpenStreetMap Nominatim policy
            response = requests.get(url, params=params, headers=headers)
            if response.status_code == 200 and response.json():
                # Display of city latitude and longitude
                place = response.json()[0]
                st.success(f"Found: {place['display_name']}")
                st.write(f"Latitude: {place['lat']}, Longitude: {place['lon']}")
            else:
            	# Display of an appropriate error message
                st.error("Location not found.")
        except Exception as e:
            # Display of an appropriate error message
            st.error(f"Error contacting the service: {e}")

    # Separation of two external API services
    st.divider()

    st.subheader("Weather forecast")
    # Creation of an input for latitude and longitude entering
    lat = st.text_input("Enter latitude")
    lon = st.text_input("Enter longitude")
    
    if st.button("Get weather"):
        # Definition of OpenWeatherMap API endpoint and parameters
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"}
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                # Conversion of the sunrise/sunset UNIX timestamps into readable time
                sunrise = datetime.datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M:%S")
                sunset = datetime.datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M:%S")
                # Display of city, weather, temperature, humidity, wind speed, sunrise and sunset
                st.write(f"City: {data['name']}")
                st.write(f"Weather: {data['weather'][0]['description'].capitalize()}")
                st.write(f"Temperature: {data['main']['temp']} C")
                st.write(f"Humidity: {data['main']['humidity']} %")
                st.write(f"Wind speed: {data['wind']['speed']} m/s")
                st.write(f"Sunrise: {sunrise} | Sunset: {sunset}")
            else:
            	# Display of an appropriate error message
                st.error("Could not retrieve weather. Check the coordinates or API key.")
        except Exception as e:
            # Display of an appropriate error message
            st.error(f"Error contacting the service: {e}")

# Definition of AI subsystem
with tab_ai:
    st.subheader("AI problem assistant")
    # Display of an appropriate message for problem description entering
    st.write("Describe a problem and the AI suggests a category, priority and actions.")

    # Creation of text area for problem description entering
    problem = st.text_area("Describe the problem", height=140)
    if st.button("Ask AI"):
        # Checking of the problem description in text area
        if problem.strip():
            with st.spinner("Analyzing..."):
                # Sending of problem description to Groq API
                answer = ask_ai(problem)
            st.write(answer)
        else:
            st.warning("Please describe the problem first.")
