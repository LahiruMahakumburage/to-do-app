import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3

# --- 1. Model: Handles all database operations ---


class DatabaseManager:
    """
    This class manages all database connections and operations (CRUD).
    It encapsulates the SQL logic, separating it from the UI.
    """

    def __init__(self, db_file="todo.db"):
        """Initialize the database connection and create the table."""
        self.db_file = db_file
        self.conn = sqlite3.connect(self.db_file)
        # Use row_factory to get results as dictionary-like objects
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        """Creates the 'tasks' table if it doesn't already exist."""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                priority INTEGER DEFAULT 2, -- 1:Low, 2:Medium, 3:High
                completed INTEGER DEFAULT 0 -- 0:False, 1:True
            )
        """)
        self.conn.commit()

    def create_task(self, title, description, priority):
        """Inserts a new task into the database."""
        try:
            self.cursor.execute(
                "INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)",
                (title, description, priority)
            )
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Database error: {e}")

    def fetch_tasks(self, filter_status="Active"):
        """Fetches tasks based on a filter (Active, Completed, All)."""
        query = "SELECT * FROM tasks"

        if filter_status == "Active":
            query += " WHERE completed = 0"
        elif filter_status == "Completed":
            query += " WHERE completed = 1"
        # If "All", no WHERE clause is added

        query += " ORDER BY id DESC"  # Show newest first

        return self.cursor.execute(query).fetchall()

    def get_task(self, task_id):
        """Fetches a single task by its ID."""
        return self.cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    def update_task(self, task_id, title, description, priority):
        """Updates an existing task."""
        self.cursor.execute(
            "UPDATE tasks SET title = ?, description = ?, priority = ? WHERE id = ?",
            (title, description, priority, task_id)
        )
        self.conn.commit()

    def toggle_complete(self, task_id):
        """Flips the 'completed' status of a task."""
        # "NOT completed" toggles 0 to 1 and 1 to 0
        self.cursor.execute(
            "UPDATE tasks SET completed = NOT completed WHERE id = ?",
            (task_id,)
        )
        self.conn.commit()

    def delete_task(self, task_id):
        """Permanently deletes a task from the database."""
        self.cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def close(self):
        """Closes the database connection."""
        self.conn.close()

# --- 2. View: A reusable dialog for adding/editing tasks ---


class TaskDialog(simpledialog.Dialog):
    """
    A custom dialog window for adding or editing a task.
    Inherits from simpledialog.Dialog to be a modal window.
    """

    def __init__(self, parent, title, task=None):
        self.task = task  # The task object (if editing)

        # Maps string priorities to database integer values
        self.priority_map = {"Low": 1, "Medium": 2, "High": 3}
        # Maps integer values back to strings for display
        self.priority_map_inv = {v: k for k, v in self.priority_map.items()}

        super().__init__(parent, title)

    def body(self, master):
        """Creates the dialog body (input fields)."""
        ttk.Label(master, text="Title*:").grid(row=0,
                                               column=0, sticky="w", padx=5, pady=2)
        self.title_entry = ttk.Entry(master, width=40)
        self.title_entry.grid(row=0, column=1, padx=5, pady=2)
        # Pre-fill if editing
        if self.task:
            self.title_entry.insert(0, self.task['title'])

        ttk.Label(master, text="Description:").grid(
            row=1, column=0, sticky="nw", padx=5, pady=2)
        self.desc_text = tk.Text(master, width=30, height=4)
        self.desc_text.grid(row=1, column=1, padx=5, pady=2)
        # Pre-fill if editing
        if self.task:
            self.desc_text.insert(tk.END, self.task['description'] or "")

        ttk.Label(master, text="Priority:").grid(
            row=2, column=0, sticky="w", padx=5, pady=2)
        # Determine default priority
        default_priority = "Medium"
        if self.task:
            default_priority = self.priority_map_inv.get(
                self.task['priority'], "Medium")

        self.priority_var = tk.StringVar(value=default_priority)
        self.priority_combo = ttk.Combobox(master, textvariable=self.priority_var,
                                           values=["Low", "Medium", "High"], state="readonly")
        self.priority_combo.grid(row=2, column=1, padx=5, pady=2, sticky="w")

        return self.title_entry  # Set initial focus

    def validate(self):
        """Validates that the title field is not empty."""
        self.title = self.title_entry.get().strip()
        if not self.title:
            messagebox.showwarning(
                "Validation Error", "Title is required.", parent=self)
            return False
        return True

    def apply(self):
        """
        Stores the input values in self.result when OK is clicked.
        This is called automatically by the parent class.
        """
        self.result = {
            "title": self.title,
            "description": self.desc_text.get("1.0", tk.END).strip(),
            "priority": self.priority_map[self.priority_var.get()],
        }

# --- 3. View/Controller: The main application window ---


class TodoApp:
    """
    The main application class. It builds the UI (View) and
    handles user interactions (Controller), connecting the UI
    to the DatabaseManager (Model).
    """

    def __init__(self, root):
        """Initialize the application."""
        self.root = root
        self.root.title("Simple To-Do App")
        self.root.geometry("700x450")

        # Instantiate the database model
        self.db = DatabaseManager()

        # Create the UI widgets
        self.create_widgets()

        # Load initial tasks
        self.load_tasks()

        # Set up a handler for when the window is closed
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        """Creates and lays out all the UI elements."""

        # --- Main Frame ---
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Top: Controls (Buttons) ---
        controls_frame = ttk.Frame(main_frame)
        controls_frame.pack(fill=tk.X, pady=5)

        ttk.Button(controls_frame, text="Add Task",
                   command=self.on_add_task).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Edit Task",
                   command=self.on_edit_task).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Toggle Complete",
                   command=self.on_toggle_complete).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Delete Task",
                   command=self.on_delete_task).pack(side=tk.LEFT, padx=5)

        # --- Middle: Filter ---
        filter_frame = ttk.Frame(main_frame)
        filter_frame.pack(fill=tk.X, pady=5)

        ttk.Label(filter_frame, text="Show:").pack(side=tk.LEFT, padx=(0, 5))
        self.status_var = tk.StringVar(value="Active")
        self.status_filter = ttk.Combobox(filter_frame, textvariable=self.status_var,
                                          values=[
                                              "Active", "Completed", "All"],
                                          state="readonly", width=12)
        self.status_filter.pack(side=tk.LEFT)
        # Bind the combobox selection event to the load_tasks method
        self.status_filter.bind("<<ComboboxSelected>>", self.load_tasks)

        # --- Bottom: Task List (Treeview) ---
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Define the columns
        columns = ("id", "title", "priority", "status")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings")

        # Define headings
        self.tree.heading("id", text="ID")
        self.tree.heading("title", text="Title")
        self.tree.heading("priority", text="Priority")
        self.tree.heading("status", text="Status")

        # Define column widths
        self.tree.column("id", width=50, stretch=tk.NO, anchor="center")
        self.tree.column("title", width=400)
        self.tree.column("priority", width=100, anchor="center")
        self.tree.column("status", width=100, anchor="center")

        # Add a scrollbar
        scrollbar = ttk.Scrollbar(
            tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Add styling for completed tasks
        self.tree.tag_configure('completed', foreground='#888888')

    def load_tasks(self, event=None):
        """
        Fetches tasks from the database and populates the treeview.
        'event=None' allows this to be used as a simple method
        call OR as an event handler (like for the combobox).
        """
        # Clear all existing items from the tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get the current filter status
        filter_status = self.status_var.get()

        # Fetch tasks from the database
        tasks = self.db.fetch_tasks(filter_status)

        # A map to convert DB priority (int) to display string
        priority_map_inv = {1: "Low", 2: "Medium", 3: "High"}

        # Insert each task into the tree
        for task in tasks:
            status_text = "Completed" if task['completed'] else "Incomplete"
            priority_text = priority_map_inv.get(task['priority'], "Medium")

            # Use 'completed' tag if the task is done
            tags = ('completed',) if task['completed'] else ()

            self.tree.insert("", tk.END, iid=task['id'],
                             values=(task['id'], task['title'],
                                     priority_text, status_text),
                             tags=tags)

    def get_selected_task_id(self):
        """
        Helper method to get the ID of the currently selected task.
        Returns the ID (int) or None if no task is selected.
        """
        selected_item = self.tree.focus()  # Get the selected item's internal ID
        if not selected_item:
            messagebox.showwarning(
                "No Selection", "Please select a task first.")
            return None

        # Get the item's values (which includes our database ID)
        task_data = self.tree.item(selected_item)
        return int(task_data['values'][0])  # The ID is the first value

    # --- Button Command Handlers (Controller Logic) ---

    def on_add_task(self):
        """Handles the 'Add Task' button click."""
        dialog = TaskDialog(self.root, "Add New Task")

        if dialog.result:  # 'result' is set if the user clicks OK
            data = dialog.result
            self.db.create_task(
                data['title'], data['description'], data['priority'])
            self.load_tasks()  # Refresh the list

    def on_edit_task(self):
        """Handles the 'Edit Task' button click."""
        task_id = self.get_selected_task_id()
        if not task_id:
            return

        # Fetch the full task data to pre-populate the dialog
        task_data = self.db.get_task(task_id)
        if not task_data:
            messagebox.showerror("Error", "Task not found in database.")
            return

        dialog = TaskDialog(self.root, "Edit Task", task=task_data)

        if dialog.result:
            data = dialog.result
            self.db.update_task(
                task_id, data['title'], data['description'], data['priority'])
            self.load_tasks()  # Refresh the list

    def on_toggle_complete(self):
        """Handles the 'Toggle Complete' button click."""
        task_id = self.get_selected_task_id()
        if not task_id:
            return

        self.db.toggle_complete(task_id)
        self.load_tasks()  # Refresh the list

    def on_delete_task(self):
        """Handles the 'Delete Task' button click."""
        task_id = self.get_selected_task_id()
        if not task_id:
            return

        if messagebox.askyesno("Confirm Delete",
                               "Are you sure you want to permanently delete this task?"):
            self.db.delete_task(task_id)
            self.load_tasks()  # Refresh the list

    def on_close(self):
        """Handles the window close event."""
        print("Closing application...")
        self.db.close()  # Safely close the database connection
        self.root.destroy()  # Close the Tkinter window


# --- Main execution ---
if __name__ == "__main__":
    # This block only runs when the script is executed directly

    root = tk.Tk()  # Create the main application window
    app = TodoApp(root)  # Create an instance of our app
    root.mainloop()  # Start the Tkinter event loop
