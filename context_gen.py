import os

def generate_file_tree(startpath, ignore_dirs=None):
    """Generates a text-based tree view of the directory."""
    if ignore_dirs is None:
        ignore_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv'}

    tree_str = "PROJECT TREE:\n"
    for root, dirs, files in os.walk(startpath):
        # Modify dirs in-place to skip ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_dirs]

        # Calculate indentation based on depth
        level = root.replace(startpath, '').count(os.sep)
        indent = ' ' * 4 * level
        
        # Add the directory name
        tree_str += f"{indent}{os.path.basename(root)}/\n"
        
        # Add the files within the directory
        subindent = ' ' * 4 * (level + 1)
        for f in files:
            tree_str += f"{subindent}{f}\n"
            
    return tree_str

def get_file_contents(file_paths):
    """Reads specific files and formats them for the AI context."""
    context = "FILE CONTENTS:\n"
    for path in file_paths:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            context += f"\n--- START FILE: {path} ---\n"
            context += content
            context += f"\n--- END FILE: {path} ---\n"
        except Exception as e:
            context += f"\n--- ERROR READING {path}: {str(e)} ---\n"
    return context

def generate_full_context(startpath, selected_files):
    """Combines the tree and selected files into one prompt-ready string."""
    tree = generate_file_tree(startpath)
    contents = get_file_contents(selected_files)
    
    return f"{tree}\n\n{contents}"

# --- Quick Test ---
if __name__ == "__main__":
    # If you run this script directly, it will test itself on its own directory.
    current_dir = os.getcwd()
    # Let's pretend we selected main.py to read (even though it's empty right now)
    test_files = [os.path.join(current_dir, "main.py")] 
    
    print(generate_full_context(current_dir, test_files))