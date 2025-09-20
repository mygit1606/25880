import psycopg2
import psycopg2.extras
from contextlib import contextmanager
import os

# --- Database Connection ---
# Directly enter your PostgreSQL credentials here.
# NOTE: Hardcoding credentials is not recommended for production environments.
DB_NAME = "PMS"
DB_USER = "postgres"
DB_PASSWORD = "Admin@0416" # Replace with your actual password
DB_HOST = "localhost"
DB_PORT = "5432"


DATABASE_URL = f"dbname='{DB_NAME}' user='{DB_USER}' password='{DB_PASSWORD}' host='{DB_HOST}' port='{DB_PORT}'"

@contextmanager
def get_db_connection():
    """Context manager to handle database connections."""
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        yield conn
    except psycopg2.OperationalError as e:
        print(f"Database connection error: {e}")
        raise
    finally:
        if conn:
            conn.close()

def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    """Executes a given SQL query with optional parameters."""
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            try:
                cur.execute(query, params)
                if commit:
                    conn.commit()
                    return None
                if fetch_one:
                    return cur.fetchone()
                if fetch_all:
                    return cur.fetchall()
                return cur.fetchall()
            except psycopg2.Error as e:
                print(f"Database error: {e}")
                conn.rollback()
                return None


# --- CRUD Operations ---

# CREATE
def create_goal(employee_id, manager_id, goal_description, due_date):
    """Creates a new goal."""
    query = """
        INSERT INTO goals (employee_id, manager_id, goal_description, due_date, status)
        VALUES (%s, %s, %s, %s, 'Draft');
    """
    execute_query(query, (employee_id, manager_id, goal_description, due_date), commit=True)

def create_task(goal_id, task_description):
    """Creates a new task for a goal."""
    query = "INSERT INTO tasks (goal_id, task_description) VALUES (%s, %s);"
    execute_query(query, (goal_id, task_description), commit=True)

def create_feedback(goal_id, manager_id, feedback_text):
    """Creates new feedback for a goal."""
    query = "INSERT INTO feedback (goal_id, manager_id, feedback_text) VALUES (%s, %s, %s);"
    execute_query(query, (goal_id, manager_id, feedback_text), commit=True)

def create_employee(employee_name, manager_id):
    """Adds a new employee to the database."""
    query = "INSERT INTO employees (employee_name, manager_id) VALUES (%s, %s);"
    execute_query(query, (employee_name, manager_id), commit=True)


# READ
def get_all_managers():
    """Fetches all managers."""
    return execute_query("SELECT manager_id, manager_name FROM managers ORDER BY manager_name;")

def get_all_employees():
    """Fetches all employees."""
    return execute_query("SELECT employee_id, employee_name FROM employees ORDER BY employee_name;")

def get_employees_by_manager(manager_id):
    """Fetches employees managed by a specific manager."""
    query = "SELECT employee_id, employee_name FROM employees WHERE manager_id = %s ORDER BY employee_name;"
    return execute_query(query, (manager_id,))

def get_goals_by_employee(employee_id):
    """Fetches all goals for a specific employee."""
    query = """
        SELECT g.*, m.manager_name
        FROM goals g
        JOIN managers m ON g.manager_id = m.manager_id
        WHERE g.employee_id = %s
        ORDER BY g.due_date DESC;
    """
    return execute_query(query, (employee_id,))

def get_tasks_by_goal(goal_id):
    """Fetches all tasks for a specific goal."""
    return execute_query("SELECT * FROM tasks WHERE goal_id = %s ORDER BY created_at;", (goal_id,))

def get_feedback_by_goal(goal_id):
    """Fetches all feedback for a specific goal."""
    query = """
        SELECT f.*, m.manager_name
        FROM feedback f
        JOIN managers m ON f.manager_id = m.manager_id
        WHERE f.goal_id = %s
        ORDER BY f.created_at DESC;
    """
    return execute_query(query, (goal_id,))

# UPDATE
def update_goal_status(goal_id, new_status):
    """Updates the status of a goal."""
    query = "UPDATE goals SET status = %s, updated_at = CURRENT_TIMESTAMP WHERE goal_id = %s;"
    execute_query(query, (new_status, goal_id), commit=True)

def approve_task(task_id):
    """Approves a task."""
    query = "UPDATE tasks SET is_approved = TRUE WHERE task_id = %s;"
    execute_query(query, (task_id,), commit=True)

