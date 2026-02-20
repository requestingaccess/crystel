import sys
import os
import json_parser
import context_gen
import patcher
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTextEdit, QFileDialog, 
                             QTreeView, QSplitter, QLabel, QDialog, QTextBrowser,
                             QComboBox) # <-- Added QComboBox
from PyQt6.QtGui import QFileSystemModel
from PyQt6.QtCore import Qt

class DiffDialog(QDialog):
    def __init__(self, diff_texts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Preview AI Changes")
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        self.browser = QTextBrowser()
        self.browser.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4; font-family: monospace; font-size: 14px;")
        layout.addWidget(self.browser)
        
        # Format diffs with HTML colors
        formatted_html = ""
        for diff in diff_texts:
            formatted_html += self.format_diff_html(diff) + "<br><hr style='border: 1px solid #555;'><br>"
        self.browser.setHtml(formatted_html)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancel Execution")
        self.btn_cancel.setStyleSheet("background-color: #c62828; color: white; padding: 10px; font-weight: bold;")
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_approve = QPushButton("Approve & Execute")
        self.btn_approve.setStyleSheet("background-color: #2e7d32; color: white; padding: 10px; font-weight: bold;")
        self.btn_approve.clicked.connect(self.accept)
        
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_approve)
        layout.addLayout(btn_layout)
        
    def format_diff_html(self, text):
        """Converts raw diff text into color-coded HTML."""
        lines = text.split('\n')
        html = ""
        for line in lines:
            # Escape HTML brackets so Python code doesn't break the viewer
            safe_line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            
            # Color code based on the start of the line
            if safe_line.startswith('+') and not safe_line.startswith('+++'):
                html += f'<span style="background-color: #1e3a23; color: #4CAF50; display: block;">{safe_line}</span>'
            elif safe_line.startswith('-') and not safe_line.startswith('---'):
                html += f'<span style="background-color: #3d1c1c; color: #F44336; display: block;">{safe_line}</span>'
            elif safe_line.startswith('@@'):
                html += f'<span style="color: #2196F3; display: block;">{safe_line}</span>'
            elif safe_line.startswith('ERROR:'):
                html += f'<span style="color: #FF9800; font-weight: bold; display: block;">{safe_line}</span>'
            else:
                html += f'<span style="display: block;">{safe_line}</span>'
        return html

class CrystalApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Crystǝl - AI Coding Assistant")
        self.resize(1000, 700)
        
        self.current_project_path = ""
        
        # Main Layout Setup
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, stretch=1)
        
        # --- LEFT PANEL: File Management ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        self.btn_select_folder = QPushButton("Select Project Folder")
        self.btn_select_folder.clicked.connect(self.select_folder)
        left_layout.addWidget(self.btn_select_folder)
        
        self.file_model = QFileSystemModel()
        self.file_tree = QTreeView()
        self.file_tree.setModel(self.file_model)
        self.file_tree.setSelectionMode(QTreeView.SelectionMode.ExtendedSelection)
        left_layout.addWidget(self.file_tree)
        
        self.btn_gen_context = QPushButton("Generate & Copy Context")
        self.btn_gen_context.clicked.connect(self.generate_context)
        left_layout.addWidget(self.btn_gen_context)
        
        splitter.addWidget(left_panel)
        
        # --- RIGHT PANEL: AI Interaction ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        self.btn_copy_prompt = QPushButton("Copy Master Prompt")
        self.btn_copy_prompt.clicked.connect(self.copy_master_prompt)
        right_layout.addWidget(self.btn_copy_prompt)
        
        # --- NEW: History Dropdown ---
        self.history = [] # List to store raw JSON strings
        history_layout = QHBoxLayout()
        history_layout.addWidget(QLabel("Execution History:"))
        self.history_combo = QComboBox()
        self.history_combo.addItem("--- Select Previous Execution ---")
        self.history_combo.currentIndexChanged.connect(self.load_history)
        history_layout.addWidget(self.history_combo)
        right_layout.addLayout(history_layout)
        # -----------------------------
        
        right_layout.addWidget(QLabel("Paste AI JSON Output Here:"))
        self.json_input = QTextEdit()
        right_layout.addWidget(self.json_input)
        
        self.btn_execute = QPushButton("Execute Changes")
        self.btn_execute.clicked.connect(self.execute_changes)
        self.btn_execute.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 8px;")
        right_layout.addWidget(self.btn_execute)
        
        splitter.addWidget(right_panel)
        
        # --- BOTTOM PANEL: Console ---
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumHeight(150)
        self.console.setStyleSheet("background-color: #1e1e1e; color: #00ff00; font-family: monospace;")
        layout.addWidget(QLabel("Console Log:"))
        layout.addWidget(self.console)
        
        self.log_to_console("Crystǝl Initialized. Ready for a project folder.")

    # --- FUNCTIONALITY ---
    
    def log_to_console(self, message):
        """Appends text to the bottom console."""
        self.console.append(message)

    def load_history(self, index):
        """Loads a previously executed JSON block back into the input field."""
        # Index 0 is the "--- Select ---" placeholder
        if index > 0 and index <= len(self.history):
            # Subtract 1 because the list is 0-indexed, but the combo box is 1-indexed (due to placeholder)
            self.json_input.setPlainText(self.history[index - 1])
            self.log_to_console(f"Loaded Execution #{index} from history.")

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Project Folder")
        if folder:
            self.current_project_path = folder
            self.file_model.setRootPath(folder)
            self.file_tree.setRootIndex(self.file_model.index(folder))
            self.log_to_console(f"Loaded project: {folder}")

    def generate_context(self):
        if not self.current_project_path:
            self.log_to_console("ERROR: Please select a project folder first.")
            return
            
        # Get selected files from the tree
        selected_indexes = self.file_tree.selectionModel().selectedIndexes()
        selected_files = set()
        for index in selected_indexes:
            # Column 0 contains the file name/path
            if index.column() == 0: 
                file_path = self.file_model.filePath(index)
                if os.path.isfile(file_path):
                    selected_files.add(file_path)
        
        context = context_gen.generate_full_context(self.current_project_path, list(selected_files))
        
        # Copy to clipboard
        QApplication.clipboard().setText(context)
        self.log_to_console(f"Context generated for {len(selected_files)} files and copied to clipboard!")

    def copy_master_prompt(self):
        prompt_text = """You are the Lead Developer for this project. I am the Project Manager. I do not have extensive coding experience, so you will be writing all of the code, managing the file structure, and handling the technical implementation. 

When I ask for a feature, bug fix, or refactor, you may briefly explain your plan and what you are doing in plain text. However, keep in-code comments to a minimum—only include them if absolutely necessary for high-level contextualization. 

To implement your code, I am using a custom local tool called Crystǝl. This tool reads a specific JSON array to automatically execute file operations on my machine. 

Whenever you need to make changes to the codebase, you MUST output a raw JSON array of action objects. 

### JSON SCHEMA RULES
Your JSON must be an array of dictionaries. Each dictionary represents one file operation. 

Valid `action` types are: `create`, `delete`, `modify`, `create_folder`, `rename`, and `move`.

1. CREATE A FILE
{
  "action": "create",
  "file_path": "path/to/new_file.py",
  "content": "print('Hello World')\\n"
}

2. DELETE A FILE OR FOLDER
{
  "action": "delete",
  "file_path": "path/to/junk_file.py"
}

3. CREATE A FOLDER
{
  "action": "create_folder",
  "file_path": "path/to/new_folder"
}

4. RENAME A FILE OR FOLDER
{
  "action": "rename",
  "file_path": "path/to/old_name.py",
  "new_name": "new_name.py"
}

5. MOVE A FILE OR FOLDER
{
  "action": "move",
  "file_path": "path/to/source.py",
  "destination_path": "path/to/new_location/source.py"
}

6. MODIFY EXISTING CODE (Add, Edit, Delete Chunks)
Do not use line numbers. The tool searches for an exact string match to replace. You must provide enough context in the `search_block` for it to be unique. EXACT indentation and spacing are required.
{
  "action": "modify",
  "file_path": "path/to/existing_file.py",
  "search_block": "def old_function():\\n    return False",
  "replace_block": "def updated_function():\\n    return True"
}
* To ADD code: Set the `search_block` to an existing line (Anchor Line), and set the `replace_block` to "Anchor Line \\n New Code".
* To DELETE code: Set the `search_block` to the target code, and set the `replace_block` to "" (an empty string).

Output ONLY valid JSON inside a single array. Do not break the array up."""
        
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(prompt_text)
        self.log_to_console("Master prompt copied to clipboard.")

    def execute_changes(self):
        if not self.current_project_path:
            self.log_to_console("ERROR: Please select a Project Folder first!")
            return

        raw_text = self.json_input.toPlainText()
        if not raw_text.strip():
            self.log_to_console("ERROR: No JSON input provided.")
            return
            
        self.log_to_console("Parsing AI output...")
        
        try:
            # 1. Parse and validate
            parsed_actions = json_parser.parse_ai_response(raw_text)
            self.log_to_console(f"Successfully parsed {len(parsed_actions)} actions. Generating preview...")
            
            # 2. Preview Phase (In-Memory)
            previews = patcher.preview_patches(parsed_actions, self.current_project_path)
            
            # 3. Show Diff Dialog
            dialog = DiffDialog(previews, self)
            
            if dialog.exec():  # If user clicks "Approve & Execute"
                self.log_to_console("Changes APPROVED. Applying patches to disk...")
                logs = patcher.apply_patches(parsed_actions, self.current_project_path)
                
                for log in logs:
                    self.log_to_console(f"[{log['status']}] {log['message']}")
                    
                # --- NEW: Save to History and Clear Input ---
                self.history.append(raw_text)
                self.history_combo.addItem(f"Execution #{len(self.history)}")
                self.json_input.clear()
                # Set dropdown back to placeholder without triggering a reload
                self.history_combo.blockSignals(True)
                self.history_combo.setCurrentIndex(0)
                self.history_combo.blockSignals(False)
                # ------------------------------------------
                
            else:  # If user clicks "Cancel"
                self.log_to_console("Execution CANCELLED by user. No files were changed.")
                
        except Exception as e:
            self.log_to_console(f"ERROR: {str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CrystalApp()
    window.show()
    sys.exit(app.exec())