import streamlit as st
import pandas as pd
from datetime import date
import backend as be

# --- Page Configuration ---
st.set_page_config(
    page_title="Performance Management System",
    page_icon="🚀",
    layout="wide",
)

# --- Custom CSS for Styling ---
def local_css():
    st.markdown("""
        <style>
            /* General Body and Font Styles */
            body {
                background-color: #f0f2f6;
            }
            .stApp {
                background-color: #f0f2f6;
            }
            h1, h2, h3 {
                color: #1e3a8a; /* Dark Blue */
            }
            .stButton>button {
                border: 2px solid #2563eb;
                border-radius: 10px;
                color: #2563eb;
                background-color: #ffffff;
                padding: 10px 24px;
                transition: all 0.3s ease;
            }
            .stButton>button:hover {
                border-color: #1d4ed8;
                background-color: #eff6ff;
                color: #1d4ed8;
                box-shadow: 0 4px 8px 0 rgba(0,0,0,0.1);
            }
            /* Style for the main containers and cards */
            .stExpander, .stForm {
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                margin-bottom: 1em;
                background-color: #ffffff;
            }
            .stExpander header {
                font-size: 1.25rem;
                font-weight: 600;
                color: #1e3a8a;
            }
            /* Metric Card Styling */
            div[data-testid="stMetric"] {
                background-color: #ffffff;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                border-left: 5px solid #2563eb;
            }
            div[data-testid="stMetric"] label {
                font-weight: 500;
                color: #475569;
            }
            /* Sidebar Styling */
            .css-1d391kg {
                background-color: #ffffff;
                border-right: 1px solid #e2e8f0;
            }
            /* Custom button for delete */
            .stButton>button[kind="primary"] {
                background-color: #dc2626;
                color: white;
                border-color: #b91c1c;
            }
             .stButton>button[kind="primary"]:hover {
                background-color: #b91c1c;
                border-color: #991b1b;
            }

        </style>
    """, unsafe_allow_html=True)

# --- Helper Functions ---
def get_user_roles():
    """Fetch all managers and employees for selection."""
    managers = be.get_all_managers()
    employees = be.get_all_employees()
    if managers is None or employees is None:
        st.error(
            """
            🚨 **Critical Error: Could not connect to the database.**

            Please check the following:
            1.  Is your PostgreSQL database server running?
            2.  Are the database credentials in `backend.py` correct?
            3.  Review the terminal for detailed error messages.
            """
        )
        st.stop()
    return managers, employees

