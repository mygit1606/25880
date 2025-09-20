-- Drop tables if they exist to start with a clean slate
DROP TABLE IF EXISTS feedback CASCADE;
DROP TABLE IF EXISTS tasks CASCADE;
DROP TABLE IF EXISTS goals CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS managers CASCADE;

-- Create Managers Table
CREATE TABLE managers (
    manager_id SERIAL PRIMARY KEY,
    manager_name VARCHAR(255) NOT NULL,
    manager_email VARCHAR(255) UNIQUE NOT NULL
);
select * from managers;
-- Create Employees Table
CREATE TABLE employees (
    employee_id SERIAL PRIMARY KEY,
    employee_name VARCHAR(255) NOT NULL,
    employee_email VARCHAR(255) UNIQUE NOT NULL,
    manager_id INT REFERENCES managers(manager_id)
);

-- Create Goals Table
-- This table will store the goals set by managers for employees.
CREATE TABLE goals (
    goal_id SERIAL PRIMARY KEY,
    employee_id INT REFERENCES employees(employee_id) ON DELETE CASCADE,
    manager_id INT REFERENCES managers(manager_id) ON DELETE CASCADE,
    goal_description TEXT NOT NULL,
    due_date DATE NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft', 'In Progress', 'Completed', 'Cancelled')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create Tasks Table
-- This table will store tasks that employees create to achieve their goals.
CREATE TABLE tasks (
    task_id SERIAL PRIMARY KEY,
    goal_id INT REFERENCES goals(goal_id) ON DELETE CASCADE,
    task_description TEXT NOT NULL,
    is_approved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create Feedback Table
-- This table stores feedback given by managers on specific goals.
CREATE TABLE feedback (
    feedback_id SERIAL PRIMARY KEY,
    goal_id INT REFERENCES goals(goal_id) ON DELETE CASCADE,
    manager_id INT REFERENCES managers(manager_id) ON DELETE CASCADE,
    feedback_text TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create a trigger function for automated feedback when a goal is completed
CREATE OR REPLACE FUNCTION automated_feedback_on_completion()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'Completed' AND OLD.status != 'Completed' THEN
        INSERT INTO feedback (goal_id, manager_id, feedback_text, created_at)
        VALUES (NEW.goal_id, NEW.manager_id, 'Automated: Well done on completing this goal!', CURRENT_TIMESTAMP);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create a trigger that calls the function
CREATE TRIGGER goal_completion_trigger
AFTER UPDATE ON goals
FOR EACH ROW
EXECUTE FUNCTION automated_feedback_on_completion();


-- Insert Dummy Data

-- Managers
INSERT INTO managers (manager_name, manager_email) VALUES
('Alice Johnson', 'alice.j@example.com'),
('Bob Williams', 'bob.w@example.com');

-- Employees
INSERT INTO employees (employee_name, employee_email, manager_id) VALUES
('Charlie Brown', 'charlie.b@example.com', 1),
('Diana Prince', 'diana.p@example.com', 1),
('Eve Adams', 'eve.a@example.com', 2);

-- Goals
INSERT INTO goals (employee_id, manager_id, goal_description, due_date, status) VALUES
(1, 1, 'Increase Q3 sales by 15%', '2025-09-30', 'In Progress'),
(1, 1, 'Complete project management certification', '2025-11-30', 'Draft'),
(2, 1, 'Develop new marketing campaign for Project X', '2025-10-15', 'Completed'),
(3, 2, 'Onboard 5 new clients by end of year', '2025-12-31', 'In Progress'),
(3, 2, 'Reduce customer support ticket time by 10%', '2025-09-20', 'Cancelled');


-- Tasks
-- Tasks for Charlie's sales goal (goal_id 1)
INSERT INTO tasks (goal_id, task_description, is_approved) VALUES
(1, 'Identify top 20 potential leads', TRUE),
(1, 'Schedule 10 product demos', FALSE),
(1, 'Close at least 5 new deals', TRUE);

-- Tasks for Diana's marketing campaign (goal_id 3)
INSERT INTO tasks (goal_id, task_description, is_approved) VALUES
(3, 'Finalize campaign brief and creative assets', TRUE),
(3, 'Launch social media promotion', TRUE);

-- Tasks for Eve's client onboarding goal (goal_id 4)
INSERT INTO tasks (goal_id, task_description, is_approved) VALUES
(4, 'Create a standardized onboarding checklist', TRUE),
(4, 'Reach out to 10 prospective clients', FALSE);

-- Feedback
INSERT INTO feedback (goal_id, manager_id, feedback_text) VALUES
(1, 1, 'Great start on identifying the leads. Let''s focus on conversion next.'),
(3, 1, 'The campaign was a huge success. Excellent work!'),
(5, 2, 'This goal is cancelled as we are shifting our quarterly focus.');
