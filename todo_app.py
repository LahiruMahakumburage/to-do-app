import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
from datetime import datetime, date
from typing import List, Dict, Optional

class TodoApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("To-Do Application")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Data storage
        self.tasks_file = "tasks.json"
        self.tasks = self.load_tasks()
        
        # Current page and filters
        self.current_page = 1
        self.tasks_per_page = 10
        self.current_filter = "all"
        self.current_sort = "id"
        self.search_query = ""
        
        self.create_widgets()
        self.refresh_task_list()
    
    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Create sections
        self.create_add_task_section(main_frame)
        self.create_filter_section(main_frame)
        self.create_task_list_section(main_frame)
        self.create_pagination_section(main_frame)
        self.create_status_bar(main_frame)
    
    def create_add_task_section(self, parent):
        # Add task frame
        add_frame = ttk.LabelFrame(parent, text="Add New Task", padding="10")
        add_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        add_frame.columnconfigure(1, weight=1)
        
        # Title (required)
        ttk.Label(add_frame, text="Title*:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.title_entry = ttk.Entry(add_frame, width=30)
        self.title_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.title_entry.bind('<Return>', lambda e: self.add_task())
        
        # Description (optional)
        ttk.Label(add_frame, text="Description:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.desc_entry = ttk.Entry(add_frame, width=25)
        self.desc_entry.grid(row=0, column=3, sticky=(tk.W, tk.E), padx=(0, 10))
        
        # Due date (optional)
        ttk.Label(add_frame, text="Due Date:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.date_entry = ttk.Entry(add_frame, width=12)
        self.date_entry.grid(row=1, column=1, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        
        # Priority (optional)
        ttk.Label(add_frame, text="Priority:").grid(row=1, column=2, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.priority_var = tk.StringVar(value="Medium")
        priority_combo = ttk.Combobox(add_frame, textvariable=self.priority_var,
                                     values=["Low", "Medium", "High"], width=10, state="readonly")
        priority_combo.grid(row=1, column=3, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        
        # Add button
        add_btn = ttk.Button(add_frame, text="Add Task", command=self.add_task)
        add_btn.grid(row=0, column=4, rowspan=2, padx=(10, 0))
    
    def create_filter_section(self, parent):
        # Filter frame
        filter_frame = ttk.LabelFrame(parent, text="Filter & Search", padding="10")
        filter_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Filter by status
        ttk.Label(filter_frame, text="Show:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.filter_var = tk.StringVar(value="all")
        filters = [("All", "all"), ("Active", "active"), ("Completed", "completed"), ("Archived", "archived")]
        for i, (text, value) in enumerate(filters):
            ttk.Radiobutton(filter_frame, text=text, variable=self.filter_var,
                           value=value, command=self.apply_filters).grid(row=0, column=i+1, sticky=tk.W, padx=5)
        
        # Search
        ttk.Label(filter_frame, text="Search:").grid(row=0, column=6, sticky=tk.W, padx=(20, 5))
        self.search_entry = ttk.Entry(filter_frame, width=20)
        self.search_entry.grid(row=0, column=7, sticky=tk.W, padx=(0, 10))
        self.search_entry.bind('<KeyRelease>', self.on_search_change)
        
        # Sort by
        ttk.Label(filter_frame, text="Sort by:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(10, 0))
        self.sort_var = tk.StringVar(value="id")
        sort_combo = ttk.Combobox(filter_frame, textvariable=self.sort_var,
                                 values=["id", "title", "due_date", "priority", "created_date"], 
                                 width=12, state="readonly")
        sort_combo.grid(row=1, column=1, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        sort_combo.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())
        
        # Clear filters button
        ttk.Button(filter_frame, text="Clear Filters", 
                  command=self.clear_filters).grid(row=1, column=7, sticky=tk.E, pady=(10, 0))
    
    def create_task_list_section(self, parent):
        # Task list frame
        list_frame = ttk.LabelFrame(parent, text="Tasks", padding="10")
        list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        # Treeview for tasks
        columns = ("ID", "Title", "Description", "Due Date", "Priority", "Status", "Created")
        self.task_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        # Configure columns
        column_widths = {"ID": 50, "Title": 200, "Description": 150, "Due Date": 100, 
                        "Priority": 80, "Status": 80, "Created": 120}
        
        for col in columns:
            self.task_tree.heading(col, text=col, command=lambda c=col.lower().replace(" ", "_"): self.sort_by_column(c))
            self.task_tree.column(col, width=column_widths[col], minwidth=50)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.task_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.task_tree.xview)
        self.task_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid treeview and scrollbars
        self.task_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Action buttons frame
        btn_frame = ttk.Frame(list_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=(10, 0))
        
        # Action buttons
        buttons = [
            ("Complete/Uncomplete", self.toggle_complete),
            ("Edit", self.edit_task),
            ("Archive", self.archive_task),
            ("Delete", self.delete_task),
            ("Restore", self.restore_task)
        ]
        
        for i, (text, command) in enumerate(buttons):
            ttk.Button(btn_frame, text=text, command=command).grid(row=0, column=i, padx=5)
        
        # Bind double-click to edit
        self.task_tree.bind("<Double-1>", lambda e: self.edit_task())
    
    def create_pagination_section(self, parent):
        # Pagination frame
        page_frame = ttk.Frame(parent)
        page_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Page controls
        ttk.Button(page_frame, text="◀◀ First", command=self.first_page).pack(side=tk.LEFT, padx=2)
        ttk.Button(page_frame, text="◀ Prev", command=self.prev_page).pack(side=tk.LEFT, padx=2)
        
        self.page_label = ttk.Label(page_frame, text="Page 1 of 1")
        self.page_label.pack(side=tk.LEFT, padx=10)
        
        ttk.Button(page_frame, text="Next ▶", command=self.next_page).pack(side=tk.LEFT, padx=2)
        ttk.Button(page_frame, text="Last ▶▶", command=self.last_page).pack(side=tk.LEFT, padx=2)
        
        # Items per page
        ttk.Label(page_frame, text="Items per page:").pack(side=tk.RIGHT, padx=(20, 5))
        self.items_var = tk.StringVar(value="10")
        items_combo = ttk.Combobox(page_frame, textvariable=self.items_var,
                                  values=["5", "10", "20", "50", "All"], width=8, state="readonly")
        items_combo.pack(side=tk.RIGHT)
        items_combo.bind('<<ComboboxSelected>>', self.change_items_per_page)
    
    def create_status_bar(self, parent):
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(parent, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(10, 0))

    def load_tasks(self) -> List[Dict]:
        """Load tasks from JSON file"""
        if os.path.exists(self.tasks_file):
            try:
                with open(self.tasks_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                return []
        return []
    
    def save_tasks(self):
        """Save tasks to JSON file"""
        try:
            with open(self.tasks_file, 'w') as f:
                json.dump(self.tasks, f, indent=2, default=str)
            self.update_status("Tasks saved successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save tasks: {str(e)}")
    
    def get_next_id(self) -> int:
        """Get the next available task ID"""
        if not self.tasks:
            return 1
        return max(task.get('id', 0) for task in self.tasks) + 1
    
    def add_task(self):
        """Add a new task"""
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showwarning("Warning", "Task title is required!")
            return
        
        # Validate date format
        due_date = self.date_entry.get().strip()
        if due_date:
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Error", "Invalid date format! Use YYYY-MM-DD")
                return
        
        task = {
            'id': self.get_next_id(),
            'title': title,
            'description': self.desc_entry.get().strip(),
            'due_date': due_date,
            'priority': self.priority_var.get(),
            'status': 'active',
            'created_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'completed_date': None,
            'archived': False
        }
        
        self.tasks.append(task)
        self.save_tasks()
        self.clear_form()
        self.refresh_task_list()
        self.update_status(f"Task '{title}' added successfully")
    
    def clear_form(self):
        """Clear the add task form"""
        self.title_entry.delete(0, tk.END)
        self.desc_entry.delete(0, tk.END)
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.priority_var.set("Medium")
    
    def get_selected_task(self) -> Optional[Dict]:
        """Get the currently selected task"""
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task first!")
            return None
        
        item = self.task_tree.item(selection[0])
        task_id = int(item['values'][0])
        
        for task in self.tasks:
            if task['id'] == task_id:
                return task
        return None
    
    def toggle_complete(self):
        """Toggle task completion status"""
        task = self.get_selected_task()
        if not task:
            return
        
        if task['status'] == 'completed':
            task['status'] = 'active'
            task['completed_date'] = None
            status_msg = "marked as active"
        else:
            task['status'] = 'completed'
            task['completed_date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            status_msg = "completed"
        
        self.save_tasks()
        self.refresh_task_list()
        self.update_status(f"Task '{task['title']}' {status_msg}")
    
    def edit_task(self):
        """Edit the selected task"""
        task = self.get_selected_task()
        if not task:
            return
        
        # Create edit dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Task")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center the dialog
        dialog.geometry("+%d+%d" % (self.root.winfo_rootx() + 50, self.root.winfo_rooty() + 50))
        
        # Create form
        frame = ttk.Frame(dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(frame, text="Title*:").grid(row=0, column=0, sticky=tk.W, pady=5)
        title_var = tk.StringVar(value=task['title'])
        title_entry = ttk.Entry(frame, textvariable=title_var, width=40)
        title_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Description
        ttk.Label(frame, text="Description:").grid(row=1, column=0, sticky=tk.W, pady=5)
        desc_var = tk.StringVar(value=task['description'])
        desc_entry = ttk.Entry(frame, textvariable=desc_var, width=40)
        desc_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Due date
        ttk.Label(frame, text="Due Date:").grid(row=2, column=0, sticky=tk.W, pady=5)
        date_var = tk.StringVar(value=task['due_date'])
        date_entry = ttk.Entry(frame, textvariable=date_var, width=40)
        date_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Priority
        ttk.Label(frame, text="Priority:").grid(row=3, column=0, sticky=tk.W, pady=5)
        priority_var = tk.StringVar(value=task['priority'])
        priority_combo = ttk.Combobox(frame, textvariable=priority_var,
                                     values=["Low", "Medium", "High"], state="readonly")
        priority_combo.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Status
        ttk.Label(frame, text="Status:").grid(row=4, column=0, sticky=tk.W, pady=5)
        status_var = tk.StringVar(value=task['status'])
        status_combo = ttk.Combobox(frame, textvariable=status_var,
                                   values=["active", "completed"], state="readonly")
        status_combo.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        frame.columnconfigure(1, weight=1)
        
        def save_changes():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("Warning", "Task title is required!")
                return
            
            # Validate date
            due_date = date_var.get().strip()
            if due_date:
                try:
                    datetime.strptime(due_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format! Use YYYY-MM-DD")
                    return
            
            # Update task
            task['title'] = title
            task['description'] = desc_var.get().strip()
            task['due_date'] = due_date
            task['priority'] = priority_var.get()
            
            # Handle status change
            old_status = task['status']
            new_status = status_var.get()
            task['status'] = new_status
            
            if old_status != 'completed' and new_status == 'completed':
                task['completed_date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elif old_status == 'completed' and new_status != 'completed':
                task['completed_date'] = None
            
            self.save_tasks()
            self.refresh_task_list()
            self.update_status(f"Task '{title}' updated successfully")
            dialog.destroy()
        
        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Save", command=save_changes).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        title_entry.focus()
    
    def archive_task(self):
        """Archive the selected task"""
        task = self.get_selected_task()
        if not task:
            return
        
        if task['archived']:
            messagebox.showinfo("Info", "Task is already archived!")
            return
        
        if messagebox.askyesno("Confirm", f"Archive task '{task['title']}'?"):
            task['archived'] = True
            self.save_tasks()
            self.refresh_task_list()
            self.update_status(f"Task '{task['title']}' archived")
    
    def restore_task(self):
        """Restore an archived task"""
        task = self.get_selected_task()
        if not task:
            return
        
        if not task['archived']:
            messagebox.showinfo("Info", "Task is not archived!")
            return
        
        if messagebox.askyesno("Confirm", f"Restore task '{task['title']}'?"):
            task['archived'] = False
            self.save_tasks()
            self.refresh_task_list()
            self.update_status(f"Task '{task['title']}' restored")
    
    def delete_task(self):
        """Delete the selected task"""
        task = self.get_selected_task()
        if not task:
            return
        
        if messagebox.askyesno("Confirm Delete", 
                              f"Are you sure you want to permanently delete task '{task['title']}'?\n\nThis action cannot be undone!"):
            self.tasks.remove(task)
            self.save_tasks()
            self.refresh_task_list()
            self.update_status(f"Task '{task['title']}' deleted")
    
    def apply_filters(self):
        """Apply current filters and refresh the task list"""
        self.current_filter = self.filter_var.get()
        self.current_sort = self.sort_var.get()
        self.current_page = 1  # Reset to first page when filtering
        self.refresh_task_list()
    
    def on_search_change(self, event=None):
        """Handle search input changes"""
        self.search_query = self.search_entry.get().lower()
        self.current_page = 1  # Reset to first page when searching
        self.refresh_task_list()
    
    def clear_filters(self):
        """Clear all filters and search"""
        self.filter_var.set("all")
        self.sort_var.set("id")
        self.search_entry.delete(0, tk.END)
        self.search_query = ""
        self.current_filter = "all"
        self.current_sort = "id"
        self.current_page = 1
        self.refresh_task_list()
    
    def sort_by_column(self, column):
        """Sort tasks by the specified column"""
        self.current_sort = column
        self.sort_var.set(column)
        self.refresh_task_list()
    
    def get_filtered_tasks(self) -> List[Dict]:
        """Get tasks based on current filters"""
        filtered_tasks = []
        
        for task in self.tasks:
            # Apply status filter
            if self.current_filter == "active" and (task['status'] != 'active' or task['archived']):
                continue
            elif self.current_filter == "completed" and (task['status'] != 'completed' or task['archived']):
                continue
            elif self.current_filter == "archived" and not task['archived']:
                continue
            elif self.current_filter == "all" and task['archived']:
                continue
            
            # Apply search filter
            if self.search_query:
                searchable_text = f"{task['title']} {task['description']} {task['priority']}".lower()
                if self.search_query not in searchable_text:
                    continue
            
            filtered_tasks.append(task)
        
        # Sort tasks
        reverse = False
        if self.current_sort == "id":
            filtered_tasks.sort(key=lambda x: x['id'], reverse=reverse)
        elif self.current_sort == "title":
            filtered_tasks.sort(key=lambda x: x['title'].lower(), reverse=reverse)
        elif self.current_sort == "due_date":
            filtered_tasks.sort(key=lambda x: x['due_date'] or '9999-12-31', reverse=reverse)
        elif self.current_sort == "priority":
            priority_order = {"High": 3, "Medium": 2, "Low": 1}
            filtered_tasks.sort(key=lambda x: priority_order.get(x['priority'], 0), reverse=True)
        elif self.current_sort == "created_date":
            filtered_tasks.sort(key=lambda x: x['created_date'], reverse=True)
        
        return filtered_tasks
    
    def refresh_task_list(self):
        """Refresh the task list display"""
        # Clear existing items
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        
        # Get filtered tasks
        filtered_tasks = self.get_filtered_tasks()
        
        # Calculate pagination
        total_tasks = len(filtered_tasks)
        if self.items_var.get() == "All":
            self.tasks_per_page = total_tasks if total_tasks > 0 else 1
        else:
            self.tasks_per_page = int(self.items_var.get())
        
        total_pages = max(1, (total_tasks + self.tasks_per_page - 1) // self.tasks_per_page)
        
        # Ensure current page is valid
        if self.current_page > total_pages:
            self.current_page = total_pages
        
        # Get tasks for current page
        start_idx = (self.current_page - 1) * self.tasks_per_page
        end_idx = start_idx + self.tasks_per_page
        page_tasks = filtered_tasks[start_idx:end_idx]
        
        # Populate treeview
        for task in page_tasks:
            status_display = "✓ Completed" if task['status'] == 'completed' else "○ Active"
            if task['archived']:
                status_display = "📦 Archived"
            
            created_date = task['created_date'][:10] if task['created_date'] else ""
            
            self.task_tree.insert("", tk.END, values=(
                task['id'],
                task['title'],
                task['description'],
                task['due_date'] or "",
                task['priority'],
                status_display,
                created_date
            ))
        
        # Update pagination label
        self.page_label.config(text=f"Page {self.current_page} of {total_pages}")
        
        # Update status
        if self.search_query:
            self.update_status(f"Found {total_tasks} tasks matching '{self.search_query}'")
        else:
            filter_text = self.current_filter.title() if self.current_filter != "all" else "All"
            self.update_status(f"Showing {len(page_tasks)} of {total_tasks} {filter_text.lower()} tasks")
    
    def change_items_per_page(self, event=None):
        """Change the number of items displayed per page"""
        self.current_page = 1
        self.refresh_task_list()
    
    def first_page(self):
        """Go to first page"""
        self.current_page = 1
        self.refresh_task_list()
    
    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.refresh_task_list()
    
    def next_page(self):
        """Go to next page"""
        filtered_tasks = self.get_filtered_tasks()
        total_pages = max(1, (len(filtered_tasks) + self.tasks_per_page - 1) // self.tasks_per_page)
        if self.current_page < total_pages:
            self.current_page += 1
            self.refresh_task_list()
    
    def last_page(self):
        """Go to last page"""
        filtered_tasks = self.get_filtered_tasks()
        total_pages = max(1, (len(filtered_tasks) + self.tasks_per_page - 1) // self.tasks_per_page)
        self.current_page = total_pages
        self.refresh_task_list()
    
    def update_status(self, message: str):
        """Update the status bar"""
        self.status_var.set(message)
        self.root.after(3000, lambda: self.status_var.set("Ready"))
    
    def run(self):
        """Start the application"""
        self.root.mainloop()

def main():
    app = TodoApp()
    app.run()

if __name__ == "__main__":
    main()