def display_goals(goals, user_type, selected_manager_id=None):
    """Displays goals in a visually appealing card format."""
    if not goals:
        st.info("No goals found for this view.")
        return

    for goal in goals:
        with st.expander(f"🎯 **{goal['goal_description']}** (Due: {goal['due_date']}) - Status: **{goal['status']}**"):
            st.markdown(f"**Assigned by:** {goal['manager_name']}")

            # --- Tasks Section ---
            st.subheader("✅ Tasks")
            tasks = be.get_tasks_by_goal(goal['goal_id'])
            if tasks:
                for task in tasks:
                    status_icon = "✅" if task['is_approved'] else "⏳"
                    task_text = f"{status_icon} {task['task_description']}"
                    if user_type == "Manager" and not task['is_approved']:
                        col1, col2 = st.columns([4, 1])
                        col1.write(task_text)
                        if col2.button("Approve", key=f"approve_task_{task['task_id']}"):
                            be.approve_task(task['task_id'])
                            st.success("Task approved!")
                            st.rerun()
                    else:
                        st.write(task_text)
            else:
                st.write("No tasks logged for this goal yet.")

            if user_type == "Employee":
                with st.form(key=f"task_form_{goal['goal_id']}"):
                    new_task_desc = st.text_input("Log a new task for approval:")
                    if st.form_submit_button("➕ Add Task"):
                        if new_task_desc:
                            be.create_task(goal['goal_id'], new_task_desc)
                            st.success("Task submitted for manager approval!")
                            st.rerun()

            st.markdown("---")

            # --- Feedback Section ---
            st.subheader("💬 Feedback")
            feedback_list = be.get_feedback_by_goal(goal['goal_id'])
            if feedback_list:
                for fb in feedback_list:
                    st.info(f"**{fb['manager_name']}** ({fb['created_at'].strftime('%Y-%m-%d')}): {fb['feedback_text']}")
            else:
                st.write("No feedback provided yet.")

            # --- Manager Actions ---
            if user_type == "Manager":
                st.subheader("🛠️ Manager Actions")
                action_cols = st.columns((2, 3, 1))
                with action_cols[0]: # Update Status
                    new_status = st.selectbox(
                        "Update Status",
                        options=['Draft', 'In Progress', 'Completed', 'Cancelled'],
                        index=['Draft', 'In Progress', 'Completed', 'Cancelled'].index(goal['status']),
                        key=f"status_{goal['goal_id']}"
                    )
                    if new_status != goal['status']:
                        if st.button("Save Status", key=f"save_status_{goal['goal_id']}"):
                            be.update_goal_status(goal['goal_id'], new_status)
                            st.success("Goal status updated successfully!")
                            st.rerun()

                with action_cols[2]: # Delete Goal
                    if st.button("🗑️", key=f"delete_goal_{goal['goal_id']}", help="Delete this goal"):
                        be.delete_goal(goal['goal_id'])
                        st.warning("Goal has been deleted.")
                        st.rerun()
                
                with st.form(key=f"feedback_form_{goal['goal_id']}"):
                    feedback_text = st.text_area("Provide New Feedback:", key=f"feedback_{goal['goal_id']}")
                    if st.form_submit_button("Submit Feedback"):
                        if feedback_text:
                            be.create_feedback(goal['goal_id'], selected_manager_id, feedback_text)
                            st.success("Feedback submitted successfully!")
                            st.rerun()

# --- Main Application ---
local_css()
st.title("🚀 Performance Management System")

managers, employees = get_user_roles()
manager_names = {m['manager_id']: m['manager_name'] for m in managers}
employee_names = {e['employee_id']: e['employee_name'] for e in employees}

st.sidebar.title("Navigation")
user_type = st.sidebar.radio("Select Your Role", ("Manager", "Employee"))

selected_manager_id = None
selected_employee_id = None

if user_type == "Manager":
    selected_manager_name = st.sidebar.selectbox("Select Your Name", options=list(manager_names.values()))
    selected_manager_id = [mid for mid, name in manager_names.items() if name == selected_manager_name][0]
    st.sidebar.markdown("---")
    managed_employees = be.get_employees_by_manager(selected_manager_id)
    if managed_employees:
        managed_employee_names = {e['employee_id']: e['employee_name'] for e in managed_employees}
        selected_employee_name = st.sidebar.selectbox("View Employee", options=list(managed_employee_names.values()))
        selected_employee_id = [eid for eid, name in managed_employee_names.items() if name == selected_employee_name][0]
    else:
        st.sidebar.warning("You currently do not manage any employees.")
else:
    selected_employee_name = st.sidebar.selectbox("Select Your Name", options=list(employee_names.values()))
    selected_employee_id = [eid for eid, name in employee_names.items() if name == selected_employee_name][0]

