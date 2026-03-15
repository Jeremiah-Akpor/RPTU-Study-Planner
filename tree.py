import os

def save_tree(directory, file_handle, prefix=""):
    """
    Recursively writes the visual tree structure to an open file handle.
    """
    try:
        items = sorted(os.listdir(directory))
    except PermissionError:
        file_handle.write(f"{prefix}└── [Permission Denied]\n")
        return

    for i, item in enumerate(items):
        path = os.path.join(directory, item)
        is_last = (i == len(items) - 1)
        
        connector = "└── " if is_last else "├── "
        file_handle.write(f"{prefix}{connector}{item}\n")
        
        if os.path.isdir(path):
            new_prefix = prefix + ("    " if is_last else "│   ")
            save_tree(path, file_handle, new_prefix)

if __name__ == "__main__":
    folder_to_scan = input("Enter the folder path to scan: ").strip()
    output_filename = "folder_tree.txt"

    if os.path.exists(folder_to_scan):
        # Using 'utf-8' encoding to ensure special characters like │ and └── work
        with open(output_filename, "w", encoding="utf-8") as f:
            f.write(f"Tree structure for: {folder_to_scan}\n" + "="*40 + "\n")
            save_tree(folder_to_scan, f)
        
        print(f"Success! The tree has been saved to: {os.path.abspath(output_filename)}")
    else:
        print("The provided path does not exist.")