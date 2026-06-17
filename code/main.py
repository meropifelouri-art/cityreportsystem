from app import server  # bring in the Flask app created in __init__.py

if __name__ == "__main__":
    # start the development server on port 5000
    server.run(debug=True, host="0.0.0.0", port=5000)
