import os
from werkzeug.utils import secure_filename
from flask import request, jsonify
from app import server
from app.repository import Repository

# Initialize the database repository instance to handle database operations
db = Repository()

# Define the directory where uploaded images will be stored inside the container
UPLOAD_FOLDER = '/app/uploads'

# Ensure the upload directory exists upon startup, creating it if necessary to prevent FileNotFoundError
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Define the endpoint for citizens to submit a new report via HTTP POST
@server.route("/reports", methods=["POST"])
def create_report():
    # Extract text fields from the multipart/form-data request body
    title = request.form.get("title")
    description = request.form.get("description")
    category_id = request.form.get("category_id")
    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")

    # Validate that all mandatory fields have been provided by the user
    if not title or not description or not category_id or not latitude or not longitude:
        return jsonify({"error": "Missing required fields"}), 400

    # Initialize photo_path as None in case the user does not upload an image
    photo_path = None

    # Check if the request contains a file part named 'photo'
    if 'photo' in request.files:
        file = request.files['photo']
        
        # Verify that the user actually selected a file before submitting the form
        if file.filename != '':
            # Sanitize the filename to prevent directory traversal attacks
            filename = secure_filename(file.filename)
            
            # Construct the absolute file path where the image will be saved
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            # Save the binary file permanently to the server's filesystem
            file.save(filepath)
            
            # Store the path to save it later as a reference in the database
            photo_path = filepath

    # Execute the database insertion process with the collected and validated data
    ticket_id = db.add_report(
        title=title,
        description=description,
        category_id=category_id,
        latitude=latitude,
        longitude=longitude,
        photo_path=photo_path,
    )

    # Handle potential database insertion failures
    if ticket_id is None:
        return jsonify({"error": "Could not create report"}), 500

    # Return a successful HTTP 201 response containing the uniquely generated ticket ID
    return jsonify({
        "message": "The report was successfully submitted",
        "ticket_id": ticket_id,
    }), 201

# --2-- Listen for GET requests at /reports (search / filter / list reports).
@server.route("/reports", methods=["GET"])
def list_reports():
    # Read the optional filter criteria from the URL query string.
    # e.g. /reports?category_id=CAT-01  -> category_id = "CAT-01"
    # If a parameter was not sent, .get() returns None.
    category_id = request.args.get("category_id")
    status_id = request.args.get("status_id")
    date = request.args.get("date")

    # check which repository function to call, based on which filter was sent.
    if category_id:
        reports = db.get_reports_by_category(category_id)
    elif status_id:
        reports = db.get_reports_by_status(status_id)
    elif date:
        reports = db.get_reports_by_date(date)
    else:
        # No filter given so return all reports (newest first).
        reports = db.get_reports()

    # return the list as JSON with status 200 (even if it is empty).
    return jsonify(reports), 200

# --3-- Listen for GET requests at /reports/<ticket_id> (view 1 specific report, ticket_id is unique).
@server.route("/reports/<ticket_id>", methods=["GET"])
def get_report(ticket_id):
    # The ticket_id comes straight from the URL path 
    report = db.get_report_by_ticket(ticket_id)

    # If no report has this ticket id, the repository returned None.
    if report is None:
        return jsonify({"error": "Report not found"}), 404

    # if its found, return the report as JSON with status 200.
    return jsonify(report), 200

# --4-- Listen for PUT requests at /reports/<ticket_id> (update an existing report).
@server.route("/reports/<ticket_id>", methods=["PUT"])
def update_report(ticket_id):
    # 1) The ticket_id comes from the URL (which report to update).
    # 2) The new values come from the JSON body (what to change).
    data = request.get_json()

    # If no JSON body was sent, there is nothing to update.
    if data is None:
        return jsonify({"error": "Missing JSON body"}), 400
    
    # Only allow certain fields to be updated. Ignore any other fields sent.
    allowed_fields = ["title", "description", "category_id"]
    citizen_data = {key: data[key] for key in allowed_fields if key in data}

    # Call the repository. It keeps old values for fields not sent,
    # and returns the ticket_id on success, or None if the report was not found.
    result = db.update_report(ticket_id, citizen_data)

    # If None, no report has this ticket id.
    if result is None:
        return jsonify({"error": "Report not found"}), 404

    # Success: the report was updated.
    return jsonify({
        "message": "The report was successfully updated",
        "ticket_id": ticket_id,
    }), 200

# --5-- Listen for POST at /reports/<ticket_id>/comments (add a comment to a report).
@server.route("/reports/<ticket_id>/comments", methods=["POST"])
def add_comment(ticket_id):
    # The ticket_id comes from the URL (which report the comment belongs to).
    data = request.get_json()

    # The comment text is required.
    if data is None or not data.get("content"):
        return jsonify({"error": "Missing comment content"}), 400

    # The author is ALWAYS "citizen" here, because this is the public API.
    # The citizen does not choose it 
    comment_id = db.add_comment(ticket_id, "citizen", data.get("content"))

    # If None, no report has this ticket id, so the comment could not be attached.
    if comment_id is None:
        return jsonify({"error": "Report not found"}), 404

    # Success: return the new comment id.
    return jsonify({
        "message": "The comment was successfully added",
        "comment_id": comment_id,
    }), 201

# --6-- Listen for GET at /reports/<ticket_id>/comments (view all comments of a report)
@server.route("/reports/<ticket_id>/comments", methods=["GET"])
def get_comments(ticket_id):

    # first check if the report exists, so we can return a clear 404 if not 
    report = db.get_report_by_ticket(ticket_id)
    if report is None:
        return jsonify({"error": "Report not found"}), 404

    # Ask the repository for all comments that belong to this report
    comments = db.get_comments(ticket_id)
    
    # Return the list as JSON with status 200 (even if it is empty).
    return jsonify(comments), 200