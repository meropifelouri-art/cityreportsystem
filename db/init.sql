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

/* 
   sample reports so the system is populated on first startup.
   title/description/category, a variety of statuses and dates,
   and resolved_at filled in for the resolved ones.
 */
INSERT INTO Report
    (ticket_id, title, description, category_id, status_id, latitude, longitude, created_at, resolved_at, photo_path)
VALUES
('a1f4c2d0-1111-4a01-9b01-000000000001', 'Pothole in the roadway', 'There is a deep pothole that is dangerous for vehicles and motorcycles.', 'CAT-01', 'STAT-03', 37.983800, 23.727500, '2026-01-12 09:20:00', '2026-01-18 14:00:00', '/app/uploads/photo1.jpg'),
('a1f4c2d0-1111-4a01-9b01-000000000002', 'Cracked road surface', 'The asphalt is badly cracked and the damage keeps getting worse.', 'CAT-01', 'STAT-01', 37.979200, 23.731000, '2026-01-21 11:05:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000003', 'Burnt out street light', 'The street light has not worked for days and the road is very dark at night.', 'CAT-02', 'STAT-02', 37.986500, 23.722800, '2026-01-28 18:40:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000004', 'Flickering street lamp', 'The lamp flickers constantly and barely lights the area.', 'CAT-02', 'STAT-03', 37.975400, 23.735900, '2026-02-02 20:15:00', '2026-02-06 10:30:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000005', 'Overflowing garbage bin', 'The bin is overflowing and the rubbish has spread onto the pavement.', 'CAT-03', 'STAT-01', 37.981900, 23.728700, '2026-02-09 08:50:00', NULL, '/app/uploads/photo2.jpg'),
('a1f4c2d0-1111-4a01-9b01-000000000006', 'Illegal dumping of waste', 'Someone left old furniture and bags of garbage on the street corner.', 'CAT-03', 'STAT-04', 37.988100, 23.719400, '2026-02-16 16:10:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000007', 'Water leak on the pavement', 'Water has been running from a broken pipe since this morning.', 'CAT-04', 'STAT-02', 37.977600, 23.733300, '2026-02-24 07:30:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000008', 'Burst water pipe', 'A pipe has burst and the street is starting to flood.', 'CAT-04', 'STAT-03', 37.984500, 23.725100, '2026-03-02 13:25:00', '2026-03-03 09:00:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000009', 'Fallen tree branch', 'A large branch fell and is blocking the pedestrian passage.', 'CAT-05', 'STAT-01', 37.972800, 23.738200, '2026-03-08 10:00:00', NULL, '/app/uploads/photo3.jpg'),
('a1f4c2d0-1111-4a01-9b01-000000000010', 'Overgrown vegetation', 'The bushes have grown over the sidewalk and block the way for pedestrians.', 'CAT-05', 'STAT-03', 37.980300, 23.730600, '2026-03-15 12:45:00', '2026-03-23 11:20:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000011', 'Pothole near the bus stop', 'A pothole next to the bus stop makes boarding difficult and unsafe.', 'CAT-01', 'STAT-02', 37.985900, 23.723900, '2026-03-21 09:10:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000012', 'Dark pedestrian crossing', 'The crossing is unlit and pedestrians are hard to see at night.', 'CAT-02', 'STAT-01', 37.978100, 23.736700, '2026-03-29 19:55:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000013', 'Litter in the square', 'The central square is covered in litter after the weekend.', 'CAT-03', 'STAT-03', 37.982700, 23.726200, '2026-04-04 08:05:00', '2026-04-06 15:40:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000014', 'Low water pressure', 'The water pressure in the area has been very low for two days.', 'CAT-04', 'STAT-01', 37.974900, 23.732000, '2026-04-11 17:30:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000015', 'Damaged park bench', 'A bench in the park is broken and could injure someone.', 'CAT-05', 'STAT-02', 37.987400, 23.721100, '2026-04-18 10:35:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000016', 'Repeated potholes on the avenue', 'Several potholes have appeared along the avenue after the rain.', 'CAT-01', 'STAT-04', 37.976200, 23.734800, '2026-04-25 09:00:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000017', 'Garbage truck missed the street', 'The garbage was not collected this week and the bins are full.', 'CAT-03', 'STAT-02', 37.983100, 23.729900, '2026-05-02 07:45:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000018', 'Street light left on all day', 'A street light stays on during the day, wasting energy.', 'CAT-02', 'STAT-03', 37.979800, 23.724300, '2026-05-08 11:15:00', '2026-05-10 16:00:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000019', 'Blocked storm drain', 'The storm drain is blocked and water gathers after the rain.', 'CAT-04', 'STAT-01', 37.981200, 23.737100, '2026-05-14 14:20:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000020', 'Dead tree on the sidewalk', 'A dead tree is leaning over the sidewalk and looks unstable.', 'CAT-05', 'STAT-02', 37.973500, 23.726900, '2026-05-19 09:30:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000021', 'Faded road markings', 'The lane markings have faded and are barely visible to drivers.', 'CAT-01', 'STAT-01', 37.986900, 23.733700, '2026-05-25 13:10:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000022', 'Broken glass on the path', 'There is broken glass scattered along the walking path.', 'CAT-03', 'STAT-03', 37.977000, 23.722000, '2026-05-30 08:40:00', '2026-06-02 12:15:00', NULL),
('a1f4c2d0-1111-4a01-9b01-000000000023', 'Leaking fire hydrant', 'A fire hydrant is leaking water continuously onto the road.', 'CAT-04', 'STAT-02', 37.984900, 23.738900, '2026-06-04 16:50:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000024', 'Damaged playground equipment', 'A swing in the playground is broken and unsafe for children.', 'CAT-05', 'STAT-01', 37.980700, 23.720500, '2026-06-09 10:05:00', NULL, NULL),
('a1f4c2d0-1111-4a01-9b01-000000000025', 'Pothole flooding when it rains', 'A large pothole fills with water and splashes pedestrians when it rains.', 'CAT-01', 'STAT-03', 37.975900, 23.731800, '2026-06-13 11:40:00', '2026-06-16 09:50:00', NULL);

/* ---------------------------------------------------------------------------
   sample comments, showing communication between citizens
   and administrators. report_id values match the order of the reports above.
--------------------------------------------------------------------------- */
INSERT INTO Comment (report_id, author_type_id, content, created_at) VALUES
(1, 'admin', 'The repair crew has completed the work at this location.', '2026-01-18 14:05:00'),
(1, 'citizen', 'Thank you, the pothole was finally repaired.', '2026-01-18 15:00:00'),
(3, 'admin', 'A technician has been scheduled to inspect the street light.', '2026-01-29 09:00:00'),
(7, 'citizen', 'The water is still running, please prioritize this.', '2026-02-25 08:00:00'),
(13, 'admin', 'The square was cleaned by the morning crew.', '2026-04-06 15:45:00'),
(16, 'admin', 'This report was rejected because it duplicates an existing one.', '2026-04-26 10:30:00');