# --- Main Panel based on Role ---
if user_type == "Manager":
    tabs = ["📝 Set & View Goals", "📊 Reporting", "💡 Business Insights", "👥 Manage Employees"]
    tab1, tab2, tab3, tab4 = st.tabs(tabs)

    with tab1:
        st.header(f"Manage Goals")
        if selected_employee_id:
            st.subheader(f"For: {managed_employee_names[selected_employee_id]}")
            with st.form("new_goal_form"):
                st.subheader("Set a New Goal")
                goal_desc = st.text_area("Goal Description:")
                due_date = st.date_input("Due Date:", min_value=date.today())
                if st.form_submit_button("Create New Goal"):
                    if goal_desc:
                        be.create_goal(selected_employee_id, selected_manager_id, goal_desc, due_date)
                        st.success(f"New goal set for {managed_employee_names[selected_employee_id]}!")
                        st.rerun()
            st.markdown("---")
            st.header("Existing Goals")
            goals = be.get_goals_by_employee(selected_employee_id)
            display_goals(goals, "Manager", selected_manager_id)
        else:
            st.info("Select an employee from the sidebar to manage their goals.")

    with tab2:
        st.header("📈 Employee Performance History")
        all_employees_report = be.get_all_employees()
        if all_employees_report:
            report_employee_name = st.selectbox("Select Employee for Report", options=[e['employee_name'] for e in all_employees_report])
            report_employee_id = [e['employee_id'] for e in all_employees_report if e['employee_name'] == report_employee_name][0]
            st.subheader(f"Report for {report_employee_name}")
            goals = be.get_goals_by_employee(report_employee_id)
            display_goals(goals, "ReadOnly")
        else:
            st.warning("No employees in the system.")

    with tab3:
        st.header("💡 Business Insights")
        st.subheader("Overall Performance Metrics")
        col1, col2, col3 = st.columns(3)
        task_stats = be.get_tasks_per_goal_stats()
        avg_completion = be.get_average_completion_time()
        total_feedback = be.get_total_feedback_count()
        col1.metric(label="Total Feedback Given", value=int(total_feedback) if total_feedback else 0)
        if task_stats:
            avg_tasks = task_stats.get('avg_tasks')
            col2.metric(label="Avg. Tasks per Goal", value=f"{float(avg_tasks):.2f}" if avg_tasks else "0.00")
        col3.metric(label="Avg. Goal Completion Time (Days)", value=avg_completion.split()[0])
        st.subheader("Goal Status Distribution")
        status_data = be.get_goal_status_distribution()
        if status_data:
            df_status = pd.DataFrame(status_data, columns=['status', 'count'])
            st.bar_chart(df_status.set_index('status'))
        st.markdown("---")
        st.subheader("Employee-Specific Insights")
        insight_employee_name = st.selectbox("Select Employee", options=[e['employee_name'] for e in employees])
        insight_employee_id = [e['employee_id'] for e in employees if e['employee_name'] == insight_employee_name][0]
        emp_stats = be.get_employee_stats(insight_employee_id)
        scols = st.columns(4)
        scols[0].metric("Total Goals", value=int(emp_stats.get('total_goals', 0)))
        scols[1].metric("Completed Goals", value=int(emp_stats.get('completed_goals', 0)))
        scols[2].metric("Total Tasks", value=int(emp_stats.get('total_tasks', 0)))
        scols[3].metric("Feedback Received", value=int(emp_stats.get('feedback_received', 0)))

    with tab4:
        st.header("👥 Employee Management")
        with st.form("add_employee_form"):
            st.subheader("Add New Employee")
            new_employee_name = st.text_input("New Employee's Full Name")
            if st.form_submit_button("➕ Add Employee"):
                if new_employee_name:
                    be.create_employee(new_employee_name, selected_manager_id)
                    st.success(f"Employee '{new_employee_name}' has been added successfully!")
                    st.rerun()
                else:
                    st.warning("Please enter the employee's name.")

        st.markdown("---")
        st.subheader("Delete Employee")
        if managed_employees:
            employee_to_delete_name = st.selectbox(
                "Select employee to delete",
                options=[e['employee_name'] for e in managed_employees],
                index=None,
                placeholder="Choose an employee..."
            )
            if employee_to_delete_name:
                employee_to_delete_id = [e['employee_id'] for e in managed_employees if e['employee_name'] == employee_to_delete_name][0]
                st.warning(f"⚠️ Deleting **{employee_to_delete_name}** will permanently remove all their associated goals, tasks, and feedback. This action cannot be undone.")
                if st.button(f"Confirm & Delete {employee_to_delete_name}", type="primary"):
                    be.delete_employee(employee_to_delete_id)
                    st.success(f"Employee '{employee_to_delete_name}' and all their data have been deleted.")
                    st.rerun()
        else:
            st.info("You do not have any employees to manage.")

elif user_type == "Employee":
    st.header(f"👋 Welcome, {employee_names[selected_employee_id]}!")
    st.subheader("Your Assigned Goals")
    goals = be.get_goals_by_employee(selected_employee_id)
    display_goals(goals, "Employee")

