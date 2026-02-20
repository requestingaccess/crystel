import os
import shutil
import difflib

def create_file(file_path, content):
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return True, f"Created file: {file_path}"
    except Exception as e:
        return False, f"Error creating {file_path}: {str(e)}"

def delete_file(file_path):
    try:
        if os.path.exists(file_path):
            # If it is a folder, forcefully delete it and everything inside
            if os.path.isdir(file_path):
                shutil.rmtree(file_path)
            # If it is just a file, remove it normally
            else:
                os.remove(file_path)
            return True, f"Deleted: {file_path}"
        return False, f"Not found to delete: {file_path}"
    except Exception as e:
        return False, f"Error deleting {file_path}: {str(e)}"

def modify_file(file_path, search_block, replace_block):
    try:
        if not os.path.exists(file_path):
            return False, f"File not found to modify: {file_path}"
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        if search_block not in content:
            return False, f"Search block not found in {file_path}. AI context may be outdated."
        
        new_content = content.replace(search_block, replace_block, 1)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        return True, f"Modified: {file_path}"
    except Exception as e:
        return False, f"Error modifying {file_path}: {str(e)}"

# --- NEW FILE/FOLDER OPERATIONS ---

def create_folder(folder_path):
    try:
        os.makedirs(folder_path, exist_ok=True)
        return True, f"Created folder: {folder_path}"
    except Exception as e:
        return False, f"Error creating folder {folder_path}: {str(e)}"

def rename_path(source_path, new_name):
    """Renames a file or folder in its current directory."""
    try:
        if not os.path.exists(source_path):
            return False, f"Source not found to rename: {source_path}"
        dir_name = os.path.dirname(source_path)
        new_path = os.path.join(dir_name, new_name)
        os.rename(source_path, new_path)
        return True, f"Renamed: {source_path} to {new_name}"
    except Exception as e:
        return False, f"Error renaming {source_path}: {str(e)}"

def move_path(source_path, destination_path):
    """Moves a file or folder to a new directory."""
    try:
        if not os.path.exists(source_path):
            return False, f"Source not found to move: {source_path}"
        os.makedirs(os.path.dirname(destination_path), exist_ok=True)
        shutil.move(source_path, destination_path)
        return True, f"Moved: {source_path} to {destination_path}"
    except Exception as e:
        return False, f"Error moving {source_path}: {str(e)}"

# --- ROUTER ---

def apply_patches(patch_list, base_dir=""):
    logs = []
    for patch in patch_list:
        action = patch.get('action')
        
        # Merge the selected project folder path with the AI's relative path
        raw_path = patch.get('file_path', '')
        file_path = os.path.join(base_dir, raw_path) if base_dir else raw_path
        
        if action == 'create':
            success, msg = create_file(file_path, patch.get('content', ''))
        elif action == 'delete':
            success, msg = delete_file(file_path)
        elif action == 'modify':
            success, msg = modify_file(file_path, patch.get('search_block', ''), patch.get('replace_block', ''))
        elif action == 'create_folder':
            success, msg = create_folder(file_path)
        elif action == 'rename':
            # Rename only needs the file_path updated; new_name is handled in the function
            success, msg = rename_path(file_path, patch.get('new_name', ''))
        elif action == 'move':
            raw_dest = patch.get('destination_path', '')
            dest_path = os.path.join(base_dir, raw_dest) if base_dir else raw_dest
            success, msg = move_path(file_path, dest_path)
        else:
            success, msg = False, f"Unknown action '{action}'"
            
        logs.append({'status': 'SUCCESS' if success else 'ERROR', 'message': msg})
    return logs

def preview_patches(patch_list, base_dir=""):
    """
    Simulates the AI's actions in memory and returns a list of formatted diff strings
    so the user can review them before touching the disk.
    """
    previews = []
    
    for patch in patch_list:
        action = patch.get('action')
        raw_path = patch.get('file_path', '')
        file_path = os.path.join(base_dir, raw_path) if base_dir else raw_path
        
        if action == 'create':
            previews.append(f"CREATE FILE: {file_path}\n--- NEW CONTENT ---\n{patch.get('content', '')}")
        
        elif action == 'delete':
            previews.append(f"DELETE PATH: {file_path}")
            
        elif action == 'create_folder':
            previews.append(f"CREATE FOLDER: {file_path}")
            
        elif action == 'rename':
            previews.append(f"RENAME: {file_path} \n---> TO: {patch.get('new_name', '')}")
            
        elif action == 'move':
            raw_dest = patch.get('destination_path', '')
            dest_path = os.path.join(base_dir, raw_dest) if base_dir else raw_dest
            previews.append(f"MOVE: {file_path} \n---> TO: {dest_path}")
            
        elif action == 'modify':
            if not os.path.exists(file_path):
                previews.append(f"ERROR: File not found to modify: {file_path}")
                continue
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            search_block = patch.get('search_block', '')
            replace_block = patch.get('replace_block', '')
            
            if search_block not in content:
                previews.append(f"ERROR: Search block not found in {file_path}. Cannot modify.")
                continue
                
            new_content = content.replace(search_block, replace_block, 1)
            
            # Generate the unified diff comparison
            diff = difflib.unified_diff(
                content.splitlines(keepends=True),
                new_content.splitlines(keepends=True),
                fromfile=f"ORIGINAL: {raw_path}",
                tofile=f"NEW: {raw_path}",
                n=3 # Number of context lines to show around the change
            )
            previews.append("".join(diff))
            
        else:
            previews.append(f"UNKNOWN ACTION: {action}")
            
    return previews