# DELETE
def delete_goal(goal_id):
    """Deletes a goal and its associated tasks and feedback."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute("DELETE FROM feedback WHERE goal_id = %s;", (goal_id,))
                cur.execute("DELETE FROM tasks WHERE goal_id = %s;", (goal_id,))
                cur.execute("DELETE FROM goals WHERE goal_id = %s;", (goal_id,))
                conn.commit()
            except psycopg2.Error as e:
                print(f"Transaction failed: {e}")
                conn.rollback()

def delete_employee(employee_id):
    """Deletes an employee and all their associated data in a single transaction."""
    goals_query = "SELECT goal_id FROM goals WHERE employee_id = %s;"
    goals_to_delete = execute_query(goals_query, (employee_id,))

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            try:
                if goals_to_delete:
                    for goal in goals_to_delete:
                        goal_id = goal['goal_id']
                        cur.execute("DELETE FROM feedback WHERE goal_id = %s;", (goal_id,))
                        cur.execute("DELETE FROM tasks WHERE goal_id = %s;", (goal_id,))
                cur.execute("DELETE FROM goals WHERE employee_id = %s;", (employee_id,))
                cur.execute("DELETE FROM employees WHERE employee_id = %s;", (employee_id,))
                conn.commit()
            except psycopg2.Error as e:
                print(f"Transaction failed during employee deletion: {e}")
                conn.rollback()


# --- Business Insights Queries ---

def get_goal_status_distribution():
    """Gets the count of goals per status."""
    query = "SELECT status, COUNT(*) as count FROM goals GROUP BY status;"
    return execute_query(query)

def get_tasks_per_goal_stats():
    """Calculates MIN, MAX, AVG, and total tasks per goal."""
    query = """
        SELECT
            COALESCE(AVG(task_count), 0) as avg_tasks,
            COALESCE(SUM(task_count), 0) as total_tasks
        FROM (
            SELECT goal_id, COUNT(task_id) as task_count
            FROM tasks
            GROUP BY goal_id
        ) as goal_tasks;
    """
    return execute_query(query, fetch_one=True)

def get_average_completion_time():
    """Calculates the average time to complete a goal."""
    query = """
        SELECT COALESCE(AVG(updated_at - created_at), '0 days'::interval) as avg_time
        FROM goals
        WHERE status = 'Completed';
    """
    result = execute_query(query, fetch_one=True)
    return str(result['avg_time']).split('.')[0] if result else "N/A"

def get_total_feedback_count():
    """Gets the total number of feedback entries."""
    query = "SELECT COUNT(*) as total_feedback FROM feedback;"
    result = execute_query(query, fetch_one=True)
    return result['total_feedback'] if result else 0

# --- Employee-Specific Insights ---

def get_goal_status_distribution_for_employee(employee_id):
    """Gets the count of goals per status for a specific employee."""
    query = """
        SELECT status, COUNT(*) as count
        FROM goals
        WHERE employee_id = %s
        GROUP BY status;
    """
    return execute_query(query, (employee_id,))

def get_employee_stats(employee_id):
    """Gets various performance statistics for a single employee."""
    stats = {
        'total_goals': 0,
        'completed_goals': 0,
        'total_tasks': 0,
        'feedback_received': 0,
    }
    goals_query = """
        SELECT
            COUNT(goal_id) as total_goals,
            SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) as completed_goals
        FROM goals
        WHERE employee_id = %s;
    """
    goals_result = execute_query(goals_query, (employee_id,), fetch_one=True)
    if goals_result:
        stats['total_goals'] = goals_result.get('total_goals', 0)
        stats['completed_goals'] = goals_result.get('completed_goals', 0)

    tasks_query = """
        SELECT COUNT(t.task_id) as total_tasks
        FROM tasks t
        JOIN goals g ON t.goal_id = g.goal_id
        WHERE g.employee_id = %s;
    """
    tasks_result = execute_query(tasks_query, (employee_id,), fetch_one=True)
    if tasks_result:
        stats['total_tasks'] = tasks_result.get('total_tasks', 0)

    feedback_query = """
        SELECT COUNT(f.feedback_id) as feedback_received
        FROM feedback f
        JOIN goals g ON f.goal_id = g.goal_id
        WHERE g.employee_id = %s;
    """
    feedback_result = execute_query(feedback_query, (employee_id,), fetch_one=True)
    if feedback_result:
        stats['feedback_received'] = feedback_result.get('feedback_received', 0)

    return stats

