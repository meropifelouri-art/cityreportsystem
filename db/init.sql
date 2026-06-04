/* Create Category table to store predefined problem categories */
CREATE TABLE Category (
    category_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);

/* Create Status table to store problem resolution statuses */
CREATE TABLE Status (
    status_id VARCHAR(50) PRIMARY KEY,
    description VARCHAR(100) NOT NULL
);

/* Lookup table for user roles (Authorization source) */
CREATE TABLE AuthorType (
    type_id VARCHAR(20) PRIMARY KEY,
    description VARCHAR(50) NOT NULL
);

/* Create the main Report table for city problems */
CREATE TABLE Report (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id VARCHAR(100) UNIQUE NOT NULL, /* Public alphanumeric ID */
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category_id VARCHAR(50) NOT NULL,
    status_id VARCHAR(50) NOT NULL,
    /*latitude: Range -90 to 90. 6 decimals provide the desired map precision.*/ 
    latitude DECIMAL(8,6) NOT NULL,
    /* longitude: Range -180 to 180. 6 decimals provide the desired map precision.*/
    longitude DECIMAL(9,6) NOT NULL,
    
    /* Audit trail */
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    resolved_at DATETIME NULL, /* Set via API upon resolution */
    
    photo_path VARCHAR(500) NULL, /* Optional image path */
    
    FOREIGN KEY (category_id) REFERENCES Category(category_id),
    FOREIGN KEY (status_id) REFERENCES Status(status_id)
);

/* Communication history between users and admins */
CREATE TABLE Comment (
    comment_id INT AUTO_INCREMENT PRIMARY KEY,
    report_id INT NOT NULL,
    author_type_id VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    /* Auto-delete comments if the report is deleted */
    FOREIGN KEY (report_id) REFERENCES Report(id) ON DELETE CASCADE,
    FOREIGN KEY (author_type_id) REFERENCES AuthorType(type_id)
);

/* Insert initial categories */
INSERT INTO Category (category_id, name) VALUES 
('CAT-01', 'Roadwork'),
('CAT-02', 'Lighting'),
('CAT-03', 'Cleanliness'),
('CAT-04', 'Water Supply'),
('CAT-05', 'Greenery');

/* Insert initial statuses */
INSERT INTO Status (status_id, description) VALUES 
('STAT-01', 'Registered'),
('STAT-02', 'In Progress'),
('STAT-03', 'Resolved'),
('STAT-04', 'Rejected');

/* Insert initial author types */
INSERT INTO AuthorType (type_id, description) VALUES 
('citizen', 'Citizen user'),
('admin', 'Administrative user');