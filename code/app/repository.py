import mariadb   
import uuid     

# Database connection settings (same values as compose.yaml)
DATABASE_HOST = "db"  # the name of the database service in docker-compose
DATABASE_PORT = 3306
DATABASE_USER = "city_admin"
DATABASE_PASSWORD = "password"
DATABASE_NAME = "cityreport"


class Repository:

    def get_connection(self):
        # Open and return database connection
        # If the connection fails, print the error and return None
        try:
            conn = mariadb.connect(
                host=DATABASE_HOST,
                port=DATABASE_PORT,
                user=DATABASE_USER,
                password=DATABASE_PASSWORD,
                database=DATABASE_NAME,
            )
            return conn
        except mariadb.Error as err:
            print(f"Error connecting to MariaDB: {err}")
            return None

    #  CATEGORIES
    def get_categories(self):
        conn = self.get_connection()
        if conn is None:    # connection failed
            return []       # return empty
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Category")   # ask for every category
            return cursor.fetchall()    # return all rows
        except mariadb.Error as err:
            print(f"Error getting categories: {err}")
            return []
        finally:
            cursor.close()  
            conn.close()

    #  STATUSES
    def get_statuses(self):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Status")
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting statuses: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    #  REPORTS - CREATE
    def add_report(self, title, description, category_id, latitude, longitude, photo_path=None):
        conn = self.get_connection()
        if conn is None:
            return None
        cursor = conn.cursor()
        ticket_id = str(uuid.uuid4())   # the system creates the ticket id
        try:
            # the citizen sends only title/description/category/coordinates/optional photo, the system adds the ticket id and the default status
            # we set the starting status to 'STAT-01' (Registered)
            cursor.execute(
                "INSERT INTO Report (ticket_id, title, description, category_id, status_id, latitude, longitude, photo_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (ticket_id, title, description, category_id, "STAT-01", latitude, longitude, photo_path),
            )
            conn.commit()    # save the new row permanently
            return ticket_id       # return the ticket id to the citizen
        except mariadb.Error as err:
            conn.rollback()    # undo the change if something failed
            print(f"Error adding report: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    #  REPORTS - READ
    def get_reports(self):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Report ORDER BY created_at DESC")  # newest first
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting reports: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_reports_by_category(self, category_id):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            # return ALL reports in this category (not just the first one)
            cursor.execute("SELECT * FROM Report WHERE category_id = ?", (category_id,))
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting reports by category: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_reports_by_status(self, status_id):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Report WHERE status_id = ?", (status_id,))
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting reports by status: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_report_by_ticket(self, ticket_id):
        conn = self.get_connection()
        if conn is None:
            return None
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Report WHERE ticket_id = ?", (ticket_id,))
            return cursor.fetchone()    # only one (ticket_id is unique)
        except mariadb.Error as err:
            print(f"Error getting report by ticket: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def get_reports_by_date(self, date):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Report WHERE DATE(created_at) = ?", (date,))
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting reports by date: {err}")
            return []
        finally:
            cursor.close()
            conn.close()

    #  REPORTS - UPDATE
    def update_report(self, ticket_id, data):
        conn = self.get_connection()
        if conn is None:
            return None
        cursor = conn.cursor(dictionary=True)
        try:
            # read the current report so we can keep the fields that were not sent
            cursor.execute("SELECT * FROM Report WHERE ticket_id = ?", (ticket_id,))
            report = cursor.fetchone()
            if report is None:
                return None   # no report with that ticket id

            # for each field: use the new value if sent, otherwise keep the old one
            title = data.get("title", report["title"])
            description = data.get("description", report["description"])
            category_id = data.get("category_id", report["category_id"])
            status_id = data.get("status_id", report["status_id"])

            # write the updated values back
            cursor.execute(
                "UPDATE Report SET title = ?, description = ?, category_id = ?, status_id = ? WHERE ticket_id = ?",
                (title, description, category_id, status_id, ticket_id),
            )
            conn.commit()
            return ticket_id
        except mariadb.Error as err:
            conn.rollback()
            print(f"Error updating report: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    # COMMENTS 
    def add_comment(self, ticket_id, author_type_id, content):
        conn = self.get_connection()
        if conn is None:
            return None
        cursor = conn.cursor()
        try:
            # comments link to the report's internal id, so find it from the ticket id
            cursor.execute("SELECT id FROM Report WHERE ticket_id = ?", (ticket_id,))
            report = cursor.fetchone()
            if report is None:
                return None   # report not found
            report_id = report[0]    # the internal numeric id
            cursor.execute(
                "INSERT INTO Comment (report_id, author_type_id, content) VALUES (?, ?, ?)",
                (report_id, author_type_id, content),
            )
            conn.commit()
            return cursor.lastrowid   # the auto-generated comment id
        except mariadb.Error as err:
            conn.rollback()
            print(f"Error adding comment: {err}")
            return None
        finally:
            cursor.close()
            conn.close()

    def get_comments(self, ticket_id):
        conn = self.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            # find the report's internal id from the ticket id
            cursor.execute("SELECT id FROM Report WHERE ticket_id = ?", (ticket_id,))
            report = cursor.fetchone()
            if report is None:
                return []    # no such report, no comments
            # then get all comments that belong to that report
            cursor.execute("SELECT * FROM Comment WHERE report_id = ?", (report["id"],))
            return cursor.fetchall()
        except mariadb.Error as err:
            print(f"Error getting comments: {err}")
            return []
        finally:
            cursor.close()
            conn.close() 




      

    