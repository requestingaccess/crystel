import json
import re

def extract_json_string(raw_text):
    markdown_match = re.search(r'```(?:json)?\s*(\[\s*\{.*?\}\s*\])\s*```', raw_text, re.DOTALL)
    if markdown_match: return markdown_match.group(1)
    fallback_match = re.search(r'\[\s*\{.*?\}\s*\]', raw_text, re.DOTALL)
    if fallback_match: return fallback_match.group(0)
    return raw_text

def validate_patch_schema(patch_list):
    if not isinstance(patch_list, list):
        raise ValueError("The parsed JSON is not a list of actions.")

    # Added the new actions here
    valid_actions = ['modify', 'create', 'delete', 'create_folder', 'rename', 'move']

    for index, patch in enumerate(patch_list):
        if not isinstance(patch, dict):
            raise ValueError(f"Item at index {index} is not a valid dictionary.")
            
        action = patch.get('action')
        if action not in valid_actions:
            raise ValueError(f"Item at index {index} has an invalid action: '{action}'.")
            
        if 'file_path' not in patch:
            raise ValueError(f"Item at index {index} is missing 'file_path'.")

        # Action-specific validations
        if action == 'modify':
            if 'search_block' not in patch or 'replace_block' not in patch:
                raise ValueError(f"Modify action for {patch.get('file_path')} missing search/replace blocks.")
        elif action == 'create':
            if 'content' not in patch:
                raise ValueError(f"Create action for {patch.get('file_path')} missing 'content'.")
        elif action == 'rename':
            if 'new_name' not in patch:
                raise ValueError(f"Rename action for {patch.get('file_path')} missing 'new_name'.")
        elif action == 'move':
            if 'destination_path' not in patch:
                raise ValueError(f"Move action for {patch.get('file_path')} missing 'destination_path'.")

    return True

def parse_ai_response(raw_text):
    clean_json_str = extract_json_string(raw_text)
    try:
        parsed_data = json.loads(clean_json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to decode JSON. Error: {str(e)}")
    validate_patch_schema(parsed_data)
    return parsed_data